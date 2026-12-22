"""Single-thread CPU latency with warmup; report actual measurements only."""

import argparse
import json
import time
from pathlib import Path

from common import ROOT, latency_summary, read_jsonl, text
from evaluate import predictor

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--runs", type=int, default=100)
    args = parser.parse_args()
    predict = predictor(args.model)
    samples = read_jsonl(ROOT / "data/prepared/test.jsonl")
    for _ in range(5):
        predict(text(samples[0]))
    durations = []
    for i in range(args.runs):
        start = time.perf_counter()
        predict(text(samples[i % len(samples)]))
        durations.append((time.perf_counter() - start) * 1000)
    result = {
        **latency_summary(durations),
        "runs": args.runs,
        "batch_size": 1,
        "max_tokens": 256,
        "model_size_bytes": (args.model / "model.onnx").stat().st_size,
    }
    (args.model / "benchmark.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
