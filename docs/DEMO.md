# Five-minute college demonstration

1. Start the application using the root README. Open the landing page and explain that source stays local and is not executed.
2. Create a project called **Campus portal**. Paste the built-in example, or upload the two files in `samples/vulnerable`.
3. Choose **Hybrid**, validate, inspect detected file paths, then start. Explain that progress comes from polling the scan endpoint.
4. Open a finding. Show the exact sink line, source-to-sink evidence, CWE, safer example, rule confidence and the model's SAFE/VULNERABLE second opinion. The rule score stays unchanged.
5. Add a note and choose an appropriate review status. Download HTML or PDF from results.
6. Upload the files from `samples/corrected` to the same project and scan again. In history, compare to the previous scan.
7. Open **Model & methodology** and **ML Lab**. Explain the selected logistic regression model, the transformer comparisons, missing-model fallback, and the distinction between an encoder classifier and generative AI.
8. Show `ml/reports/experiments/crossvul-logistic.json`. Discuss its 0.595 test macro F1 and 43.0% false-positive rate on held-out repositories. These results do not prove real-world vulnerability-detection accuracy.

## Questions to prepare for

**Why combine rules and ML?** Rules produce explainable evidence; ML can supply a second, imperfect confidence signal. It cannot invent or erase static evidence.

**Why SQLite and background tasks?** They make a single-user project easy to understand and deploy. The tradeoff is one worker, a non-durable queue and limited concurrency.

**How is ZIP-slip prevented?** Member paths are validated and file contents are read in memory. Archive paths are never written to disk.

**Why can a scan miss issues?** Static analysis here has limited syntax/source/sink coverage and no cross-file reasoning. A clean result is not a security guarantee.

**Why separate training and deployment?** Training uses heavier dependencies; the deployed app uses the compact selected logistic regression artifact on CPU. The transformer experiments are retained for comparison.

**Which model is active?** The selected CrossVul TF-IDF/logistic regression model adds a binary second opinion to rule findings. Its limited test performance is why the app keeps the rule score unchanged.
