"""Export the selected encoder classifier and verify numerical parity on CPU."""

import argparse
import json
import shutil
from pathlib import Path

import numpy as np


def main():
    import onnxruntime as ort
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(args.checkpoint, local_files_only=True)
    model = (
        AutoModelForSequenceClassification.from_pretrained(args.checkpoint, local_files_only=True)
        .cpu()
        .eval()
    )

    class Classifier(torch.nn.Module):
        def __init__(self, encoder):
            super().__init__()
            self.encoder = encoder

        def forward(self, input_ids, attention_mask):
            return self.encoder(input_ids=input_ids, attention_mask=attention_mask).logits

    wrapper = Classifier(model).eval()
    encoded = tokenizer("language: python\ncode:\nprint('hello')", return_tensors="pt")
    args_tuple = (encoded["input_ids"], encoded["attention_mask"])
    torch.onnx.export(
        wrapper,
        args_tuple,
        str(args.output / "model.onnx"),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "sequence"},
            "attention_mask": {0: "batch", 1: "sequence"},
            "logits": {0: "batch"},
        },
        opset_version=17,
        dynamo=False,
    )
    tokenizer.save_pretrained(args.output)
    session = ort.InferenceSession(str(args.output / "model.onnx"), providers=["CPUExecutionProvider"])
    actual = session.run(
        None, {key: value.numpy() for key, value in encoded.items() if key in {"input_ids", "attention_mask"}}
    )[0]
    with torch.no_grad():
        expected = wrapper(*args_tuple).numpy()
    np.testing.assert_allclose(actual, expected, rtol=1e-3, atol=1e-4)
    shutil.copy2(args.checkpoint / "metadata.json", args.output / "metadata.json")
    metadata = json.loads((args.output / "metadata.json").read_text())
    metadata.update(runtime="onnx", quantized=False)
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print("Export complete; CPU output parity verified.")


if __name__ == "__main__":
    main()
