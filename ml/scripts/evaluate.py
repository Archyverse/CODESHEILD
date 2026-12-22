"""Evaluate a local checkpoint or ONNX artifact without hosted inference."""

import argparse
import json
import time
from pathlib import Path

import numpy as np
from common import LABELS, ROOT, latency_summary, metrics, read_jsonl, save_report, text


def predictor(folder, runtime="onnx"):
    if runtime == "onnx":
        import onnxruntime as ort

        ort.disable_telemetry_events()
        from tokenizers import Tokenizer

        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        session = ort.InferenceSession(
            str(folder / "model.onnx"), sess_options=options, providers=["CPUExecutionProvider"]
        )
        tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        tokenizer.enable_truncation(max_length=256)

        def predict(value):
            encoded = tokenizer.encode(value)
            inputs = {
                "input_ids": np.array([encoded.ids], dtype=np.int64),
                "attention_mask": np.array([encoded.attention_mask], dtype=np.int64),
                "token_type_ids": np.array([encoded.type_ids], dtype=np.int64),
            }
            return session.run(None, {i.name: inputs[i.name] for i in session.get_inputs()})[0][0]

        return predict
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(1)
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(folder, local_files_only=True).eval()

    def predict(value):
        with torch.no_grad():
            return (
                model(**tokenizer(value, truncation=True, max_length=256, return_tensors="pt"))
                .logits[0]
                .numpy()
            )

    return predict


def evaluate(folder, records, runtime="onnx"):
    predict = predictor(folder, runtime)
    predict(text(records[0]))
    predictions, timings = [], []
    for row in records:
        start = time.perf_counter()
        logits = predict(text(row))
        timings.append((time.perf_counter() - start) * 1000)
        predictions.append(LABELS[int(logits.argmax())])
    return {
        **metrics([r["label"] for r in records], predictions),
        **latency_summary(timings),
        "model_size_bytes": sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()),
        "runtime": runtime,
        "model_version": json.loads((folder / "metadata.json").read_text()).get("model_version"),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--runtime", choices=["onnx", "torch"], default="onnx")
    parser.add_argument("--data", default=str(ROOT / "data/prepared/test.jsonl"))
    parser.add_argument("--output", default=str(ROOT / "reports/codebert"))
    args = parser.parse_args()
    report = evaluate(args.model, read_jsonl(args.data), args.runtime)
    report["evaluation_data"] = args.data
    save_report(report, args.output)
    metadata_path = args.model / "metadata.json"
    metadata = json.loads(metadata_path.read_text())
    metadata["metrics"] = report
    metadata_path.write_text(json.dumps(metadata, indent=2))
    print(json.dumps(report, indent=2))
