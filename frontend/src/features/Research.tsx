import { useState } from 'react';
import { Link } from 'react-router-dom';
import { FlaskConical, RefreshCw } from 'lucide-react';
import { useExperiments } from './researchHooks';
import { PageTitle, Loading, ErrorBox, Badge, Empty } from '../components/shared';
import type { Experiment } from '../models/research';
const pct = (v: number | null) => (v === null ? 'Not available' : `${(v * 100).toFixed(1)}%`);
function Distribution({ values }: { values: Record<string, number> }) {
  const max = Math.max(1, ...Object.values(values));
  return (
    <div className="distribution">
      {Object.entries(values).map(([label, n]) => (
        <div key={label}>
          <span>{label.replaceAll('_', ' ')}</span>
          <meter aria-label={label} min={0} max={max} value={n} />
          <b>{n}</b>
        </div>
      ))}
    </div>
  );
}
function ExperimentDetail({ run }: { run: Experiment }) {
  const m = run.testMetrics;
  return (
    <>
      <div className="panel-heading">
        <div>
          <h2>{run.name}</h2>
          <small>
            {run.family} · held-out test set · {m.sampleCount} examples
          </small>
        </div>
        <Badge value="Measured" />
      </div>
      <div className="panel-content">
        <div className="research-metrics">
          {[
            ['Macro precision', pct(m.macroPrecision)],
            ['Macro recall', pct(m.macroRecall)],
            ['Macro F1', pct(m.macroF1)],
            ['False-positive rate', pct(m.falsePositiveRate)],
          ].map(([name, v]) => (
            <div key={name}>
              <small>{name}</small>
              <strong>{v}</strong>
            </div>
          ))}
        </div>
        <h3>Confusion matrix</h3>
        <p>
          Rows are actual labels; columns are model predictions. A diagonal cell is a correct
          prediction. Hover or focus a cell for its full label.
        </p>
        <div className="table-scroll">
          <table className="matrix">
            <caption className="sr-only">{run.name} test confusion matrix</caption>
            <thead>
              <tr>
                <th>Actual ↓ / predicted →</th>
                {m.labelOrder.map((label, i) => (
                  <th key={label} title={label}>
                    {i}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {m.confusionMatrix.map((row, i) => (
                <tr key={i}>
                  <th>
                    {i} · {m.labelOrder[i].replaceAll('_', ' ')}
                  </th>
                  {row.map((n, j) => (
                    <td
                      key={j}
                      tabIndex={0}
                      title={`${m.labelOrder[i]} → ${m.labelOrder[j]}: ${n}`}
                      style={{ background: n ? (i === j ? '#e7f4ee' : '#fff0e5') : undefined }}
                    >
                      {n}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details className="method-details">
          <summary>Per-class precision, recall and F1</summary>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Class</th>
                  <th>Precision</th>
                  <th>Recall</th>
                  <th>F1</th>
                  <th>Support</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(m.perClass).map(([label, v]) => (
                  <tr key={label}>
                    <td>{label}</td>
                    <td>{pct(v.precision)}</td>
                    <td>{pct(v.recall)}</td>
                    <td>{pct(v.f1)}</td>
                    <td>{v.support}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
        {run.trainingHistory.length > 0 && (
          <>
            <h3>Transformer learning history</h3>
            <p>
              The checkpoint is selected by validation macro F1. Test metrics do not select the
              checkpoint.
            </p>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Epoch</th>
                    <th>Validation loss</th>
                    <th>Validation macro F1</th>
                  </tr>
                </thead>
                <tbody>
                  {run.trainingHistory.map((h) => (
                    <tr key={h.epoch}>
                      <td>{h.epoch}</td>
                      <td>{h.validationLoss.toFixed(4)}</td>
                      <td>{pct(h.validationMacroF1)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
        <h3>Error analysis ({run.errors.length} shown)</h3>
        <p>
          Inspect mistakes to understand limitations. Use validation errors to improve models;
          reserve test errors for the final analysis.
        </p>
        {run.errors.length ? (
          run.errors.map((e) => (
            <details className="method-details" key={e.sampleId}>
              <summary>
                {e.actual} → {e.predicted} <small>· {e.language}</small>
              </summary>
              <pre className="safe-code">{e.code}</pre>
            </details>
          ))
        ) : (
          <p>No errors in this test split. A small clean test is not proof of generalization.</p>
        )}
        {run.featureAssociations.length > 0 && (
          <details className="method-details">
            <summary>Learned character-pattern associations</summary>
            <p>
              Highest positive linear coefficients by class. These are global correlations, not
              causal explanations or proof of vulnerability.
            </p>
            {run.featureAssociations.map((f) => (
              <p key={f.label}>
                <b>{f.label}</b>
                <br />
                {f.terms.map((term, i) => (
                  <code className="feature-term" key={i}>
                    {JSON.stringify(term)}
                  </code>
                ))}
              </p>
            ))}
          </details>
        )}
        <details className="method-details">
          <summary>Reproducibility and selected settings</summary>
          <p>
            Data fingerprint: <code className="break-word">{run.dataset.fingerprint}</code>
          </p>
          <p>
            Report created {run.createdAt.toLocaleString()} · training{' '}
            {run.trainingSeconds.toFixed(2)} seconds
          </p>
          <pre>{JSON.stringify(run.selectedParameters, null, 2)}</pre>
        </details>
      </div>
    </>
  );
}
export default function Research() {
  const q = useExperiments(),
    [selected, setSelected] = useState('');
  if (q.isPending) return <Loading />;
  if (q.error)
    return (
      <main className="wrap page">
        <ErrorBox error={q.error} retry={() => void q.refetch()} />
      </main>
    );
  const runs = q.data!.experiments,
    run =
      runs.find((r) => r.id === selected) ??
      runs.find((r) => r.id === 'crossvul-logistic') ??
      runs[0];
  const fingerprints = new Set(runs.map((r) => r.dataset.fingerprint));
  const comparable = run
    ? runs.filter((r) => r.dataset.fingerprint === run.dataset.fingerprint)
    : [];
  return (
    <main className="wrap page">
      <PageTitle
        eyebrow="DATA SCIENCE WORKSPACE"
        title="ML Lab"
        description="Compare models, inspect the data, and understand the mistakes."
        action={
          <button onClick={() => void q.refetch()} disabled={q.isFetching}>
            <RefreshCw size={16} />
            Refresh reports
          </button>
        }
      />
      <div className="workspace-banner">
        <FlaskConical />
        <div>
          <b>Experiments are separate from the scanner.</b>
          <p>
            Reports show measured training runs. A model listed here is not automatically deployed
            for scanning.
          </p>
        </div>
        <Link className="text-link" to="/model">
          Model & methodology →
        </Link>
      </div>
      {q.data!.warnings.map((w, i) => (
        <div className="notice" key={i}>
          {w}
        </div>
      ))}
      {!run ? (
        <>
          <Empty text="No experiments published yet" />
          <pre className="safe-code">
            python ml/scripts/prepare_dataset.py{'\n'}python ml/scripts/experiments.py
          </pre>
        </>
      ) : (
        <>
          {run.dataset.fixtureOnly && (
            <div className="notice">
              Demonstration dataset: small, hand-authored paired examples. Metrics are measured, but
              they do not establish real-world accuracy. One error can substantially change
              per-class scores.
            </div>
          )}
          {fingerprints.size > 1 && (
            <div className="notice">
              Choose a report to switch datasets. The comparison table shows only models trained and
              tested on that report’s dataset.
            </div>
          )}
          {run.id.startsWith('crossvul-') && (
            <div className="notice">
              CrossVul experiment: these SAFE/VULNERABLE labels come from short changed windows in
              published patch pairs. Patch context is an imperfect proxy for whether a line is
              exploitable. Repositories were kept in separate splits and duplicates were removed.
              The selected logistic model is active only as an experimental second opinion in Hybrid
              scans; it does not change rule scores.
            </div>
          )}
          <div className="two-cols detail-section">
            <section className="card">
              <h2>Dataset overview</h2>
              <p>
                {run.dataset.totalRecords} records · {run.dataset.groupCount} independent split
                groups
              </p>
              <Distribution values={run.dataset.splits} />
              <h3>Languages</h3>
              <Distribution values={run.dataset.languages} />
              <p className="help">
                Vulnerable and corrected pairs stay together. Vocabulary is fitted on train only;
                validation chooses settings; test measures the selected model.
              </p>
            </section>
            <section className="card">
              <h2>Class balance</h2>
              <Distribution values={run.dataset.labels} />
            </section>
          </div>
          <section className="panel detail-section">
            <div className="panel-heading">
              <h2>Model comparison</h2>
              <small>Selection uses validation, not test scores</small>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Model</th>
                    <th>Validation F1</th>
                    <th>Test F1</th>
                    <th>Accuracy</th>
                    <th>FPR</th>
                    <th>CPU mean / p95</th>
                    <th>Artifact</th>
                  </tr>
                </thead>
                <tbody>
                  {comparable.map((r) => (
                    <tr key={r.id}>
                      <td>
                        <button
                          className="model-pick"
                          onClick={() => setSelected(r.id)}
                          aria-pressed={r.id === run.id}
                        >
                          {r.name}
                        </button>
                        <small>{r.family}</small>
                      </td>
                      <td>{pct(r.validationMacroF1)}</td>
                      <td>{pct(r.testMetrics.macroF1)}</td>
                      <td>{pct(r.testMetrics.accuracy)}</td>
                      <td>{pct(r.testMetrics.falsePositiveRate)}</td>
                      <td>
                        {r.meanLatencyMs.toFixed(2)} / {r.p95LatencyMs.toFixed(2)} ms
                      </td>
                      <td>{(r.modelSizeBytes / 1024 / 1024).toFixed(2)} MB</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <label className="experiment-select">
            Inspect experiment
            <select value={run.id} onChange={(e) => setSelected(e.target.value)}>
              {runs.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
          <section className="panel">
            <ExperimentDetail run={run} />
          </section>
        </>
      )}
    </main>
  );
}
