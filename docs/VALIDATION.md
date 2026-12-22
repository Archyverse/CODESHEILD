# Validation record

These checks demonstrate reproducible application behavior, not a security certification.

- **Application:** 62 backend tests and 18 frontend tests passed. The backend checks include an end-to-end Hybrid scan using the installed binary model, fallback behavior, upload bounds, static findings, scoring, reports and API behavior. Python lint, frontend formatting and the production TypeScript/Vite build passed.
- **Data:** The CrossVul preparation audit records 1,444 retained changed windows. Related windows remain together in a repository-disjoint 998/162/284 train/validation/test split, with duplicate code removed. The Kaggle and Hugging Face datasets were inspected but not used for the main training because the former has only ten unique snippets and the latter's usable rows are all vulnerable.
- **Experiments:** Four TF-IDF classifiers and three pretrained encoder classifiers were trained and evaluated on the same held-out repository split. Their per-model metrics and settings are in `ml/reports/experiments/crossvul-*.json`. The selected logistic regression model achieved test macro F1 0.595 and a 43.0% false-positive rate on 284 test windows. These patch-window labels are a limited proxy for real vulnerability detection.
- **Deployment:** The selected trusted local artifact is `ml/artifacts/selected/model.joblib`. The running application's model-status endpoint reports `crossvul-logistic-v1` available. Hybrid mode displays its SAFE/VULNERABLE second opinion on rule findings while retaining rule confidence, severity, evidence and score. Training dependencies and transformer checkpoints are not loaded by the web process.
- **Presentation and report:** The updated 14-slide SIRE deck and 23-page seminar report were rendered and inspected. Both identify the selected model, all seven measured comparisons and the deployment limitation; editable student placeholders remain.

Run the commands in the root README to repeat application checks. Earlier fixture and tiny-ONNX experiment results remain in `ml/reports/` for comparison; they are not the deployed model's quality measurements.
