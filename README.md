# CodeShield

A simple college-project web app for reviewing source code security. Upload files or a ZIP, or paste code; inspect findings, track review decisions, compare scans, and download reports. Code is analyzed as text and is **never executed**.

**Rules-only and Hybrid scanning both run locally.** React + FastAPI + SQLite run as a single local server after building the frontend. The selected 0.8 MB scikit-learn model adds an experimental SAFE/VULNERABLE second opinion in Hybrid mode without changing rule scores. No Docker, hosted AI or network model service is needed. A missing model never blocks static scanning.

## Start here

Use Python **3.12+** and Node **22+**. Run these commands from the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e './backend[ml-inference-classical]'
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

After the first setup, `./scripts/start.sh` starts the built app again.

Open **http://127.0.0.1:8000**. The same server serves the API and the compiled React interface. API documentation is at **http://127.0.0.1:8000/docs**.

On Windows, activate with `.venv\Scripts\activate` and use `python` instead of `python3`. Quote dependency extras with double quotes in Command Prompt.

Optional demo data (from another terminal with the same virtual environment):

```bash
python backend/seed.py
```

This creates a project with vulnerable and corrected Flask/Express scans and writes `docs/sample-report.html`. With the selected model installed, a new Hybrid scan records model labels beside the rule findings.

## Development

Run the backend and frontend in separate terminals:

```bash
# Terminal 1, activated virtual environment
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2
npm run dev --prefix frontend
```

Open **http://localhost:5173**. Vite proxies API requests to FastAPI. `frontend/.npmrc` uses the legacy peer resolver to avoid an npm 10 peer-resolution error; dependencies and a reproducible lockfile are included.

## What works

- Project creation, project history, editing through the API, and deletion with UI confirmation.
- File/ZIP uploads and pasted snippets, language selection, validation preview, and live scan progress.
- Fifteen readable static rules covering SQL/command injection, XSS, path traversal, secrets, eval, deserialization, weak crypto/password hashes, insecure randomness, SSRF, CORS, debug configuration, and shell-enabled subprocesses.
- Python AST analysis with selected source/sink and assignment tracking; lightweight JS/TS patterns.
- Finding locations, escaped evidence, flow, explanation, safer examples, separate confidence signals, status, and notes.
- Search, severity/status/model-disagreement filtering, sorting, and paginated findings.
- JSON, escaped self-contained HTML, and PDF downloads.
- Earlier → later scan comparison: new, absent (“fixed”), unchanged, reopened, score change, model versions.
- Local CPU Hybrid classification with model labels, fallback, version information, and unchanged rule scores for the selected binary model. Optional ONNX experiments remain available.
- Offline paired ML fixtures, group-aware data preparation, measured classical baseline, and training/export/quantization scripts.

## Deliberately simple structure

```text
backend/
  app/
    main.py          HTTP routes and input schemas
    services.py      scan lifecycle, comparison, source cleanup
    database.py      SQLAlchemy models and small repository functions
    uploads.py       ZIP/path/text/size validation
    scanner.py       readable rule registry, AST visitor, score
    ml_service.py    local CPU classifier and hybrid confidence policy
    reports.py       JSON snapshot, escaped HTML, PDF
    config.py        environment configuration
  tests/             scanner, API, upload and ML tests
  seed.py
frontend/
  src/
    api/dto/         raw backend types
    api/             typed fetch client and domain-returning services
    mappers/         snake_case → camelCase and date conversion
    models/          frontend domain interfaces
    features/        query hooks and page components
    components/      reusable feedback and findings table
ml/
  configs/           central versioned label map
  data/fixtures/     88 original MIT-licensed paired examples
  scripts/           prepare, baseline, train, evaluate, export, quantize, benchmark
  reports/           actual measured baseline metrics
  artifacts/         ignored local weights; not shipped to Git
samples/
  vulnerable/        educational input only; never run these examples
  corrected/
docs/
  ARCHITECTURE.md
  DEPLOYMENT.md
  DEMO.md
  sample-report.html
```

The broad project brief has been reduced to focused modules instead of many layers and empty directories. File metadata is embedded in scan records; model metadata comes from the local artifact manifest. SQLite tables have typed IDs/ownership plus JSON payloads, with foreign keys and WAL enabled. The initial schema is created on startup; this MVP does not include Alembic or schema upgrades. See the architecture document for limitations and sensible next steps.

## Tests and formatting

```bash
source .venv/bin/activate
python -m pip install -e './backend[dev]'
python -m pytest backend/tests -q
python -m ruff check backend ml/scripts
python -m ruff format --check backend ml/scripts
npm test --prefix frontend
npm run lint --prefix frontend
npm run format:check --prefix frontend
npm run build --prefix frontend
```

The core tests never download a model. To include the real tiny ONNX runtime test:

```bash
python -m pip install -e './backend[ml-inference]' onnx scikit-learn
python -m pytest backend/tests -q
```

The dataset test needs scikit-learn; see `backend[dev]` for the complete test dependency set. Tiny test models are not security classifiers and are never installed as the default model.

## Data-science workspace

The **Model & methodology** page explains logistic regression, linear SVM, Complement Naive Bayes, random forest, BERT Tiny, DistilBERT and CodeBERT: features, training, output, strengths, limitations and role.

The **ML Lab** at `/model/lab` contains measured classroom-fixture runs and a separate CrossVul binary study with four classical models, BERT Tiny, DistilBERT, and CodeBERT. It includes dataset/class distributions, validation/test comparisons, confusion matrices, per-class metrics, errors and training histories. Only reports on the same dataset appear together in its comparison table. Research reports do not automatically deploy classifiers into scanning.

Hybrid is active with the selected logistic-regression artifact in `ml/artifacts/selected/`. It labels existing rule findings and highlights disagreement. Its 43.0% false-positive rate on the balanced CrossVul test set is too high to use for score adjustments, so rule confidence and severity stay unchanged. If the model is absent or fails, the app falls back to rules-only scanning.

See [the CrossVul data audit and model roles](ml/TRAINED_MODELS.md), [the full methodology](docs/MODELS_AND_METHODOLOGY.md), and the [experiment commands](ml/README.md#expanded-model-comparison-and-ml-lab).

## Optional machine learning

For the full command reference and provenance, see [ml/README.md](ml/README.md).

```bash
# Lightweight reproducible baseline; no model download
python -m pip install scikit-learn
python ml/scripts/prepare_dataset.py
python ml/scripts/train_baseline.py

# Separate training environment is recommended; a GPU is optional but much faster
python -m pip install -e './backend[ml-training]'
python ml/scripts/train.py --epochs 3 --batch-size 4
python ml/scripts/evaluate.py --model ml/artifacts/codebert --runtime torch --output ml/reports/codebert
python ml/scripts/export_onnx.py --checkpoint ml/artifacts/codebert --output ml/artifacts/onnx
python ml/scripts/quantize_onnx.py --model ml/artifacts/onnx --output ml/artifacts/int8 --selected ml/artifacts/selected
python ml/scripts/evaluate.py --model ml/artifacts/selected --output ml/reports/selected-test
python ml/scripts/benchmark_inference.py --model ml/artifacts/onnx
python ml/scripts/benchmark_inference.py --model ml/artifacts/int8

# Only for an optional ONNX runtime experiment
python -m pip install -e './backend[ml-inference]'
```

Restart the app after installing artifacts. The current Hybrid runtime reads `ml/artifacts/selected/{model.joblib,metadata.json}`; optional ONNX runs use `{model.onnx,tokenizer.json,metadata.json}`. Scans never download anything or contact Hugging Face.

**Measured baseline:** 44 training and 22 test fixture records; accuracy **63.64%**, macro precision **0.428**, macro recall **0.561**, macro F1 **0.466**, false-positive rate **27.27%**; model size **308,572 bytes**; mean/p95 single-snippet CPU inference **0.57/0.91 ms** in this environment. These tiny, hand-authored fixtures are for reproducibility, not a credible generalization benchmark. Full per-class, confusion-matrix and binary metrics are in `ml/reports/baseline.json`.

The optional pipeline was smoke-tested end to end using a tiny random encoder: training, evaluation, numerical-parity export, int8 quantization and CPU benchmarking. That test artifact is not installed as the app model.

The CrossVul CodeBERT classification head was trained with its encoder frozen. It is a research comparison, not the deployed model. Rules-only mode remains available.

## Low-spec deployment

Build the frontend once; the deployment server does not need to keep Node running. Run **one Uvicorn worker**, without `--reload`. The selected classical Hybrid model is compact enough for a modest machine; the transformer checkpoints are not loaded by the web server. See [deployment instructions](docs/DEPLOYMENT.md) for environment settings, backup, cleanup, and a Linux service example. Hardware requirements are starting estimates, not benchmarked guarantees.

## Limits you should know

This is an educational reviewer, not proof that code is secure. It does not perform cross-file data flow, dependency auditing, full JS parsing, authentication, or multi-user isolation. Some safe patterns may be flagged and some vulnerabilities will be missed. Python must parse successfully; invalid Python fails the scan instead of receiving a misleading clean score. `.sql` files are not automatically treated as SQL injection.

Source evidence can include secrets, and is retained in the local database and reports. Complete uploads are deleted after processing; abandoned uploads expire after 24 hours by default. Local single-user use is the intended deployment.

Recommended next steps: add more independently reviewed fixtures, improve context-sensitive taint tracking, calibrate model confidence on real held-out repositories, add schema migrations, and add authentication before any shared deployment.
