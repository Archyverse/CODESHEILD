"""Shared preprocessing and honest evaluation. Dataset code is only treated as text."""

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

ROOT = Path(__file__).resolve().parents[1]
LABELS = json.loads((ROOT / "configs/labels.json").read_text())["labels"]


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def text(record):
    return f"language: {record['language']}\ncode:\n{record['code']}"


def metrics(actual, predicted, labels=LABELS):
    report = classification_report(actual, predicted, labels=labels, output_dict=True, zero_division=0)
    binary_y = [int(label != "SAFE") for label in actual]
    binary_p = [int(label != "SAFE") for label in predicted]
    tn, fp, fn, tp = confusion_matrix(binary_y, binary_p, labels=[0, 1]).ravel()
    return {
        "accuracy": accuracy_score(actual, predicted),
        "macro_precision": report["macro avg"]["precision"],
        "macro_recall": report["macro avg"]["recall"],
        "macro_f1": report["macro avg"]["f1-score"],
        "per_class": {label: report[label] for label in labels},
        "confusion_matrix": confusion_matrix(actual, predicted, labels=labels).tolist(),
        "label_order": labels,
        "binary": classification_report(
            binary_y,
            binary_p,
            labels=[0, 1],
            target_names=["SAFE", "VULNERABLE"],
            output_dict=True,
            zero_division=0,
        ),
        "false_positive_rate": float(fp / (fp + tn)) if fp + tn else None,
        "sample_count": len(actual),
    }


def save_report(data, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix(".json").write_text(json.dumps(data, indent=2))
    rows = [
        "# Model evaluation",
        "",
        "Measured on the indicated split. Tiny fixtures are smoke tests, not evidence of production accuracy.",
        "",
        *[
            f"- {key}: {data.get(key)}"
            for key in (
                "model_version",
                "accuracy",
                "macro_precision",
                "macro_recall",
                "macro_f1",
                "false_positive_rate",
                "sample_count",
                "model_size_bytes",
                "mean_latency_ms",
                "p95_latency_ms",
            )
        ],
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "|---|---:|---:|---:|---:|",
    ]
    rows += [
        f"| {label} | {r['precision']:.3f} | {r['recall']:.3f} | {r['f1-score']:.3f} | {r['support']} |"
        for label, r in data["per_class"].items()
    ]
    rows += ["", "Full confusion matrix and binary metrics are in the accompanying JSON."]
    path.with_suffix(".md").write_text("\n".join(rows) + "\n")


def latency_summary(samples):
    return {"mean_latency_ms": float(np.mean(samples)), "p95_latency_ms": float(np.percentile(samples, 95))}
