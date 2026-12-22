"""Evaluate a trained checkpoint on fixed splits and publish a read-only ML Lab report."""

import argparse
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from common import LABELS, ROOT, latency_summary, metrics, text
from evaluate import predictor
from experiments import dataset_summary, diagnostics, load_splits, save_experiment


def register(model_dir, data, ident, name, output):
    import numpy as np

    metadata = json.loads((model_dir / "metadata.json").read_text())
    labels = metadata.get("labels")
    if labels not in (LABELS, ["SAFE", "VULNERABLE"]):
        raise ValueError("Unsupported checkpoint label order")
    splits = load_splits(data, labels)
    summary = dataset_summary(splits)
    if metadata.get("dataset", {}).get("fingerprint") != summary["fingerprint"]:
        raise ValueError("Evaluation splits differ from the checkpoint's recorded training dataset")
    predict = predictor(model_dir, "torch")
    predict(text(splits["test"][0]))
    results, timings, predictions = {}, [], {}
    for split in ("validation", "test"):
        predictions[split] = []
        for row in splits[split]:
            start = time.perf_counter()
            logits = predict(text(row))
            elapsed = (time.perf_counter() - start) * 1000
            predictions[split].append(labels[int(np.argmax(logits))])
            if split == "test":
                timings.append(elapsed)
        results[split] = metrics([r["label"] for r in splits[split]], predictions[split], labels)
    history = json.loads((model_dir / "training_history.json").read_text())
    curves = [
        {"epoch": r["epoch"], "validation_loss": r["eval_loss"], "validation_macro_f1": r["eval_macro_f1"]}
        for r in history
        if "eval_loss" in r
    ]
    report = {
        "schema_version": 1,
        "id": ident,
        "name": name,
        "family": "Transformer",
        "created_at": datetime.now(UTC).isoformat(),
        "seed": 42,
        "dataset": summary,
        "validation_macro_f1": results["validation"]["macro_f1"],
        "test_metrics": results["test"],
        "training_seconds": next((r["train_runtime"] for r in history if "train_runtime" in r), 0),
        "model_size_bytes": sum(
            p.stat().st_size for p in model_dir.glob("*") if p.suffix in {".safetensors", ".bin"}
        ),
        **latency_summary(timings),
        "errors": diagnostics(splits["test"], predictions["test"]),
        "feature_associations": [],
        "training_history": curves,
        "selected_parameters": {
            key: metadata.get(key)
            for key in (
                "backbone",
                "resolved_revision",
                "learning_rate",
                "encoder_frozen",
                "parameter_count",
                "trainable_parameters",
            )
        },
    }
    save_experiment(report, output)
    print(
        f"{name}: validation macro F1={report['validation_macro_f1']:.3f}; test macro F1={results['test']['macro_f1']:.3f}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--id", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--data", type=Path, default=ROOT / "data/prepared")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/experiments")
    args = parser.parse_args()
    if not args.id.replace("-", "").replace("_", "").isalnum():
        parser.error("ID must contain only letters, numbers, hyphens and underscores")
    register(args.model, args.data, args.id, args.name, args.output)
