# How CodeShield works

## Request flow

```text
React page → TanStack Query hook → API service → DTO mapper
                                              ↕ HTTP
FastAPI route → application service → repository functions → SQLite
                        ↓
              upload validation → static rules → local classifier → findings
```

Frontend components only receive domain objects. API services convert DTOs immediately, including snake-case fields, dates and null values. Query keys are centralized in `frontend/src/features/hooks.ts`. URL query parameters hold result filters so views can be bookmarked.

Backend code is intentionally grouped into a few readable files. Routes validate Pydantic input and call services. `database.py` is the only SQLAlchemy persistence layer. SQLite uses WAL, foreign keys and a busy timeout. UUIDs identify public resources.

## Scan lifecycle

1. The upload validator checks actual byte counts, supported extensions and UTF-8 text. ZIP members are inspected and read in memory; member paths are never extracted onto disk.
2. Valid source is saved in a randomly identified scan directory with restrictive permissions. The database receives only file metadata at this stage.
3. The user sees detected files and starts the scan. Only `uploaded` can transition to `queued`.
4. FastAPI runs the job in the background. A process-local lock permits one scan at a time. Do not start multiple Uvicorn workers.
5. The Python visitor follows selected assignments and aliases in a function. JS/TS uses line patterns with a small variable map. Static rules own all findings and remediation text.
6. Hybrid mode evaluates each rule candidate with the selected local TF-IDF/logistic regression classifier on CPU. It records a SAFE/VULNERABLE second opinion. Missing artifacts or runtime errors preserve rule evidence and confidence.
7. Findings are stored, a score is calculated, and complete source is removed even when the scan fails. Metadata, snippets, review decisions and notes remain.
8. A periodic cleanup checks abandoned uploads every minute. Startup marks interrupted jobs failed. Expired uploads need to be uploaded again.

Default bounds: 5 MB upload, 15 MB extracted content, 512 KB per file, 200 source files, 10,000 characters per line, 2,000 findings, and a 45-second cooperative scan deadline. The optional ONNX path uses one inference thread, a batch size of one, 256 tokens and a two-second termination timer. The static deadline is checked between files/candidates; it is not a hard process-level CPU limit. This is a single-user local app, not a hostile multi-tenant sandbox.

Unknown executable/binary extensions, unsafe paths, symlinks, encrypted/corrupt archives, duplicate file paths, and invalid encodings are rejected. Common non-source ZIP assets are skipped; dependency/build folders are ignored. Resource limits still apply to archive metadata before ignored members are processed.

## Static rule registry

All rule metadata is in `scanner.py`: IDs, categories, CWE, severity, explanations, recommendations and fixed illustrative patterns. Fifteen rules share one normalized finding shape. CWE IDs are specific; the OWASP field is a general review pointer, not a claimed version-specific mapping.

Python AST analysis recognizes selected Flask/Django input attributes and `input()`, common database sinks, commands, files and HTTP clients. Imports such as `from os import system as run` are resolved. Assignment overwrite and function scope reset avoid some obvious false positives. Integer/float conversion is recognized as a limited numeric sanitizer. Fixed executable argument lists with `shell=False` are distinguished from shell interpolation.

Limitations: no control-flow graph, interprocedural analysis, cross-file imports, comprehensive alias resolution, framework typing, or complete sanitizer model. The JS variable map is file-local and is not a full lexical-scope model. Dynamic properties, multiline JS expressions and complex sanitizers may be missed. HTML/JSON/SQL receive limited applicable patterns. Invalid Python fails the scan explicitly.

Long evidence lines are visibly truncated after 500 characters for bounded reports. Static line numbers still refer to the original file. Full source is not retrievable after scanning.

## Confidence policy

For the selected binary model, rule confidence `r` remains the final confidence. The model's SAFE/VULNERABLE label and score are displayed as a separate second opinion. Its scores are not calibrated probabilities. The optional category-classification ONNX path retains the following experimental fusion policy in `ml_service.py`:

- Matching category, `m >= 0.8`: `final = r + 0.1 * m * (1 - r)`.
- SAFE, `m >= 0.8`: `final = r * (1 - 0.35 * m)`.
- Otherwise: `final = r`.

Any different label, including SAFE, is recorded as disagreement. Every finding is retained. The API can filter on minimum final confidence, but the UI shows all findings by default. Model scores are not calibrated probabilities.

For example, in the optional category-classification ONNX path, rule confidence 0.85 and matching model confidence 0.90 yield 0.8635. A SAFE prediction of 0.90 yields 0.5823, while keeping the severity and evidence intact. In the deployed binary path, both predictions leave rule confidence at 0.85.

The model input contains language and bounded source, with the sink first to preserve it during truncation. A rule/category hint is deliberately omitted to avoid answer leakage. This is a documented simplification of the suggested prefix in the brief.

## Score and comparison

`score = max(0, round(100 - sum(per_rule_penalties)))`.

Each finding deducts a severity weight × final confidence. Weights: Critical 25, High 15, Medium 7, Low 3. Each rule's total penalty is capped at 30. Risk bands: 85–100 Low, 60–84 Moderate, 30–59 High, 0–29 Critical. These bands describe the heuristic score; individual high-severity findings still need review. Review status does not rewrite the original score.

Fingerprints hash rule ID, path and whitespace-normalized sink statement. Identical occurrences at different lines remain distinct findings; comparison treats matching fingerprints as a set. Line shifts survive comparison, file renames and changed sink statements do not. “Fixed” means absent in the later scan; “reopened” means the prior finding was marked fixed and its fingerprint is present again.

## Storage and deliberate simplifications

Four tables: projects, scans, findings and notes. Ownership is indexed and constrained; payloads are JSON. File metadata is part of a scan. Model metadata is in the trusted artifact directory. A single schema is created on startup without Alembic. Back up the SQLite data directory before changing storage code.

No authentication, server-side source browsing, dependency vulnerability feeds, multi-user permissions, large repository scheduling, or guaranteed vulnerability detection. Adding these should come after the demo is understood and tested.
