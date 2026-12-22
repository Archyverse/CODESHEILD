# CodeShield college presentation content

The accompanying PowerPoint follows all 14 slides in `SIRE-Template.pptx`. Replace `{{NAME}}`, `{{REGD. NO}}` and `{{SEMESTER}}` on slide 1. The text below is the copy in the deck; the short notes are useful when presenting. The screenshots are from the running local CodeShield application, not stock images.

## 1. Title

**CodeShield**  
Local Code Vulnerability Scanner and ML Study  
Presented by: `{{NAME}}` · `{{REGD. NO}}` · `{{SEMESTER}}`

Say: This project has a local code scanner and a separate data science workbench. The scanner runs on a modest computer; the workbench compares learned models.

## 2. Content

- Problem and background
- System design and tools
- Scanning and model methodology
- Measured outcomes and limitations
- Learning outcomes and future scope

## 3. Introduction

- CodeShield reviews source code locally without executing it.
- It identifies risky patterns and shows file, line, severity and safer examples.
- Users can review findings, compare scans and export reports.
- A separate ML Lab compares models on labeled code snippets.

Say: Static rules create the findings. Hybrid adds a local binary model's second opinion to each finding without changing its score.

## 4. Background Study

- Static analysis inspects source code without running the program.
- Rules give traceable evidence, but incomplete context can cause false alarms.
- Classical ML learns code patterns from labeled examples.
- Pretrained transformers learn contextual token representations, then need task fine-tuning.

Say: Static rules and classifiers solve different parts of the problem. Rules identify a location to inspect. Models predict a class from a snippet, and must be evaluated on unseen examples.

## 5. Problem Statement / Area of Work

- Student projects need understandable code security feedback that runs locally.
- A label alone does not show which statement needs review.
- Large models can be costly to train and serve on modest hardware.
- Goal: build an explainable scanner and compare lightweight ML with pretrained encoders.

## 6. Technologies & Tools Used

- Frontend: React, TypeScript and Vite
- Backend: FastAPI, Pydantic and SQLAlchemy with SQLite
- Static analysis: Python AST and selected JavaScript/TypeScript patterns
- ML experiments: scikit-learn, PyTorch and Hugging Face Transformers
- Local Hybrid inference: scikit-learn on CPU; ONNX remains optional

Say: One FastAPI process serves the built web app and API. The ordinary scanner needs neither PyTorch nor a hosted service.

## 7. Technical Implementation

- Validated upload or pasted code starts a background scan.
- Fifteen rules create file- and line-level findings.
- SQLite keeps review decisions, history and reports.
- The demo scan found 8 issues in 2 intentionally unsafe files.

Image: [scan-results.png](assets/scan-results.png). The screenshot shows the actual intentionally vulnerable demonstration, with score 1/100. That score is a heuristic for this fixture, not proof of general security quality.

Say: The user can inspect each finding, mark a status, add a note, compare before/after scans, and download HTML, PDF or JSON reports. Source code is analyzed as text and never run.

## 8. Methodology / Work Flow

- CrossVul: 1,444 windows; 998 train, 162 validation, 284 test.
- Repositories and duplicate code stay in separate splits.
- TF-IDF feeds four traditional classifiers.
- BERT Tiny was fine-tuned; DistilBERT and CodeBERT heads were trained.
- Hybrid adds a logistic-regression second opinion to rule findings.

Image: [ml-lab-table-slide.jpg](assets/ml-lab-table-slide.jpg). It shows the current CrossVul comparison in the ML Lab.

### Model details for speaking or questions

| Model | Input and principle | Why included | Main limitation | Project status |
|---|---|---|---|---|
| Logistic regression | Character TF-IDF 2–4-grams; weighted linear class scores and softmax | Fast, compact reference with inspectable feature weights | Surface patterns do not establish program semantics | Trained; selected for Hybrid second opinion |
| Linear SVM | Same TF-IDF; one-vs-rest maximum-margin boundaries | Tests a margin objective on sparse text | Decision margins are not calibrated probabilities | Trained and measured |
| Complement Naive Bayes | Same TF-IDF; smoothed statistics from examples outside each class | Very inexpensive statistical baseline | Overlapping character patterns violate its independence approximation | Trained and measured |
| Random forest | Same TF-IDF; 100 bootstrapped decision trees | Tests nonlinear feature interactions | Can memorize a tiny, sparse dataset and cost more at inference | Trained and measured |
| BERT Tiny | WordPiece tokens and a small contextual encoder | Small pretrained encoder practical for CPU experiments | General-language, uncased pretraining | Binary encoder fine-tuned and measured |
| DistilBERT | Six-layer general-language encoder | Larger contextual comparison | More compute than BERT Tiny | Binary head trained and measured; encoder frozen |
| CodeBERT | Code and text pretrained encoder | Test whether code pretraining helps | Large memory and CPU cost | Binary head trained and measured; encoder frozen |

The current CrossVul task has two labels: before-patch VULNERABLE and after-patch SAFE. It has 284 test windows from 75 unseen repositories. Patch context is an imperfect label for an individual line. The older 12-category classroom fixtures remain in the ML Lab but are not directly compared with these binary runs.

## 9. Outcome/Result

| Model | Validation macro F1 | Test macro F1 | Test FPR |
|---|---:|---:|---:|
| Logistic regression | 0.648 | 0.595 | 43.0% |
| Linear SVM | 0.666 | 0.591 | 44.4% |
| Complement Naive Bayes | 0.614 | 0.562 | 26.1% |
| Random forest | 0.648 | 0.551 | 51.4% |
| BERT Tiny | 0.499 | 0.500 | 37.3% |
| DistilBERT head only | 0.450 | 0.495 | 45.8% |
| CodeBERT head only | 0.415 | 0.444 | 10.6% |

Say: These are actual saved results on 284 windows from unseen repositories. Linear SVM had the highest validation F1. Logistic regression has a 43% false-positive rate on this balanced patch set; that is why Hybrid shows its label but leaves rule scores unchanged. CodeBERT found only 21 of 142 vulnerable test windows.

Optional image if you want to show before/after scanning: [scan-comparison.png](assets/scan-comparison.png). The deliberately vulnerable fixture scored 1/100; the corrected fixture scored 100/100 under the implemented rules.

## 10. Challenges

- Patch windows are weak labels, not proof that each line is vulnerable.
- The best test macro F1 was 0.595; logistic regression had 43% false positives.
- Larger pretrained encoders did not improve this binary task.
- Hybrid preserves rule findings and scores, with a local fallback.

Say: A patch can include formatting or an unrelated change. The scanner also has limited cross-file analysis and incomplete JavaScript parsing. The model should be treated as a review cue, not an exploit verdict.

## 11. Skills & Learning Outcomes

- Built a full-stack local application with validated uploads and persistent scan history.
- Implemented and tested source-code rules with actionable evidence.
- Prepared grouped train, validation and test splits to reduce data leakage.
- Trained and compared four traditional and three pretrained models.
- Integrated a CPU-friendly Hybrid second opinion with honest limits.

## 12. Conclusion

- CodeShield delivers a working local scanner with 15 explainable rules.
- Seven CrossVul models were measured; best test macro F1 was 0.595.
- Hybrid displays a model second opinion without changing rule scores.
- Future work needs precise labels, broader tests and calibrated scores.

Say: The active model is the compact logistic classifier. DistilBERT and CodeBERT were trained as research comparisons, with frozen encoders to fit a modest CPU. Better labels and independent testing are needed before using any model to change scan priority.

## 13. References

- [CrossVul dataset](https://zenodo.org/records/4734050) (Zenodo DOI 10.5281/zenodo.4734050)
- CodeShield [README](../README.md) and [model methodology](../docs/MODELS_AND_METHODOLOGY.md)
- [scikit-learn User Guide](https://scikit-learn.org/stable/user_guide.html) and [MITRE CWE](https://cwe.mitre.org/)
- Hugging Face model cards: [BERT Tiny](https://huggingface.co/prajjwal1/bert-tiny), [DistilBERT](https://huggingface.co/distilbert/distilbert-base-uncased), [CodeBERT](https://huggingface.co/microsoft/codebert-base)

The measured result table comes from `ml/reports/experiments/crossvul-*.json` in this project. The screenshots were captured from the local application.

## 14. Thank You

**Thank You**  
Questions?

If time remains, demonstrate one scan and the ML Lab. Explain that results require human review.

## Image files

- [Scanner results](assets/scan-results.png), used on slide 7
- [Current ML Lab comparison](assets/ml-lab-table-slide.jpg), used on slide 8
- [Current ML Lab data overview](assets/ml-lab-crossvul.png), available for a handout
- [Before/after scan comparison](assets/scan-comparison.png), optional for a live explanation or an extra slide

The university emblem comes from the supplied PowerPoint template and remains embedded in the deck. The outcome table is editable PowerPoint content.
