# Model evaluation

Measured on the indicated split. Tiny fixtures are smoke tests, not evidence of production accuracy.

- accuracy: 0.6363636363636364
- macro_precision: 0.42777777777777776
- macro_recall: 0.5606060606060607
- macro_f1: 0.4662698412698412
- false_positive_rate: 0.2727272727272727
- sample_count: 22
- model_size_bytes: 308572
- mean_latency_ms: 0.5714639978991314
- p95_latency_ms: 0.9102672862354665

| Class | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| SAFE | 0.800 | 0.727 | 0.762 | 11.0 |
| SQL_INJECTION | 0.500 | 1.000 | 0.667 | 1.0 |
| XSS | 0.000 | 0.000 | 0.000 | 1.0 |
| COMMAND_INJECTION | 1.000 | 1.000 | 1.000 | 1.0 |
| PATH_TRAVERSAL | 1.000 | 1.000 | 1.000 | 1.0 |
| HARDCODED_SECRET | 0.000 | 0.000 | 0.000 | 1.0 |
| UNSAFE_EVAL | 0.000 | 0.000 | 0.000 | 1.0 |
| UNSAFE_DESERIALIZATION | 0.500 | 1.000 | 0.667 | 1.0 |
| WEAK_CRYPTOGRAPHY | 0.333 | 1.000 | 0.500 | 1.0 |
| INSECURE_RANDOMNESS | 1.000 | 1.000 | 1.000 | 1.0 |
| SSRF | 0.000 | 0.000 | 0.000 | 1.0 |
| INSECURE_CONFIGURATION | 0.000 | 0.000 | 0.000 | 1.0 |

Full confusion matrix and binary metrics are in the accompanying JSON.
