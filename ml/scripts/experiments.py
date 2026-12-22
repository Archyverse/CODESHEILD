"""Small, reproducible experiment runner shared by the CLI and read-only ML Lab.

Fit vocabulary on training data only. Pick hyperparameters using validation only.
Test scores are for reporting, never model selection. Code samples are never run.
"""

import argparse
import hashlib
import json
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
from common import LABELS, ROOT, latency_summary, metrics, read_jsonl, text
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

MODELS = {
    "logistic": ("Logistic regression", [("C", value) for value in (0.5, 2.0)]),
    "svm": ("Linear SVM", [("C", value) for value in (0.5, 2.0)]),
    "naive_bayes": ("Complement Naive Bayes", [("alpha", value) for value in (0.1, 1.0)]),
    "random_forest": ("Random forest", [("max_depth", value) for value in (8, None)]),
}


def load_splits(folder, labels=LABELS):
    splits = {name: read_jsonl(folder / f"{name}.jsonl") for name in ("train", "validation", "test")}
    seen_groups, seen_code, seen_ids = set(), set(), set()
    for name, rows in splits.items():
        if not rows:
            raise ValueError(f"Empty {name} split")
        groups = {r.get("split_group", r["group_id"]) for r in rows}
        code = {"".join(r["code"].split()) for r in rows}
        ids = {r["sample_id"] for r in rows}
        if groups & seen_groups or code & seen_code or ids & seen_ids:
            raise ValueError("Leakage: groups, sample IDs or exact code overlap across splits")
        if any(r["label"] not in labels for r in rows):
            raise ValueError("Unsupported label")
        seen_groups |= groups
        seen_code |= code
        seen_ids |= ids
    return splits


def dataset_summary(splits):
    all_rows = [r for rows in splits.values() for r in rows]
    digest = hashlib.sha256(json.dumps(splits, sort_keys=True).encode()).hexdigest()
    return {
        "fingerprint": digest,
        "total_records": len(all_rows),
        "group_count": len({r.get("split_group", r["group_id"]) for r in all_rows}),
        "splits": {name: len(rows) for name, rows in splits.items()},
        "labels": dict(Counter(r["label"] for r in all_rows)),
        "languages": dict(Counter(r["language"] for r in all_rows)),
        "sources": sorted({r["source"] for r in all_rows}),
        "licenses": sorted({r["license"] for r in all_rows}),
        "fixture_only": all(r["source"] == "curated_pair" for r in all_rows),
        "median_characters": float(np.median([len(r["code"]) for r in all_rows])),
    }


def make_model(kind, parameter, value):
    factories = {
        "logistic": lambda: LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
        "svm": lambda: LinearSVC(class_weight="balanced", random_state=42, max_iter=5000),
        "naive_bayes": ComplementNB,
        "random_forest": lambda: RandomForestClassifier(
            n_estimators=100, class_weight="balanced", random_state=42, n_jobs=1
        ),
    }
    estimator = factories[kind]()
    estimator.set_params(**{parameter: value})
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=20000)),
            ("classifier", estimator),
        ]
    )


def diagnostics(rows, predictions):
    return [
        {
            "sample_id": r["sample_id"],
            "language": r["language"],
            "actual": r["label"],
            "predicted": str(p),
            "code": r["code"][:2000],
        }
        for r, p in zip(rows, predictions, strict=True)
        if r["label"] != p
    ][:50]


def important_features(model):
    """Global coefficient associations, not causal explanations of a finding."""
    estimator = model.named_steps["classifier"]
    if not hasattr(estimator, "coef_"):
        return []
    names = model.named_steps["tfidf"].get_feature_names_out()
    if len(estimator.classes_) == 2 and estimator.coef_.shape[0] == 1:
        weights = estimator.coef_[0]
        return [
            {"label": str(estimator.classes_[0]), "terms": [str(names[i]) for i in np.argsort(weights)[:8]]},
            {
                "label": str(estimator.classes_[1]),
                "terms": [str(names[i]) for i in np.argsort(weights)[-8:][::-1]],
            },
        ]
    if estimator.coef_.shape[0] != len(estimator.classes_):
        return []
    return [
        {"label": str(label), "terms": [str(names[i]) for i in np.argsort(weights)[-8:][::-1]]}
        for label, weights in zip(estimator.classes_, estimator.coef_, strict=True)
    ]


def save_experiment(report, output):
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"{report['id']}.json"
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, indent=2))
    temporary.replace(target)  # The API never reads a partially written report.


def run(data, output, labels=LABELS, prefix=""):
    splits = load_splits(data, labels)
    summary = dataset_summary(splits)
    train, validation, test = [splits[name] for name in ("train", "validation", "test")]
    texts = {name: [text(r) for r in rows] for name, rows in splits.items()}
    for kind, (name, parameters) in MODELS.items():
        best, best_score, trials = None, -1.0, []
        started = time.perf_counter()
        for parameter, value in parameters:
            candidate = make_model(kind, parameter, value)
            candidate.fit(texts["train"], [r["label"] for r in train])
            validation_metrics = metrics(
                [r["label"] for r in validation], candidate.predict(texts["validation"]), labels
            )
            trial = {
                "parameter": parameter,
                "value": value,
                "validation_macro_f1": validation_metrics["macro_f1"],
            }
            trials.append(trial)
            if trial["validation_macro_f1"] > best_score:
                best, best_score, selected = candidate, trial["validation_macro_f1"], trial
        fit_seconds = time.perf_counter() - started
        artifact = ROOT / "artifacts" / f"{prefix}{kind}.joblib"
        artifact.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(best, artifact)
        best.predict([texts["test"][0]])
        predictions, durations = [], []
        for value in texts["test"]:
            start = time.perf_counter()
            predictions.append(best.predict([value])[0])
            durations.append((time.perf_counter() - start) * 1000)
        report = {
            "schema_version": 1,
            "id": f"{prefix}{kind}",
            "name": f"{name} (binary)" if len(labels) == 2 else name,
            "family": "Classical ML",
            "created_at": datetime.now(UTC).isoformat(),
            "dataset": summary,
            "seed": 42,
            "validation_macro_f1": best_score,
            "selected_parameters": {**selected, "label_order": labels},
            "trials": trials,
            "test_metrics": metrics([r["label"] for r in test], predictions, labels),
            "training_seconds": fit_seconds,
            "model_size_bytes": artifact.stat().st_size,
            **latency_summary(durations),
            "errors": diagnostics(test, predictions),
            "feature_associations": important_features(best),
            "training_history": [],
        }
        save_experiment(report, output)
        print(
            f"{name}: validation macro F1={best_score:.3f}; test macro F1={report['test_metrics']['macro_f1']:.3f}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=ROOT / "data/prepared")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/experiments")
    parser.add_argument("--task", choices=["multiclass", "binary"], default="multiclass")
    parser.add_argument("--prefix", default="", help="Prefix report IDs and saved model names")
    args = parser.parse_args()
    labels = ["SAFE", "VULNERABLE"] if args.task == "binary" else LABELS
    if args.prefix and not args.prefix.replace("-", "").replace("_", "").isalnum():
        parser.error("Prefix must contain only letters, numbers, hyphens and underscores")
    run(args.data, args.output, labels, args.prefix)
