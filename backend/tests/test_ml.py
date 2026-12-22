import json
import sys
from pathlib import Path

import pytest

from app.ml_service import ModelService, fuse, model_input
from app.scanner import analyze


def test_confidence_policy_never_deletes():
    finding = analyze("eval(input())", "x.py", "python")[0]
    common = {"confidence": 0.9, "model_version": "test", "inference_ms": 1}
    match = fuse(finding, {**common, "predicted_label": "UNSAFE_EVAL"})
    assert match["final_confidence"] == pytest.approx(0.8635)
    safe = fuse(finding, {**common, "predicted_label": "SAFE"})
    assert safe["final_confidence"] > 0.5 and safe["model_disagreement"]
    assert safe["severity"] == "Critical"
    assert safe["rule_confidence"] == finding["rule_confidence"]
    assert model_input("python", "x") == "language: python\ncode:\nx"


def test_installed_binary_model_enriches_without_changing_rule_score(monkeypatch, client):
    import app.ml_service as service
    from app import services

    selected = Path(__file__).resolve().parents[2] / "ml/artifacts/selected"
    monkeypatch.setattr(service, "MODEL_DIR", selected)
    local_model = ModelService()
    monkeypatch.setattr(services, "model", local_model)
    assert local_model.warmup()["available"]
    project = client.post("/api/v1/projects", json={"name": "Binary Hybrid check"}).json()
    scan = client.post(
        f"/api/v1/projects/{project['id']}/scans/paste",
        json={"code": "eval(input())", "scan_mode": "hybrid"},
    ).json()
    client.post(f"/api/v1/scans/{scan['id']}/start")
    completed = client.get(f"/api/v1/scans/{scan['id']}").json()
    finding = client.get(f"/api/v1/scans/{scan['id']}/findings").json()["items"][0]
    assert completed["ml_status"] == "used"
    assert completed["ml_model_version"] == "crossvul-logistic-v1"
    assert finding["ml_label"] in {"SAFE", "VULNERABLE"}
    assert finding["final_confidence"] == finding["rule_confidence"]


def test_absent_model_falls_back(monkeypatch, tmp_path):
    import app.ml_service as service

    monkeypatch.setattr(service, "MODEL_DIR", tmp_path)
    m = ModelService()
    assert m.predict("python", {}) is None
    assert not m.status()["available"]


def test_real_tiny_onnx(monkeypatch, tmp_path, client):
    onnx = pytest.importorskip("onnx")
    pytest.importorskip("onnxruntime")
    tokenizers = pytest.importorskip("tokenizers")
    import numpy as np
    from onnx import TensorProto, helper, numpy_helper

    import app.ml_service as service

    labels = json.loads((Path(__file__).resolve().parents[2] / "ml/configs/labels.json").read_text())[
        "labels"
    ]
    # A constant classifier exercises the actual runtime, not model accuracy.
    logits = np.zeros((1, 12), dtype=np.float32)
    logits[0, 6] = 8
    graph = helper.make_graph(
        [helper.make_node("Constant", [], ["logits"], value=numpy_helper.from_array(logits))],
        "test-only",
        [
            helper.make_tensor_value_info("input_ids", TensorProto.INT64, [1, "sequence"]),
            helper.make_tensor_value_info("attention_mask", TensorProto.INT64, [1, "sequence"]),
        ],
        [helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 12])],
    )
    fixture = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 17)], ir_version=9)
    onnx.save(fixture, tmp_path / "model.onnx")
    tok = tokenizers.Tokenizer(tokenizers.models.WordLevel({"[UNK]": 0}, unk_token="[UNK]"))
    tok.pre_tokenizer = tokenizers.pre_tokenizers.Whitespace()
    tok.save(str(tmp_path / "tokenizer.json"))
    (tmp_path / "metadata.json").write_text(json.dumps({"labels": labels, "model_version": "TEST-ONLY"}))
    monkeypatch.setattr(service, "MODEL_DIR", tmp_path)
    m = ModelService()
    finding = analyze("eval(input())", "x.py", "python")[0]
    result = m.predict("python", finding)
    assert result["predicted_label"] == "UNSAFE_EVAL"
    assert result["confidence"] > 0.99
    first_session = m.session
    m.predict("python", finding)
    assert m.session is first_session
    # Sink stays first; even huge context cannot push it out of the tokenizer window.
    assert len(m.tokenizer.encode(model_input("python", "eval(x) " * 1000)).ids) <= 256
    # Verify the actual HTTP -> scanner -> ONNX -> stored finding integration too.
    from app import services

    monkeypatch.setattr(services, "model", m)
    pid = client.post("/api/v1/projects", json={"name": "Hybrid runtime test"}).json()["id"]
    sid = client.post(
        f"/api/v1/projects/{pid}/scans/paste", json={"code": "eval(input())", "scan_mode": "hybrid"}
    ).json()["id"]
    client.post(f"/api/v1/scans/{sid}/start")
    completed = client.get(f"/api/v1/scans/{sid}").json()
    assert completed["ml_status"] == "used" and completed["ml_enabled"]
    stored = client.get(f"/api/v1/scans/{sid}/findings").json()["items"][0]
    assert (
        stored["ml_model_version"] == "TEST-ONLY" and stored["final_confidence"] > stored["rule_confidence"]
    )


def test_group_splits_and_deduplication():
    scripts = Path(__file__).resolve().parents[2] / "ml/scripts"
    sys.path.insert(0, str(scripts))
    from common import ROOT, read_jsonl
    from prepare_dataset import prepare

    records = read_jsonl(ROOT / "data/fixtures/curated.jsonl")
    splits = prepare(records)
    groups = [{r["group_id"] for r in rows} for rows in splits.values()]
    assert not groups[0] & groups[1] and not groups[0] & groups[2] and not groups[1] & groups[2]
    assert splits == prepare(records)
    duplicate = {**records[0], "sample_id": "duplicate", "group_id": "another-repo"}
    again = prepare([*records, duplicate])
    assert sum(map(len, again.values())) == sum(map(len, splits.values()))


def test_corrupt_model_fallback(monkeypatch, tmp_path):
    import app.ml_service as service

    (tmp_path / "model.onnx").write_bytes(b"corrupt")
    (tmp_path / "metadata.json").write_text("{}")
    monkeypatch.setattr(service, "MODEL_DIR", tmp_path)
    assert ModelService().predict("python", {}) is None


def test_inference_error_fallback():
    class BrokenSession:
        def get_inputs(self):
            raise RuntimeError("simulated runtime failure")

    class Tokenizer:
        def encode(self, _):
            from types import SimpleNamespace

            return SimpleNamespace(ids=[0], attention_mask=[1], type_ids=[0])

    m = ModelService()
    m.attempted, m.session, m.tokenizer = True, BrokenSession(), Tokenizer()
    assert m.predict("python", {"sink": "eval(x)", "code_snippet": "eval(x)"}) is None
    assert not m.status()["available"]
