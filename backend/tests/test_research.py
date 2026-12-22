"""Research tests check leakage guards and published evidence, not claimed model quality."""

import json
import sys
from pathlib import Path

import pytest

from app import research

SCRIPTS = Path(__file__).resolve().parents[2] / "ml/scripts"
sys.path.insert(0, str(SCRIPTS))
from experiments import dataset_summary, diagnostics, load_splits, make_model


def record(group, code):
    return {
        "sample_id": group,
        "group_id": group,
        "code": code,
        "label": "SAFE",
        "language": "python",
        "source": "curated_pair",
        "license": "MIT",
    }


def write_splits(folder, rows):
    for name, row in zip(("train", "validation", "test"), rows, strict=True):
        (folder / f"{name}.jsonl").write_text(json.dumps(row) + "\n")


def test_research_detects_group_leakage(tmp_path):
    write_splits(tmp_path, [record("a", "a=1"), record("a", "b=2"), record("c", "c=3")])
    with pytest.raises(ValueError, match="Leakage"):
        load_splits(tmp_path)


def test_research_detects_code_leakage(tmp_path):
    write_splits(tmp_path, [record("a", "a = 1"), record("b", "a=1"), record("c", "c=3")])
    with pytest.raises(ValueError, match="Leakage"):
        load_splits(tmp_path)


def test_data_fingerprint_changes_with_source(tmp_path):
    rows = [record("a", "a=1"), record("b", "b=2"), record("c", "c=3")]
    write_splits(tmp_path, rows)
    original = dataset_summary(load_splits(tmp_path))
    rows[2]["code"] = "new=3"
    write_splits(tmp_path, rows)
    assert original["fingerprint"] != dataset_summary(load_splits(tmp_path))["fingerprint"]
    assert original["fixture_only"] and original["total_records"] == 3


@pytest.mark.parametrize(
    "kind,key,value",
    [
        ("logistic", "C", 0.5),
        ("svm", "C", 0.5),
        ("naive_bayes", "alpha", 0.1),
        ("random_forest", "max_depth", 8),
    ],
)
def test_models_fit_only_training_vocabulary(kind, key, value):
    model = make_model(kind, key, value)
    model.fit(
        ["safe parser", "risky eval", "safe parser text", "risky eval call"],
        ["SAFE", "UNSAFE_EVAL", "SAFE", "UNSAFE_EVAL"],
    )
    before = model.named_steps["tfidf"].vocabulary_.copy()
    model.predict(["zzzz unseen test text"])
    assert model.named_steps["tfidf"].vocabulary_ == before
    assert "zzz" not in before


def test_error_rows_keep_actual_and_prediction():
    errors = diagnostics([record("a", "<script>"), record("b", "safe")], ["XSS", "SAFE"])
    assert len(errors) == 1 and errors[0]["actual"] == "SAFE" and errors[0]["predicted"] == "XSS"


def test_report_api_skips_corrupt_files(client, monkeypatch, tmp_path):
    monkeypatch.setattr(research, "REPORT_DIR", tmp_path)
    (tmp_path / "bad.json").write_text("not json")
    result = client.get("/api/v1/model/experiments")
    assert result.status_code == 200
    assert not result.json()["experiments"] and result.json()["warnings"]


def test_published_experiments_have_consistent_test_counts(client):
    result = client.get("/api/v1/model/experiments").json()
    for report in result["experiments"]:
        m = report["test_metrics"]
        assert sum(sum(row) for row in m["confusion_matrix"]) == m["sample_count"]
        assert m["sample_count"] == report["dataset"]["splits"]["test"]
        assert len(m["label_order"]) in (2, 12)
        assert len(m["confusion_matrix"]) == len(m["label_order"])


def test_report_api_rejects_incomplete_valid_json(client, monkeypatch, tmp_path):
    monkeypatch.setattr(research, "REPORT_DIR", tmp_path)
    (tmp_path / "broken.json").write_text('{"schema_version":1,"test_metrics":{}}')
    result = client.get("/api/v1/model/experiments").json()
    assert result["experiments"] == [] and len(result["warnings"]) == 1
