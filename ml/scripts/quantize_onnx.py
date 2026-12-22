"""Select int8 only when held-out validation macro-F1 degradation is <= tolerance."""

import argparse
import json
import shutil
from pathlib import Path

from common import ROOT, read_jsonl, save_report
from evaluate import evaluate

if __name__ == "__main__":
    from onnxruntime.quantization import QuantType, quantize_dynamic

    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--selected", type=Path, default=ROOT / "artifacts/selected")
    parser.add_argument("--validation", default=str(ROOT / "data/prepared/validation.jsonl"))
    parser.add_argument("--tolerance", type=float, default=0.02)
    args = parser.parse_args()
    if len({args.model.resolve(), args.output.resolve(), args.selected.resolve()}) != 3:
        raise ValueError("Use three distinct artifact directories")
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ("tokenizer.json", "metadata.json"):
        shutil.copy2(args.model / name, args.output / name)
    quantize_dynamic(
        str(args.model / "model.onnx"), str(args.output / "model.onnx"), weight_type=QuantType.QInt8
    )
    records = read_jsonl(args.validation)
    original, quantized = evaluate(args.model, records), evaluate(args.output, records)
    save_report(original, ROOT / "reports/onnx-validation")
    save_report(quantized, ROOT / "reports/int8-validation")
    accepted = original["macro_f1"] - quantized["macro_f1"] <= args.tolerance
    chosen = args.output if accepted else args.model
    args.selected.mkdir(parents=True, exist_ok=True)
    for name in ("model.onnx", "tokenizer.json", "metadata.json"):
        shutil.copy2(chosen / name, args.selected / name)
    metadata = json.loads((args.selected / "metadata.json").read_text())
    metadata.update(
        quantized=accepted,
        metrics=quantized if accepted else original,
        quantization_tolerance=args.tolerance,
        selection_split="validation",
    )
    (args.selected / "metadata.json").write_text(json.dumps(metadata, indent=2))
    print(f"Selected {'int8' if accepted else 'float32'}; evaluate selected artifact once on test split.")
