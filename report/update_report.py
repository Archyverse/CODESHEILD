"""Refresh the existing seminar report without changing its college template."""

from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "report/output/CodeShield_Seminar_Report.docx"
OUTPUT = ROOT / "report/output/CodeShield_Seminar_Report_Updated.docx"

doc = Document(SOURCE)


def replace(index, starts_with, value):
    paragraph = doc.paragraphs[index]
    assert paragraph.text.startswith(starts_with), (index, paragraph.text[:70])
    paragraph.text = value


replace(100, "CodeShield is a local", "CodeShield is a local web application for reviewing possible security weaknesses in source code. It accepts pasted code, source files or ZIP archives and inspects them without executing them. Fifteen rules provide file and line locations, severity, CWE references and safer examples. The application stores review decisions in SQLite and exports HTML, PDF and JSON reports. A data-science study trained four traditional classifiers and three pretrained encoder models on short vulnerable and patched code windows from CrossVul. After filtering, 1,444 windows were divided by repository into 998 training, 162 validation and 284 test examples. Logistic regression reached 0.595 test macro F1; its false-positive rate was 43.0% on the balanced test set. BERT Tiny, DistilBERT and CodeBERT did not improve that result. Hybrid scanning now shows the compact logistic model's SAFE or VULNERABLE assessment beside rule findings, but does not alter their rule scores. The evaluation is too weak to claim reliable detection on new projects. CodeShield therefore keeps static evidence central while making the model study reproducible and visible.")
replace(101, "Keywords:", "Keywords: source code security; static analysis; CrossVul; TF-IDF; pretrained encoders; hybrid scanning")
replace(133, "Alongside the scanner", "Alongside the scanner, the project compares four traditional classifiers with BERT Tiny, DistilBERT and CodeBERT. The main experiment uses CrossVul vulnerable and patched code windows from Python, JavaScript and TypeScript. The ML Lab records one repository-separated split, validation choices, held-out results, confusion matrices and errors. Hybrid mode uses the selected lightweight model as a second opinion for existing rule findings; it does not treat the model label as proof of a vulnerability.")
replace(155, "The scanning sequence", "The scanning sequence is: accept source; validate paths, size and encoding; identify supported languages; run static analysis; create findings; optionally classify each rule finding with a local binary model; calculate the rule-based score; store results; remove full uploaded source; and present evidence and reports. Hybrid mode shows the model label and disagreement. Because its scores are not calibrated for scanner alerts, it does not change the rule confidence or remove a finding.")
replace(160, "The experiment dataset", "The main experiment uses the published CrossVul archive of vulnerable and patched files. Preparation retains short replacement hunks with nearby context from Python, JavaScript and TypeScript, rejects inaccessible files and large rewrites, and removes duplicate or conflicting code. It retains 1,444 binary-labeled windows: 722 before-patch VULNERABLE windows and 722 after-patch SAFE windows. A changed window is only a proxy label; a patch may include unrelated edits. The earlier 88 hand-authored records remain classroom fixtures for the twelve-category pipeline, not the main evaluation set. The suggested Kaggle collection contained 1,000 rows but only ten distinct snippets; the suggested Hugging Face collection yielded 29 usable vulnerable-only snippets. Neither was mixed into this binary comparison.")
replace(161, "Table 3.1", "Table 3.1 CrossVul preparation and repository split")
replace(163, "The split is performed", "All windows from a repository stay in one split: 235 repositories in training, 29 in validation and 75 in test. Exact code is excluded across splits, and each model uses the same 998/162/284 records. TF-IDF is fitted only on training text; validation selects settings or checkpoints. The balanced patch set does not represent the mostly safe code encountered in ordinary projects, so its false-positive rate is not a field estimate.")
replace(167, "3.5", "3.5 Pretrained encoder experiments")
replace(168, "BERT Tiny is", "BERT Tiny starts from a two-layer general-language pretrained encoder. Its encoder and binary head were fine-tuned for three CPU epochs with class-weighted loss, batch size 16 and learning rate 0.00005; the best validation checkpoint was used for testing. The existing twelve-category classroom run remains in the ML Lab as a separate experiment. Transformer tokens can represent nearby context, but attention does not verify a source-to-sink security path.")
replace(169, "DistilBERT and CodeBERT", "DistilBERT and CodeBERT were also downloaded and trained on the CrossVul binary task. To fit a modest CPU machine, their pretrained encoders were frozen and only the classification heads were trained. DistilBERT ran for three epochs and CodeBERT for two. These are head-training experiments, not claims of full encoder fine-tuning. A random tiny encoder is used only in automated training and export tests, and its output is excluded from the research comparison.")
replace(171, "Accuracy is", "Accuracy is the share of correctly classified test windows. Precision measures how many predictions of a class were correct; recall measures how many actual members of that class were found. F1 combines precision and recall. Macro F1 averages the SAFE and VULNERABLE F1 values equally and guides validation selection. The false-positive rate is the share of patched SAFE windows predicted VULNERABLE. The confusion matrix, artifact size and warmed CPU latency help interpret each score. These labels are patch-derived, not expert confirmation that every individual window is exploitable or safe.")
replace(182, "Six saved", "Seven saved CrossVul reports use the same data fingerprint and repository-separated split. Table 4.1 presents validation macro F1, held-out test macro F1 and the test false-positive rate. The 284 test windows come from repositories absent from training and validation. The earlier six classroom-fixture reports remain accessible in the ML Lab but are not directly compared with this binary task.")
replace(183, "Table 4.1", "Table 4.1 CrossVul binary model comparison")
replace(185, "Random forest", "Linear SVM had the highest validation macro F1 (0.666), while logistic regression had a test macro F1 of 0.595. This difference is too small to claim superiority on other projects. BERT Tiny reached 0.500, DistilBERT 0.495 and CodeBERT 0.444. CodeBERT detected only 21 of 142 vulnerable test windows. These negative results show that pretrained weights and a larger network did not solve the weak-label problem in this experiment.")
replace(186, "The ML Lab", "The ML Lab presents dataset balance, model comparisons, confusion matrices, per-class scores, errors and transformer learning history. The compact logistic regression artifact (about 0.8 MB) is installed for Hybrid mode because it provides a fast probabilistic second opinion on a CPU. Its 43.0% test false-positive rate prevents the program from using it to raise or lower rule confidence. Rules still supply every finding, location, explanation and score; Hybrid simply records the model label, score and any disagreement.")
replace(188, "Figure 4.3", "Figure 4.3 ML Lab overview of model experiments")
replace(190, "The project verification", "The project verification run passed 62 backend tests and 17 frontend tests, including an end-to-end Hybrid scan with the installed binary model. The production frontend build and formatting checks also passed. Tests cover rules, upload validation, scan and report flow, local model fallback, repository split leakage and experiment-report handling. These checks establish software behavior in the test environment; they do not establish vulnerability-detection accuracy.")
replace(191, "The scanner", "The scanner has no complete interprocedural or cross-file data-flow analysis, dependency vulnerability feed or full JavaScript parser. It is intended for one local user and runs one scan at a time. CrossVul patch windows carry weak labels, and even the best model produced substantial false alarms. Hybrid therefore exposes the model as an experimental second opinion while preserving the static score and evidence.")
replace(195, "CodeShield provides", "CodeShield provides a local workflow for inspecting source code without executing it. Static rules produce reviewable locations and explanations, while project history, notes, comparisons and reports support follow-up. Seven CrossVul experiments compare low-cost text classifiers with pretrained encoders on repository-separated data. Their held-out results remain weak. Hybrid mode demonstrates local model integration transparently: it shows a binary second opinion but keeps decisions and scores anchored to rule evidence. The project illustrates both a working scanner and the importance of evaluating model quality before relying on its output.")
replace(197, "The next data-science", "The next data-science step is to collect independently reviewed code examples with precise vulnerable lines and safer counterparts from more repositories. Evaluation should preserve repository boundaries, detect near duplicates, report false positives on naturally imbalanced code, and use a final untouched external test set. Better labels may support category-specific or multi-label models and calibrated probabilities.")
replace(198, "On the scanner side", "On the scanner side, improved control-flow and cross-file reasoning could reduce missed cases and false positives. Model confidence should affect priority only after calibration and independent validation on actual rule candidates. Full fine-tuning of larger code models could be revisited if higher-quality labels and suitable compute become available. A shared deployment would also require authentication, stronger isolation and operational monitoring.")

# Begin the comparison on a new page so its seven-row table is not split.
doc.paragraphs[181].paragraph_format.page_break_before = True
doc.paragraphs[186].paragraph_format.keep_together = True

# Keep the template's image size and placement; update only the screenshot bytes.
blip = doc.paragraphs[187]._p.xpath(".//a:blip")[0]
image_part = doc.part.related_parts[blip.get(qn("r:embed"))]
assert image_part.content_type == "image/jpeg"
image_part._blob = (ROOT / "presentation/assets/ml-lab-table-slide.jpg").read_bytes()

table = doc.tables[5]
dataset_rows = [
    ("Measure", "Count", "Interpretation"),
    ("Retained windows", "1,444", "722 vulnerable and 722 patched windows"),
    ("Training", "998", "235 repositories; fit features and weights"),
    ("Validation", "162", "29 repositories; select settings"),
    ("Test", "284", "75 unseen repositories; final evaluation"),
    ("Accepted file pairs", "894", "Before/after pairs before duplicate filtering"),
    ("Languages", "3", "Python, JavaScript and TypeScript"),
]
for row, values in zip(table.rows, dataset_rows, strict=True):
    for cell, value in zip(row.cells, values, strict=True):
        cell.text = value

table = doc.tables[6]
new_row = table.add_row()
results = [
    ("Model", "Validation macro F1", "Test macro F1", "Test FPR"),
    ("Logistic regression", "0.648", "0.595", "43.0%"),
    ("Linear SVM", "0.666", "0.591", "44.4%"),
    ("Complement Naive Bayes", "0.614", "0.562", "26.1%"),
    ("Random forest", "0.648", "0.551", "51.4%"),
    ("BERT Tiny", "0.499", "0.500", "37.3%"),
    ("DistilBERT head only", "0.450", "0.495", "45.8%"),
    ("CodeBERT head only", "0.415", "0.444", "10.6%"),
]
for row, values in zip(table.rows, results, strict=True):
    for cell, value in zip(row.cells, values, strict=True):
        cell.text = value

doc.tables[3].rows[1].cells[1].text = "CrossVul preparation and repository split"
doc.tables[3].rows[2].cells[1].text = "CrossVul binary model comparison"
doc.tables[3].rows[2].cells[2].text = "10"
doc.tables[2].rows[3].cells[2].text = "11"
for row in doc.tables[1].rows:
    title = row.cells[0].text.strip()
    if title == "Chapter 5  Conclusion and Future Scope":
        row.cells[1].text = "12"
    elif title == "References":
        row.cells[1].text = "13"
doc.add_paragraph('[9] Nikitopoulos, Georgios, et al. "Cross-Language Vulnerability Dataset with File Changes and Commit Messages." Zenodo, version 2.0, 2021. https://doi.org/10.5281/zenodo.4734050.')
doc.add_paragraph('[10] Kaggle. "Code Vulnerabilities Dataset." https://www.kaggle.com/datasets/ziya07/code-vulnerabilities-dataset. Accessed September 24, 2026.')
doc.add_paragraph('[11] Hugging Face. "software_vulnerabilities_dataset." https://huggingface.co/datasets/darkknight25/software_vulnerabilities_dataset. Accessed September 24, 2026.')

doc.save(OUTPUT)
print(OUTPUT)
