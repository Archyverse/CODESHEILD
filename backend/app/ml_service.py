"""Optional local classifier service. No runtime network access or automatic downloads."""

import json
import logging
import threading
import time
from dataclasses import dataclass

from .config import MODEL_DIR, ROOT

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class FusionPolicy:
    threshold: float = 0.8
    match_boost: float = 0.1
    safe_discount: float = 0.35
    display_threshold: float = 0.35


POLICY = FusionPolicy()


def fuse(finding, result):
    """Attach a model second opinion; adjust only calibrated multiclass signals."""
    base = finding["rule_confidence"]
    label, confidence = result["predicted_label"], result["confidence"]
    if result.get("task") == "binary":
        # The patch-window model has not been calibrated for rule confidence.
        # Show its second opinion, but do not change the severity or score.
        return {
            **finding,
            "ml_label": label,
            "ml_confidence": confidence,
            "ml_model_version": result["model_version"],
            "ml_inference_ms": result["inference_ms"],
            "model_disagreement": label == "SAFE",
            "final_confidence": base,
        }
    matching = label == finding["vulnerability_type"]
    final = base
    if confidence >= POLICY.threshold:
        if matching:
            final += POLICY.match_boost * confidence * (1 - base)
        elif label == "SAFE":
            final *= 1 - POLICY.safe_discount * confidence
    return {
        **finding,
        "ml_label": label,
        "ml_confidence": confidence,
        "ml_model_version": result["model_version"],
        "ml_inference_ms": result["inference_ms"],
        "model_disagreement": not matching,
        "final_confidence": round(final, 4),
    }


def model_input(language, snippet):
    # Do not leak the rule category into the classifier; use exactly this in training too.
    return f"language: {language}\ncode:\n{snippet}"


class ModelService:
    def __init__(self):
        self.session = None
        self.tokenizer = None
        self.pipeline = None
        self.metadata = {}
        self.error = "No trained local model is installed. Rules-only scanning is available."
        self.lock = threading.Lock()
        self.attempted = False

    def warmup(self):
        with self.lock:
            if self.attempted:
                return self.status()
            self.attempted = True
            try:
                if (MODEL_DIR / "model.joblib").is_file():
                    import joblib

                    self.metadata = json.loads((MODEL_DIR / "metadata.json").read_text())
                    if self.metadata.get("labels") != ["SAFE", "VULNERABLE"]:
                        raise ValueError("Invalid binary label map")
                    self.pipeline = joblib.load(MODEL_DIR / "model.joblib")
                    if list(self.pipeline.classes_) != ["SAFE", "VULNERABLE"]:
                        raise ValueError("Artifact classes differ from metadata")
                    self.error = None
                    return self.status()
                if not (MODEL_DIR / "model.onnx").is_file():
                    return self.status()
                import onnxruntime as ort

                ort.disable_telemetry_events()
                from tokenizers import Tokenizer

                self.metadata = json.loads((MODEL_DIR / "metadata.json").read_text())
                labels = self.metadata["labels"]
                if labels != json.loads((ROOT / "ml/configs/labels.json").read_text())["labels"]:
                    raise ValueError("Invalid label map")
                options = ort.SessionOptions()
                options.intra_op_num_threads = 1
                options.inter_op_num_threads = 1
                self.session = ort.InferenceSession(
                    str(MODEL_DIR / "model.onnx"), sess_options=options, providers=["CPUExecutionProvider"]
                )
                self.tokenizer = Tokenizer.from_file(str(MODEL_DIR / "tokenizer.json"))
                self.tokenizer.enable_truncation(max_length=256)
                self.error = None
            except Exception:
                log.exception("Local model loading failed; using static rules")
                self.session = None
                self.pipeline = None
                self.error = "The local model could not be loaded. Using rules only."
            return self.status()

    def status(self):
        return {
            "available": self.session is not None or self.pipeline is not None,
            "model_version": self.metadata.get("model_version"),
            "runtime": "scikit-learn CPU" if self.pipeline is not None else "ONNX Runtime CPU",
            "message": (
                "Experimental binary model is active. Its label is a second opinion; rule scores stay unchanged."
                if self.pipeline is not None
                else self.error
            ),
            "metrics": self.metadata.get("metrics"),
            "max_tokens": None if self.pipeline is not None else 256,
        }

    def predict(self, language, finding):
        self.warmup()
        if self.session is None and self.pipeline is None:
            return None
        with self.lock:
            try:
                import numpy as np

                if self.pipeline is not None:
                    started = time.perf_counter()
                    # Match the exact training input; no rule label or duplicated sink.
                    value = model_input(language, finding["code_snippet"])
                    probabilities = self.pipeline.predict_proba([value])[0]
                    if probabilities.shape != (2,) or not np.isfinite(probabilities).all():
                        raise ValueError("Invalid binary probabilities")
                    index = int(np.argmax(probabilities))
                    return {
                        "predicted_label": self.metadata["labels"][index],
                        "confidence": float(probabilities[index]),
                        "probabilities": dict(zip(self.metadata["labels"], map(float, probabilities))),
                        "model_version": self.metadata["model_version"],
                        "inference_ms": round((time.perf_counter() - started) * 1000, 2),
                        "task": "binary",
                    }

                # Put the evidence line first so truncation cannot drop the actual sink.
                text = model_input(language, finding["sink"] + "\n" + finding["code_snippet"])
                encoded = self.tokenizer.encode(text)
                values = {
                    "input_ids": np.array([encoded.ids], dtype=np.int64),
                    "attention_mask": np.array([encoded.attention_mask], dtype=np.int64),
                    "token_type_ids": np.array([encoded.type_ids], dtype=np.int64),
                }
                started = time.perf_counter()
                options = __import__("onnxruntime").RunOptions()
                timer = threading.Timer(2.0, lambda: setattr(options, "terminate", True))
                timer.start()
                try:
                    output = self.session.run(
                        None, {i.name: values[i.name] for i in self.session.get_inputs()}, options
                    )[0][0]
                finally:
                    timer.cancel()
                elapsed = (time.perf_counter() - started) * 1000
                if elapsed > 2000 or output.shape != (12,) or not np.isfinite(output).all():
                    raise ValueError("Invalid output or inference deadline exceeded")
                probs = np.exp(output - output.max())
                probs /= probs.sum()
                labels = self.metadata["labels"]
                idx = int(probs.argmax())
                return {
                    "predicted_label": labels[idx],
                    "confidence": float(probs[idx]),
                    "probabilities": dict(zip(labels, map(float, probs))),
                    "model_version": self.metadata["model_version"],
                    "inference_ms": round(elapsed, 2),
                }
            except Exception:
                log.exception("Local inference failed; preserving deterministic evidence")
                self.error = "Model inference failed or timed out. Using rules only."
                self.session = None
                self.pipeline = None
                return None


model = ModelService()
