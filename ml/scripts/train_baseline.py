"""Small reference baseline, never used to impersonate the transformer in the app."""

import argparse
import time

import joblib
from common import ROOT, latency_summary, metrics, read_jsonl, save_report, text
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=str(ROOT / "data/prepared"))
    args = parser.parse_args()
    from pathlib import Path

    data = Path(args.data)
    train, test = read_jsonl(data / "train.jsonl"), read_jsonl(data / "test.jsonl")
    model = make_pipeline(
        TfidfVectorizer(analyzer="char", ngram_range=(2, 4), max_features=20000),
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42),
    )
    model.fit([text(r) for r in train], [r["label"] for r in train])
    artifact = ROOT / "artifacts/baseline.joblib"
    artifact.parent.mkdir(exist_ok=True)
    joblib.dump(model, artifact)
    predictions, durations = [], []
    model.predict([text(test[0])])  # Warm up before measuring.
    for row in test:
        start = time.perf_counter()
        predictions.append(model.predict([text(row)])[0])
        durations.append((time.perf_counter() - start) * 1000)
    report = {
        **metrics([r["label"] for r in test], predictions),
        **latency_summary(durations),
        "model_size_bytes": artifact.stat().st_size,
        "model": "TF-IDF + balanced logistic regression",
        "evaluation_split": "test",
        "training_records": len(train),
        "fixture_only": True,
    }
    save_report(report, ROOT / "reports/baseline")
    print({k: report[k] for k in ["accuracy", "macro_f1", "false_positive_rate", "mean_latency_ms"]})
