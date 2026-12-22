# Models and methodology

The application explains these models at `/model`; `/model/lab` shows actual experiment reports. The scanner's deployed model status is independent of research reports. A trained experiment is not automatically selected for scanning.

## Two pipelines

**Scanning:** source validation → language detection → static rules → evidence candidates → selected local classifier → hybrid findings. Static rules supply paths, lines, CWE metadata, explanations and remediation. The selected binary classifier adds a second opinion to each existing finding; it does not change the rule confidence or risk score.

**Research:** reviewed labeled snippets → duplicate/group checks → train/validation/test split → train candidates → choose settings on validation → evaluate the selected checkpoint on test → inspect mistakes, cost and limitations.

The original classroom task is single-label classification into SAFE plus eleven vulnerability categories. The newer CrossVul study uses a binary SAFE/VULNERABLE task because its patch pairs do not reliably label an individual code window with one of those eleven categories. A real snippet may contain multiple vulnerabilities, which is a limitation of either task definition.

## Shared data and feature choices

The demonstration dataset has 88 original snippets in 44 vulnerable/fixed pairs. SAFE has 44 records; each vulnerable category has four. Splits contain 44 training, 22 validation and 22 test records. Related pairs stay together, and normalized duplicate code cannot appear across splits. `experiments.py` checks split integrity again before training. The separate CrossVul study retains 1,444 changed windows (998/162/284 train/validation/test), keeps repositories apart, and removes duplicate code. See [the preparation audit](../ml/TRAINED_MODELS.md).

Traditional models use character TF-IDF n-grams of length 2–4, capped at 20,000 features. TF measures within-snippet occurrence; IDF reduces the weight of patterns common across training snippets. The vocabulary and IDF are fitted on training text only. Validation/test text is transformed using that fixed vocabulary.

Transformer models receive subword tokens and contextual embeddings. BERT variants use WordPiece; CodeBERT uses byte-level BPE. The shared input includes language and code, never the expected label, explanation or corrected version. Maximum length is 256 tokens. The scanner puts the sink first to retain the statement during truncation.

## Traditional models

| Model | What it learns | Selection settings | Why include it? | Main limitation |
|---|---|---|---|---|
| Logistic regression | A linear feature weight per class; multiclass softmax scores | Balanced class weights, C in {0.5, 2.0} | Fast, compact, interpretable coefficients | Short pattern associations do not prove program semantics |
| Linear SVM | One-vs-rest maximum-margin boundaries | Balanced class weights, C in {0.5, 2.0} | Strong sparse-text baseline; compares the training objective with logistic regression | Margins are not calibrated probabilities |
| Complement Naive Bayes | Smoothed feature statistics from the complement of each class | Alpha in {0.1, 1.0} | Very cheap statistical text baseline, suited to imbalance | Correlated n-grams violate the independence approximation |
| Random forest | An ensemble of bootstrapped decision trees with feature subsampling | 100 trees, balanced weights, max depth 8 or unlimited | Nonlinear classical comparison | Can overfit small, sparse, high-dimensional data |

Linear coefficients displayed in the lab are **global correlations**, not causal explanations or per-finding proof. The app does not claim SHAP or attention-based explainability.

## Pretrained transformers

### BERT Tiny — trained here

`prajjwal1/bert-tiny` is a two-layer general-language BERT encoder with hidden size 128. The current 12-label classifier has 4,387,468 parameters. It uses an uncased WordPiece tokenizer; this loses some case distinctions important in code. It is a small transfer-learning baseline, not a model pretrained specifically to identify vulnerabilities.

The measured fine-tuning experiment uses weighted cross-entropy, learning rate 0.0001, batch size 8, up to eight epochs, fixed seed 42, and early stopping after two non-improving validation epochs. The best validation macro-F1 checkpoint is restored. The run stopped at epoch five, with epoch three selected.

A second measured **frozen-encoder ablation** keeps the pretrained encoder weights fixed and trains only the classifier head. It uses the same data, seed, learning rate and batch size. Early stopping can produce different stopping epochs. This asks whether updating the full representation helps under the limited training budget.

Both versions perform poorly here. That negative result must be reported: the dataset contains only two training examples per vulnerable category, so it cannot establish that a transformer is useful for deployment.

### DistilBERT — binary classification head trained here

`distilbert/distilbert-base-uncased` is a six-layer, distilled general-language encoder. Its teacher-based pretraining compresses BERT knowledge. The CrossVul experiment trains a binary classification head on CPU while freezing the encoder. Its score is measured in the ML Lab; this is not full encoder fine-tuning.

It uses uncased subwords, requires more resources than BERT Tiny, and has no guarantee of vulnerability-detection quality merely because it is pretrained.

### CodeBERT — binary classification head trained here

`microsoft/codebert-base` uses a 12-layer RoBERTa-style encoder, hidden size 768, and code/natural-language pretraining. The CrossVul experiment trains a binary classification head with the pretrained encoder frozen; it does not claim full CodeBERT fine-tuning. The preset can also train a 12-class head on a suitable dataset.

Code-specific pretraining is a hypothesis to test, not a promised improvement. The measured binary run checks whether it helps on these patch windows and reports CPU cost alongside accuracy.

### Random tiny RoBERTa — automated test fixture only

This is different from pretrained BERT Tiny. A locally generated random one-layer model checks that training, export, quantization and ONNX integration work without downloading weights. It has no useful security accuracy and is excluded from the research comparison.

## Metrics and interpretation

- **Accuracy:** total correct / total examples. SAFE dominance can make this misleading.
- **Per-class precision:** correct predictions of a class / all predictions of that class.
- **Per-class recall:** correct predictions of a class / actual examples of that class.
- **Per-class F1:** harmonic mean of precision and recall.
- **Macro F1:** mean of all per-class F1 scores; each class has equal weight. It drives validation selection.
- **False-positive rate:** SAFE examples predicted as any vulnerable class / all SAFE examples.
- **Confusion matrix:** rows are true labels; columns are predictions.
- **Mean/p95 latency:** warmed single-snippet CPU timings. They exclude server, storage and browser overhead and are machine-dependent.
- **Artifact size:** serialized learned model bytes; tokenizer/runtime dependencies and memory overhead are additional.

Reports store dataset fingerprints, selected settings, seed, training history where applicable, and prediction errors. Compare runs only when their data fingerprints match. Repeatedly changing models based on displayed test errors contaminates the test set; use validation errors for iteration and reserve test for the final report.

## Measured results from the demonstration corpus

| Model | Validation macro F1 | Test macro F1 | Test accuracy |
|---|---:|---:|---:|
| Logistic regression | 0.297 | 0.414 | 45.5% |
| Linear SVM | 0.284 | 0.399 | 68.2% |
| Complement Naive Bayes | 0.312 | 0.485 | 72.7% |
| Random forest | 0.389 | 0.239 | 50.0% |
| BERT Tiny, fine-tuned | 0.058 | 0.015 | 4.5% |
| BERT Tiny, frozen encoder | 0.031 | 0.021 | 4.5% |

These are measured on **22 test examples**, not representative production repositories. The random forest has the highest validation F1 in these runs; Naive Bayes has the highest observed test F1. Choosing the winner by that test result would introduce test-set selection bias. No model is automatically deployed.

The earlier standalone `train_baseline.py` report uses its original fixed logistic-regression settings. Its numbers are separate from the new validation-selected comparison and should not be substituted into the table.

## Measured results on CrossVul patch windows

This is a separate **binary** SAFE/VULNERABLE task. The 284 test windows come from
repositories absent from training and validation. All models below use the same
prepared-data fingerprint; the classroom results above must not be compared with
them as if they measured the same task.

| Model | Validation macro F1 | Test macro F1 | Test false-positive rate | Artifact |
|---|---:|---:|---:|---:|
| Logistic regression | 0.648 | 0.595 | 43.0% | 0.8 MB |
| Linear SVM | 0.666 | 0.591 | 44.4% | 0.8 MB |
| Complement Naive Bayes | 0.614 | 0.562 | 26.1% | 1.4 MB |
| Random forest | 0.648 | 0.551 | 51.4% | 4.1 MB |
| BERT Tiny, encoder fine-tuned | 0.499 | 0.500 | 37.3% | 16.7 MB |
| DistilBERT, encoder frozen | 0.450 | 0.495 | 45.8% | 255.4 MB |
| CodeBERT, encoder frozen | 0.415 | 0.444 | 10.6% | 475.5 MB |

These results show no reliable scanner improvement. The larger models consume much
more memory, and a patch window is a noisy proxy for the precise risky line.
CodeBERT's low false-positive rate comes with very low vulnerable recall: it found
only 21 of 142 vulnerable test windows.
Hybrid therefore uses the selected logistic model only to display a binary second
opinion for existing rule findings. It does not alter their scores or severity.
The other models help compare feature learning, transfer learning, errors, and CPU costs. See
[the dataset audit and reproduction notes](../ml/TRAINED_MODELS.md).

## Deployment and confidence fusion

The ML Lab serves saved JSON reports and adds no PyTorch requirement to the web server. The scanner loads at most one selected local model. The installed binary logistic classifier reports SAFE or VULNERABLE beside each static-rule finding. Its probabilities are not calibrated for scanner candidates, so Hybrid leaves the rule score unchanged and never removes evidence. Optional twelve-category ONNX fusion is a separate experimental path.

ONNX export verifies numerical parity. Quantization selection uses a maximum 0.02 absolute validation macro-F1 degradation. Deploying a weak model does not become appropriate just because it meets that relative tolerance.

## Sources

- [CrossVul original dataset](https://zenodo.org/records/4734050)
- [Logistic regression](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression)
- [Linear SVM](https://scikit-learn.org/stable/modules/svm.html)
- [Complement Naive Bayes](https://scikit-learn.org/stable/modules/naive_bayes.html#complement-naive-bayes)
- [Random forests](https://scikit-learn.org/stable/modules/ensemble.html#forest)
- [BERT Tiny](https://huggingface.co/prajjwal1/bert-tiny)
- [DistilBERT](https://huggingface.co/distilbert/distilbert-base-uncased)
- [CodeBERT](https://huggingface.co/microsoft/codebert-base)
