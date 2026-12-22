# CodeShield model experiments

The scanner's source locations, CWE labels, explanations, and fixes come from static
rules. The models below are **research comparisons in the ML Lab**. Their measured
quality does not justify using them to change rule scores. The selected logistic
regression model is installed for Hybrid scanning as a displayed second opinion.
The other reports remain research comparisons in the ML Lab.

## Data used

The main experiment reads the original [CrossVul archive](https://zenodo.org/records/4734050)
(archive MD5 `aa95465e9dc98ce222ab2f3aa7af5997`). We only use Python,
JavaScript, and TypeScript file pairs. The preparation script takes a short changed
replacement hunk and two lines of surrounding context from the vulnerable and
patched file. It drops inaccessible `404` files, missing pairs, large rewrites, and
duplicate or conflicting code. No downloaded code is executed.

After filtering, the binary task has 1,444 windows: 998 training, 162 validation,
and 284 test. These are balanced between `SAFE` (patched) and `VULNERABLE`
(pre-patch). All windows from one repository remain in one split, and exact code
cannot cross splits. The test split has 75 unseen repositories. The preparation
audit is `ml/data/crossvul-prepared/audit.json`.

**Important limitation:** a patch can change formatting, refactor unrelated code,
or edit a line near the actual flaw. `SAFE` means the *post-patch window*, not a
verified safe code fragment. These are weak labels for individual scanner findings.
Also, a balanced patch corpus cannot estimate the false-positive rate on normal,
mostly safe projects.

The user-suggested Kaggle dataset was downloaded and audited. Its 1,000 rows have
only 10 distinct code snippets, so it was excluded from training and evaluation.
The Hugging Face dataset was also downloaded. After parsing its irregular JSON,
filtering to supported languages and known categories, and removing duplicates,
only 29 usable snippets remain, all labeled vulnerable. It was excluded from this
binary comparison because it has no matching safe examples and uses a different
labeling method. The raw downloads and importer outputs are under `ml/data/`.

## What each model contributes

| Model | Input representation | What it tests | Scan role |
|---|---|---|---|
| Logistic regression | Character TF-IDF, 2–4 grams | Fast, explainable linear baseline | Active Hybrid second opinion; scores unchanged |
| Linear SVM | Same TF-IDF | Whether a margin objective helps | Research only |
| Complement Naive Bayes | Same TF-IDF | Cheap statistical baseline | Research only |
| Random forest | Same TF-IDF | Nonlinear pattern interactions | Research only |
| BERT Tiny | Pretrained WordPiece encoder | Small CPU-friendly contextual model | Research only |
| DistilBERT | Pretrained general-language encoder | Larger contextual encoder; head-only CPU experiment | Research only |
| CodeBERT | Pretrained code-oriented encoder | Whether code pretraining helps; head-only CPU experiment | Research only |

The four classical models train from the labeled snippets. The transformers start
with pretrained weights, then train a binary classification head. BERT Tiny updates
its encoder as well; the larger two use `--freeze-encoder` to make this college
experiment feasible on a CPU. The ML Lab reports show macro F1, false-positive
rate, class-by-class errors, latency, and artifact size. Settings are selected on
validation only, with a final held-out test evaluation. Read the reports, rather
than treating model size or pretraining as evidence of security accuracy.

The held-out test macro F1 scores are: logistic regression 0.595, linear SVM
0.591, Complement Naive Bayes 0.562, random forest 0.551, BERT Tiny 0.500,
DistilBERT 0.495, and CodeBERT 0.444. The best score is still too weak for
changing rule confidence in the scanner. CodeBERT recognized only 21 of the 142
vulnerable test windows, despite its low false-positive rate. The complete
confusion matrices and timings are in `ml/reports/experiments/crossvul-*.json`.

## Reproduce locally

From the project root, in the project virtual environment:

```bash
python ml/scripts/prepare_crossvul.py
python ml/scripts/experiments.py --data ml/data/crossvul-prepared --task binary --prefix crossvul-
```

For a transformer, run `ml/scripts/train.py` with `--task binary`,
`--data ml/data/crossvul-prepared`, a `--preset` (`bert-tiny`, `distilbert`, or
`codebert`), `--cpu`, and an explicit `--output`. Use `--freeze-encoder` for the
larger models on a low-memory CPU. Then register the measured checkpoint with
`ml/scripts/register_transformer.py`. Downloading the public backbone is needed
only for training; the application does not fetch a model at runtime.

The older 12-category classroom fixture experiments use a different dataset and
task. The ML Lab shows only reports with a matching data fingerprint together in
the comparison table.
