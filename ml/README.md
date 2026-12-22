# Optional local ML pipeline

Rules-only scanning needs no machine-learning packages. The active Hybrid mode uses a small local scikit-learn model; this folder also provides a reproducible research pipeline for pretrained encoders. No chat model, text generation, hosted inference or prompt-based detection is used.

## Data and labels

`configs/labels.json` defines the versioned 12-label order. `data/fixtures/curated.jsonl` contains 88 original educational records: 44 vulnerable/safe pairs, with language, provenance, group ID and MIT license. These are pipeline fixtures, not a sufficient training corpus for deployment.

Preparation validates labels and record identity, removes exact/same-label near duplicates, unions near-duplicate group families, keeps pair members together and produces group-aware train/validation/test splits. Fixed seed: 42. The current fixture split is 44/22/22 records. The algorithm is quadratic for clarity and intended for small datasets; larger collections need a scalable similarity index.

```bash
python -m pip install scikit-learn
python ml/scripts/prepare_dataset.py
python ml/scripts/train_baseline.py
```

The baseline is character TF-IDF plus class-balanced logistic regression. It is not loaded into the scanner. Its saved joblib artifact is local trusted training output; never load an untrusted pickle/joblib file. Actual metrics are in `reports/baseline.{json,md}`: per-class metrics, macro metrics, confusion matrix, binary SAFE/VULNERABLE metrics, false-positive rate, size and warmed CPU latency.

## Optional public source

The adapter supports the public [darkknight25 dataset](https://huggingface.co/datasets/darkknight25/software_vulnerabilities_dataset), whose card declares MIT licensing. It imports only code/language/category, not descriptions, exploitation prose or expected fixes. Upstream JSONL may contain malformed records; rejected line numbers are saved in a provenance report. Unknown categories and unsupported languages are skipped rather than guessed. Downloading requires an explicit dataset commit revision.

```bash
python -m pip install -e './backend[ml-training]'
python ml/scripts/import_public_dataset.py --revision YOUR_DATASET_COMMIT
python ml/scripts/prepare_dataset.py --input ml/data/fixtures/curated.jsonl ml/data/public-normalized.jsonl
```

Alternatively pass `--input /path/to/vulnerabilities.jsonl` to the adapter. Do not substitute the public vulnerable-only source for safe pairs. Repository provenance is unknown for that source, so all imported records stay in one group; the source is not split into seemingly independent test examples. Review upstream license/provenance before combining additional datasets. No external records or weights are committed here, and dataset code is never executed.

## Train an encoder classifier

Use a separate virtual environment on a GPU machine if possible. Python 3.12/3.13 is recommended for wide training-wheel availability. The local smoke test also ran with Python 3.14. First download of the backbone requires internet; later inference never does.

```bash
python -m pip install -e './backend[ml-training]'
python ml/scripts/train.py --epochs 3 --batch-size 4
python ml/scripts/evaluate.py --model ml/artifacts/codebert --runtime torch --output ml/reports/codebert
```

Training uses weighted cross-entropy, a 256-token window, a fixed seed, validation macro-F1 selection, early stopping and best-checkpoint restoration. It refuses training if a category is missing from the training split. Best model selection uses validation only. Expand the reviewed corpus before treating this classifier as useful.

Input format:

```text
language: python
code:
<source snippet>
```

Rule/category hints and human explanations are excluded to avoid answer leakage. During app inference the sink statement is placed first, followed by nearby context; token truncation preserves that first evidence. Training records should be short candidate windows with the relevant statement early. Long arbitrary repositories are not suitable training records.

## Export, quantize and evaluate

```bash
python ml/scripts/export_onnx.py --checkpoint ml/artifacts/codebert --output ml/artifacts/onnx
python ml/scripts/quantize_onnx.py --model ml/artifacts/onnx --output ml/artifacts/int8 --selected ml/artifacts/selected
python ml/scripts/evaluate.py --model ml/artifacts/selected --output ml/reports/selected-test
python ml/scripts/benchmark_inference.py --model ml/artifacts/onnx --runs 100
python ml/scripts/benchmark_inference.py --model ml/artifacts/int8 --runs 100
```

Export checks PyTorch/ONNX numerical parity. Dynamic int8 is selected only if validation macro-F1 decreases by at most **0.02 absolute**. Both candidates receive actual validation reports; the selected artifact then receives a final test evaluation. Latency is single-snippet, warmed CPU inference, with mean and p95. End-to-end application latency includes additional preprocessing/storage and is different.

The quantization tolerance on tiny fixtures is only a pipeline check. It is not statistically meaningful evidence for choosing a real deployment model.

## Install on the scanner machine

The current Hybrid artifact is already in `ml/artifacts/selected/`:

```text
model.joblib
metadata.json
```

Install `backend[ml-inference-classical]` for this CPU model. It labels existing rule findings SAFE or VULNERABLE without changing their scores. For an optional ONNX experiment, replace the selected directory with:

```text
model.onnx
tokenizer.json
metadata.json
```

Then:

```bash
python -m pip install -e './backend[ml-inference]'
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

The metadata includes `model_version`, the exact `labels` array and measured `metrics`. No model upload endpoint exists. The singleton loads the trusted local artifact lazily. The binary model runs on CPU and leaves rule confidence unchanged; optional ONNX models use one CPU thread and a two-second inference termination timer. A missing/corrupt model or runtime failure triggers rules-only fallback. Restart after replacing model artifacts. Never load an untrusted joblib file.

## Offline pipeline smoke test

`create_tiny_checkpoint.py` creates a random, one-layer RoBERTa classifier and a fixture tokenizer locally. It is **test-only**, has no useful security accuracy, and must not be placed in the scanner's selected-model directory.

```bash
HF_HUB_OFFLINE=1 python ml/scripts/create_tiny_checkpoint.py
HF_HUB_OFFLINE=1 python ml/scripts/train.py --backbone ml/artifacts/tiny-checkpoint --output ml/artifacts/tiny-trained --epochs 1 --batch-size 4
python ml/scripts/export_onnx.py --checkpoint ml/artifacts/tiny-trained --output ml/artifacts/tiny-onnx
python ml/scripts/evaluate.py --model ml/artifacts/tiny-onnx --output ml/reports/tiny-smoke
python ml/scripts/quantize_onnx.py --model ml/artifacts/tiny-onnx --output ml/artifacts/tiny-int8 --selected ml/artifacts/tiny-selected
python ml/scripts/benchmark_inference.py --model ml/artifacts/tiny-selected --runs 20
```

The backend tests independently generate a tiny constant ONNX graph to exercise loading, token bounds, inference and singleton reuse without network access. These runtime tests are separate from the actual model-quality evaluation.

## References

- [CodeBERT model card](https://huggingface.co/microsoft/codebert-base)
- [Hugging Face Trainer](https://huggingface.co/docs/transformers/main_classes/trainer)
- [ONNX Runtime quantization](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html)

The new CrossVul binary study includes a CPU-trained CodeBERT classification head; its pretrained encoder is frozen. See [the data audit and model roles](TRAINED_MODELS.md). The default scanner still does not install this model.

## Expanded model comparison and ML Lab

Open `/model` for detailed explanations of **every traditional and pretrained model**, and `/model/lab` for measured experiments, dataset distributions, confusion matrices, error examples, linear feature associations and transformer learning histories. The server only reads saved JSON reports; it does not load all research models or perform training in a request.

```bash
# Four classical models, with validation-only hyperparameter selection
python ml/scripts/prepare_dataset.py
python ml/scripts/experiments.py

# Real small pretrained transformer, full fine-tuning
python ml/scripts/train.py --preset bert-tiny --output ml/artifacts/bert-tiny --epochs 8 --batch-size 8 --learning-rate 0.0001 --cpu
python ml/scripts/register_transformer.py --model ml/artifacts/bert-tiny --id bert-tiny --name "BERT Tiny (fine-tuned)"

# Controlled frozen-encoder comparison
python ml/scripts/train.py --preset bert-tiny --output ml/artifacts/bert-tiny-frozen --epochs 8 --batch-size 8 --learning-rate 0.0001 --freeze-encoder --cpu
python ml/scripts/register_transformer.py --model ml/artifacts/bert-tiny-frozen --id bert-tiny-frozen --name "BERT Tiny (frozen encoder)"

# CrossVul binary data and four lightweight models
python ml/scripts/prepare_crossvul.py
python ml/scripts/experiments.py --data ml/data/crossvul-prepared --task binary --prefix crossvul-

# For a CPU, use --task binary, --data ml/data/crossvul-prepared,
# --cpu, and --freeze-encoder for DistilBERT or CodeBERT.
```

Pass `--revision <commit>` to pin remote pretrained weights. The measured BERT Tiny run used commit `6f75de8b60a9f8a2fdf7b69cbd86d9e64bcb3837`. Add `--freeze-encoder` to train only the classification head. The output defaults to a directory named after the preset, so switching presets does not overwrite CodeBERT by default.

Reports are saved under `ml/reports/experiments/`. Refresh the ML Lab after training. Read [the detailed methodology](../docs/MODELS_AND_METHODOLOGY.md) for definitions, measured results and limitations. Only the compact logistic model is selected for the experimental Hybrid second opinion; its weak held-out result prevents score adjustments.
