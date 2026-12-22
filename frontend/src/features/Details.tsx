// React escapes code and note strings automatically; never render them with innerHTML.
import { useState } from 'react';
import { Methodology } from './Methodology';
import { Link, useParams } from 'react-router-dom';
import { ShieldCheck, Info } from 'lucide-react';
import { useFinding, useSetStatus, useNotes, useAddNote, useModel } from './hooks';
import { PageTitle, Loading, ErrorBox, Badge, percent } from '../components/shared';
import type { FindingStatus } from '../models';
export function FindingDetail() {
  const { scanId = '', findingId = '' } = useParams(),
    q = useFinding(findingId),
    status = useSetStatus(findingId),
    notes = useNotes(findingId),
    add = useAddNote(findingId),
    [note, setNote] = useState(''),
    [saved, setSaved] = useState(false);
  if (q.isPending) return <Loading />;
  if (q.error) return <ErrorBox error={q.error} />;
  const f = q.data!;
  return (
    <main className="wrap page">
      <Link className="back" to={`/scans/${scanId}/results`}>
        ← All findings
      </Link>
      <PageTitle
        eyebrow={`${f.cweId} · ${f.filePath}:${f.startLine}`}
        title={f.title}
        description={f.description}
        action={<Badge value={f.severity} />}
      />
      <div className="detail-grid">
        <div>
          <section className="panel">
            <div className="panel-heading">
              <h2>Source evidence</h2>
              <code>{f.filePath}</code>
            </div>
            <pre className="evidence">
              {f.codeSnippet.split('\n').map((line, i) => (
                <div key={i} className={i + f.snippetStartLine === f.startLine ? 'highlight' : ''}>
                  <span>{i + f.snippetStartLine}</span>
                  {line || ' '}
                </div>
              ))}
            </pre>
          </section>
          <section className="card detail-section">
            <h2>Why it matters</h2>
            <p>{f.impact}</p>
            <h3>Observed data flow</h3>
            {f.dataFlow.length ? (
              <ol>
                {f.dataFlow.map((s, i) => (
                  <li key={i}>
                    <code>{s}</code>
                  </li>
                ))}
              </ol>
            ) : (
              <p>This is a pattern-based finding. No input-to-sink flow was established.</p>
            )}
            <h3>How to improve it</h3>
            <p>{f.recommendation}</p>
            <pre className="safe-code">{f.secureExample}</pre>
            <small>Illustrative safer pattern; adapt it to your application.</small>
          </section>
          <section className="card detail-section">
            <h2>Review notes</h2>
            <ErrorBox error={notes.error} />
            {notes.data?.map((n) => (
              <div className="note" key={n.id}>
                <p>{n.content}</p>
                <small>{n.createdAt.toLocaleString()}</small>
              </div>
            ))}
            <form
              className="form"
              onSubmit={async (e) => {
                e.preventDefault();
                if (!note.trim()) return;
                try {
                  await add.mutateAsync(note);
                  setNote('');
                } catch {
                  /* Shown below. */
                }
              }}
            >
              <label>
                Add a note
                <textarea
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  maxLength={4000}
                  rows={3}
                />
              </label>
              <ErrorBox error={add.error} />
              <button disabled={add.isPending || !note.trim()}>Save note</button>
            </form>
          </section>
        </div>
        <aside>
          <section className="card detail-section">
            <h3>Review status</h3>
            <label>
              <span className="sr-only">Status</span>
              <select
                value={f.status}
                disabled={status.isPending}
                onChange={(e) => {
                  setSaved(false);
                  status.mutate(e.target.value as FindingStatus, {
                    onSuccess: () => setSaved(true),
                  });
                }}
              >
                {['open', 'fixed', 'false_positive', 'accepted_risk'].map((s) => (
                  <option key={s} value={s}>
                    {s.replaceAll('_', ' ')}
                  </option>
                ))}
              </select>
            </label>
            {saved && (
              <p role="status" className="success-text">
                Status saved.
              </p>
            )}
            <ErrorBox error={status.error} />
          </section>
          <section className="card detail-section">
            <h3>Confidence breakdown</h3>
            <dl>
              <dt>Rule confidence</dt>
              <dd>{percent(f.ruleConfidence)}</dd>
              <dt>ML confidence</dt>
              <dd>{percent(f.mlConfidence)}</dd>
              <dt>Final confidence</dt>
              <dd>{percent(f.finalConfidence)}</dd>
            </dl>
            <p className="help">
              <Info size={15} /> Rule confidence is a heuristic. ML confidence is a model score, not
              a guaranteed probability. Final confidence combines the signals.
            </p>
            <p>
              Model label: <b>{f.mlLabel ?? 'Not used'}</b>
            </p>
            <small>Version: {f.mlModelVersion ?? 'No model'}</small>
            {f.modelDisagreement && (
              <div className="notice">
                The model disagrees with the static rule. Review the evidence carefully.
              </div>
            )}
          </section>
        </aside>
      </div>
    </main>
  );
}
export function ModelPage() {
  const q = useModel();
  return (
    <main className="wrap page">
      <PageTitle
        eyebrow="MODEL TRANSPARENCY"
        title="Models & methodology"
        description="Understand each algorithm, its role, and how we evaluate it."
      />
      <ErrorBox error={q.error} retry={() => void q.refetch()} />
      {q.isPending ? (
        <Loading />
      ) : (
        <section className="card detail-section">
          <ShieldCheck size={32} />
          <h2>
            {q.data?.available ? 'Local classifier available' : 'Rules-only scanning is ready'}
          </h2>
          <p>
            {q.data?.message ?? `Model ${q.data?.modelVersion} is running with ${q.data?.runtime}.`}
          </p>
          <Badge
            value={q.data?.available ? 'Available for scanning' : 'Scanner model not installed'}
          />
        </section>
      )}
      <Methodology activeVersion={q.data?.available ? q.data.modelVersion : null} />
      <div className="two-cols detail-section">
        <article className="card">
          <h3>What the model does</h3>
          <p>
            {q.data?.modelVersion?.startsWith('crossvul-logistic')
              ? 'The active binary classifier labels each existing rule finding SAFE or VULNERABLE and highlights disagreement. Its weak held-out result means it does not change the rule score.'
              : 'An installed classifier can classify a short code window and adjust a rule finding’s confidence. Measured research runs and limitations are in the ML Lab.'}
          </p>
          <p>It never creates findings, locations, explanations, or fixes.</p>
        </article>
        <article className="card">
          <h3>Designed to fail safely</h3>
          <p>
            Missing, corrupt, or timed-out models leave the static results intact. No hosted
            inference, generative AI, or runtime downloads are used.
          </p>
          <p>CodeBERT is optional and requires more memory than rules-only scanning.</p>
        </article>
      </div>
      <section className="card">
        <h2>Evaluation metrics</h2>
        {q.data?.metrics ? (
          <pre>{JSON.stringify(q.data.metrics, null, 2)}</pre>
        ) : (
          <p>
            No trained model metrics are installed. The repository includes a measured fixture
            baseline and commands for independent CodeBERT training and evaluation. Small fixture
            results do not establish real-world accuracy.
          </p>
        )}
        <h3>Confidence policy</h3>
        <p>
          For matching model confidence ≥ 80%, final = rule + 0.1 × model × (1 − rule). For SAFE
          confidence ≥ 80%, final = rule × (1 − 0.35 × model). Other predictions keep the rule
          confidence. Findings are always retained.
        </p>
      </section>
    </main>
  );
}
export function SampleReport() {
  return (
    <main className="wrap page narrow-wide">
      <PageTitle
        eyebrow="ILLUSTRATIVE REPORT"
        title="Evidence you can act on."
        description="This example demonstrates the report layout. It is not a measured scan."
      />
      <section className="card detail-section">
        <Badge value="High" />
        <h2>Dynamic SQL query</h2>
        <p>
          <code>app.py:7</code> · CWE-89 · Rule confidence: 85% · ML: not used
        </p>
        <pre className="evidence">
          {
            'user_id = request.args.get("id")\nquery = f"SELECT * FROM users WHERE id = {user_id}"\ncursor.execute(query)'
          }
        </pre>
        <h3>Why it matters</h3>
        <p>
          User input changes the SQL statement itself. An attacker may read or change data beyond
          the intended query.
        </p>
        <h3>Safer pattern</h3>
        <pre className="safe-code">
          {'cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))'}
        </pre>
        <p>
          Real scan reports include evidence, confidence, review status and model availability.
          Export them as JSON, HTML or PDF from your results.
        </p>
        <Link className="button primary" to="/dashboard">
          Scan your own code →
        </Link>
      </section>
    </main>
  );
}
