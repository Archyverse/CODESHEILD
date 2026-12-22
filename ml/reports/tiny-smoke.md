# Model evaluation

Measured on the indicated split. Tiny fixtures are smoke tests, not evidence of production accuracy.

- model_version: TEST-ONLY-tiny
- accuracy: 0.045454545454545456
- macro_precision: 0.003787878787878788
- macro_recall: 0.08333333333333333
- macro_f1: 0.007246376811594203
- false_positive_rate: 1.0
- sample_count: 22
- model_size_bytes: 237892
- mean_latency_ms: 0.15635987140492283
- p95_latency_ms: 0.19866248476319012

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| SAFE | 0.000 | 0.000 | 0.000 | 11.0 |
| SQL_INJECTION | 0.000 | 0.000 | 0.000 | 1.0 |
| XSS | 0.000 | 0.000 | 0.000 | 1.0 |
| COMMAND_INJECTION | 0.000 | 0.000 | 0.000 | 1.0 |
| PATH_TRAVERSAL | 0.000 | 0.000 | 0.000 | 1.0 |
| HARDCODED_SECRET | 0.045 | 1.000 | 0.087 | 1.0 |
| UNSAFE_EVAL | 0.000 | 0.000 | 0.000 | 1.0 |
| UNSAFE_DESERIALIZATION | 0.000 | 0.000 | 0.000 | 1.0 |
| WEAK_CRYPTOGRAPHY | 0.000 | 0.000 | 0.000 | 1.0 |
| INSECURE_RANDOMNESS | 0.000 | 0.000 | 0.000 | 1.0 |
| SSRF | 0.000 | 0.000 | 0.000 | 1.0 |
| INSECURE_CONFIGURATION | 0.000 | 0.000 | 0.000 | 1.0 |

Full confusion matrix and binary metrics are in the accompanying JSON.
