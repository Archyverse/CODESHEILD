// Upload, validation, start, and results are separate steps so users can inspect detected files.
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { UploadCloud, Code2, ArrowRight, ShieldCheck, Download, CheckCircle2 } from 'lucide-react';
import { useScan, useSubmitScan, useStartScan, useFindings, useModel, useCompare } from './hooks';
import { PageTitle, Loading, ErrorBox, Privacy, FindingTable, Badge } from '../components/shared';
import { reportsApi } from '../api/reportsApi';
import type { ScanMode } from '../models';
export const demoCode =
  'from flask import request\nimport sqlite3\n\ndef find_user():\n    user_id = request.args.get("id")\n    query = f"SELECT * FROM users WHERE id = {user_id}"\n    cursor.execute(query)\n';
export function validateUpload(files: File[]) {
  if (!files.length) return 'Select at least one file.';
  if (files.reduce((n, f) => n + f.size, 0) > 5 * 1024 * 1024)
    return 'Keep your upload under 5 MB.';
  if (files.some((f) => !/\.(zip|py|js|jsx|ts|tsx|html|sql|json)$/i.test(f.name)))
    return 'Use ZIP, Python, JavaScript, TypeScript, HTML, SQL or JSON files.';
  return null;
}
export function NewScan() {
  const { projectId = '' } = useParams(),
    nav = useNavigate(),
    submit = useSubmitScan(projectId),
    m = useModel();
  const [input, setInput] = useState<'paste' | 'upload'>('upload'),
    [code, setCode] = useState(''),
    [language, setLanguage] = useState('python'),
    [chosenMode, setChosenMode] = useState<ScanMode | null>(null),
    [files, setFiles] = useState<File[]>([]),
    [validation, setValidation] = useState<string | null>(null);
  // Use Hybrid by default when the installed model is ready; keep a manual choice.
  const mode: ScanMode = chosenMode ?? (m.data?.available ? 'hybrid' : 'rules');
  return (
    <main className="wrap page narrow-wide">
      <Link className="back" to={`/projects/${projectId}`}>
        ← Project
      </Link>
      <PageTitle
        eyebrow="NEW SCAN"
        title="Let’s take a closer look."
        description="Bring your source code. We’ll help you find what needs attention."
      />
      <form
        className="panel"
        onSubmit={async (e) => {
          e.preventDefault();
          const error =
            input === 'upload'
              ? validateUpload(files)
              : !code.trim()
                ? 'Paste some source code first.'
                : code.length > 512 * 1024
                  ? 'Code exceeds the 512 KB limit.'
                  : null;
          setValidation(error);
          if (error) return;
          try {
            const s = await submit.mutateAsync({ code, language, mode, files, input });
            nav(`/scans/${s.id}/progress`);
          } catch {
            /* Mutation error is rendered. */
          }
        }}
      >
        <div className="tabs">
          <button
            type="button"
            className={input === 'upload' ? 'active' : ''}
            onClick={() => setInput('upload')}
          >
            <UploadCloud size={17} /> Upload files
          </button>
          <button
            type="button"
            className={input === 'paste' ? 'active' : ''}
            onClick={() => setInput('paste')}
          >
            <Code2 size={17} /> Paste code
          </button>
        </div>
        <div className="form panel-content">
          {input === 'upload' ? (
            <label className="dropzone">
              <UploadCloud size={36} />
              <b>Choose a project ZIP or source files</b>
              <span>Up to 5 MB total · 200 source files · UTF-8 text</span>
              <input
                type="file"
                multiple
                accept=".zip,.py,.js,.jsx,.ts,.tsx,.html,.sql,.json"
                onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
              />
              {files.length > 0 && <span>{files.map((f) => f.name).join(', ')}</span>}
            </label>
          ) : (
            <>
              <div className="row">
                <label>
                  Language
                  <select value={language} onChange={(e) => setLanguage(e.target.value)}>
                    {['python', 'javascript', 'typescript', 'html', 'sql', 'json'].map((l) => (
                      <option key={l}>{l}</option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  onClick={() => {
                    setCode(demoCode);
                    setLanguage('python');
                  }}
                >
                  Try an example
                </button>
              </div>
              <label>
                Source code
                <textarea
                  className="code-input"
                  spellCheck={false}
                  rows={12}
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  placeholder="Paste source code here…"
                />
              </label>
            </>
          )}
          <fieldset>
            <legend>Analysis mode</legend>
            <div className="mode-grid">
              <label className={mode === 'rules' ? 'mode selected' : 'mode'}>
                <input
                  type="radio"
                  name="mode"
                  checked={mode === 'rules'}
                  onChange={() => setChosenMode('rules')}
                />
                <span>
                  <b>
                    Rules only <span className="badge">Lightweight</span>
                  </b>
                  <small>Static checks with clear evidence. No model required.</small>
                </span>
              </label>
              <label
                className={
                  mode === 'hybrid'
                    ? 'mode selected'
                    : m.data?.available
                      ? 'mode'
                      : 'mode unavailable'
                }
              >
                <input
                  type="radio"
                  name="mode"
                  checked={mode === 'hybrid'}
                  disabled={!m.data?.available}
                  onChange={() => setChosenMode('hybrid')}
                />
                <span>
                  <b>
                    Hybrid{' '}
                    <span className="badge">
                      {m.data?.available ? 'Rules + ML' : 'Unavailable'}
                    </span>
                  </b>
                  <small>
                    {m.data?.available
                      ? m.data.modelVersion?.startsWith('crossvul-logistic')
                        ? 'Experimental local model adds a SAFE/VULNERABLE second opinion. Rule scores stay unchanged.'
                        : 'Optional local classifier enriches finding confidence.'
                      : m.isPending
                        ? 'Checking for a local scanner model…'
                        : m.error
                          ? 'Could not check model availability. Use rules only.'
                          : 'No scanner model is installed. ML Lab experiments are separate from scanning.'}
                  </small>
                </span>
              </label>
            </div>
          </fieldset>
          <ErrorBox error={validation ? new Error(validation) : submit.error} />
          <div className="row">
            <Privacy />
            <button className="primary" disabled={submit.isPending}>
              {submit.isPending ? 'Validating…' : 'Validate source'} <ArrowRight size={17} />
            </button>
          </div>
        </div>
      </form>
    </main>
  );
}
export function Progress() {
  const { scanId = '' } = useParams(),
    q = useScan(scanId),
    start = useStartScan(),
    nav = useNavigate();
  useEffect(() => {
    if (q.data?.status === 'completed') nav(`/scans/${scanId}/results`, { replace: true });
  }, [q.data?.status, scanId, nav]);
  if (q.isPending) return <Loading />;
  if (q.error) return <ErrorBox error={q.error} />;
  const s = q.data!;
  return (
    <main className="wrap page narrow">
      <PageTitle
        eyebrow="SCAN WORKSPACE"
        title={
          s.status === 'uploaded'
            ? 'Source validated. Ready to scan.'
            : s.status === 'failed'
              ? 'This scan needs another try.'
              : 'Reviewing your code…'
        }
        description={`${s.totalFiles} files · ${s.totalLines} lines · ${s.detectedLanguages.join(', ')}`}
      />
      <div className="card form">
        <ShieldCheck size={36} />
        <h2>{s.currentStage}</h2>
        <progress value={s.progress} max={100} aria-label="Scan progress" />
        <p aria-live="polite">
          {s.progress}% · {s.scanMode} mode
        </p>
        {s.status === 'uploaded' && (
          <>
            <ul className="file-list">
              {s.files.map((f) => (
                <li key={f.relativePath}>
                  <code>{f.relativePath}</code>
                  <span>
                    {f.language} · {f.lineCount} lines
                  </span>
                </li>
              ))}
            </ul>
            <button
              className="primary"
              disabled={start.isPending}
              onClick={() => start.mutate(scanId)}
            >
              {start.isPending ? 'Starting…' : 'Start scan'}
              <ArrowRight size={16} />
            </button>
          </>
        )}
        <ErrorBox error={start.error} />
        {s.errorMessage && (
          <>
            <ErrorBox error={new Error(s.errorMessage)} />
            <Link className="button" to={`/projects/${s.projectId}/scan`}>
              Upload again
            </Link>
          </>
        )}
        <Privacy />
      </div>
    </main>
  );
}
export function Results() {
  const { scanId = '' } = useParams(),
    scan = useScan(scanId),
    [params, setParams] = useSearchParams(),
    findings = useFindings(scanId, params.toString()),
    all = useFindings(scanId, 'page_size=200');
  function filter(key: string, value: string) {
    const next = new URLSearchParams(params);
    value ? next.set(key, value) : next.delete(key);
    if (key !== 'page') next.delete('page');
    setParams(next);
  }
  if (scan.isPending) return <Loading />;
  if (scan.error) return <ErrorBox error={scan.error} />;
  const s = scan.data!;
  if (s.status !== 'completed')
    return (
      <main className="wrap page">
        <Link to={`/scans/${scanId}/progress`}>View scan progress →</Link>
      </main>
    );
  const risk =
    s.securityScore! >= 85
      ? 'Low'
      : s.securityScore! >= 60
        ? 'Moderate'
        : s.securityScore! >= 30
          ? 'High'
          : 'Critical';
  return (
    <main className="wrap page">
      <Link className="back" to={`/projects/${s.projectId}`}>
        ← Project history
      </Link>
      <PageTitle
        eyebrow="SCAN RESULTS"
        title="Your code, in focus."
        description={`${s.createdAt.toLocaleString()} · ${s.detectedLanguages.join(', ')}`}
        action={
          <div className="actions">
            {(['html', 'pdf', 'json'] as const).map((format) => (
              <a className="button" key={format} href={reportsApi.url(scanId, format)}>
                <Download size={15} />
                {format.toUpperCase()}
              </a>
            ))}
          </div>
        }
      />
      <div className="results-metrics">
        <div className="card score-card">
          <div className="score-number">
            {s.securityScore}
            <span>/100</span>
          </div>
          <div>
            <b>Estimated security score</b>
            <p>
              <Badge value={`${risk} risk`} />
            </p>
            <small>Heuristic estimate, not a guarantee</small>
          </div>
        </div>
        <div className="card metric">
          <span>FINDINGS</span>
          <strong>{all.data?.total ?? '—'}</strong>
          <small>Review in context</small>
        </div>
        <div className="card metric">
          <span>SOURCE REVIEWED</span>
          <strong>
            {s.totalFiles}
            <small> files</small>
          </strong>
          <small>
            {s.totalLines} lines ·{' '}
            {s.startedAt && s.completedAt
              ? ((+s.completedAt - +s.startedAt) / 1000).toFixed(1)
              : '—'}{' '}
            seconds
          </small>
        </div>
        <div className="card metric">
          <span>ANALYSIS MODE</span>
          <strong className="mode-name">{s.scanMode}</strong>
          <small>{s.mlModelVersion ?? 'Deterministic rules'}</small>
        </div>
      </div>
      {s.mlStatus === 'rules_only_fallback' && (
        <div className="notice">
          Hybrid was requested, but no model enrichment was used. These results are based on static
          rules.
        </div>
      )}
      {s.mlStatus === 'partial' && (
        <div className="notice">
          Model enrichment was available for only some findings. Each finding shows which signals
          were used.
        </div>
      )}
      <div className="severity-summary">
        {['Critical', 'High', 'Medium', 'Low'].map((v) => (
          <span key={v}>
            <Badge value={v} />
            <b>{all.data?.items.filter((f) => f.severity === v).length ?? 0}</b>
          </span>
        ))}
        {(all.data?.total ?? 0) > 200 && <small>Counts shown for first 200 findings</small>}
      </div>
      <div className="panel">
        <div className="panel-heading">
          <h2>Findings</h2>
          <Link className="text-link" to={`/projects/${s.projectId}/scan`}>
            Scan corrected code <ArrowRight size={16} />
          </Link>
        </div>
        <div className="filters">
          <label>
            <span className="sr-only">Search findings</span>
            <input
              placeholder="Search findings or files…"
              value={params.get('search') ?? ''}
              onChange={(e) => filter('search', e.target.value)}
            />
          </label>
          <label>
            <span className="sr-only">Severity</span>
            <select
              value={params.get('severity') ?? ''}
              onChange={(e) => filter('severity', e.target.value)}
            >
              <option value="">All severities</option>
              {['Critical', 'High', 'Medium', 'Low'].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
          <label>
            <span className="sr-only">Finding status</span>
            <select
              value={params.get('status') ?? ''}
              onChange={(e) => filter('status', e.target.value)}
            >
              <option value="">All statuses</option>
              {['open', 'fixed', 'false_positive', 'accepted_risk'].map((v) => (
                <option key={v} value={v}>
                  {v.replaceAll('_', ' ')}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span className="sr-only">Sort findings</span>
            <select
              value={params.get('sort') ?? 'severity'}
              onChange={(e) => filter('sort', e.target.value)}
            >
              <option value="severity">By severity</option>
              <option value="confidence">By confidence</option>
              <option value="file">By file</option>
            </select>
          </label>
          <label className="checkbox">
            <input
              type="checkbox"
              checked={params.get('model_disagreement') === 'true'}
              onChange={(e) => filter('model_disagreement', e.target.checked ? 'true' : '')}
            />{' '}
            Model disagrees
          </label>
        </div>
        <ErrorBox error={findings.error} retry={() => void findings.refetch()} />
        {findings.isPending ? (
          <Loading />
        ) : (
          findings.data && (
            <>
              <FindingTable findings={findings.data.items} />
              <div className="pagination">
                <span>
                  {findings.data.total} findings · page {findings.data.page}
                </span>
                <button
                  disabled={findings.data.page === 1}
                  onClick={() => filter('page', String(findings.data!.page - 1))}
                >
                  Previous
                </button>
                <button
                  disabled={findings.data.page * findings.data.pageSize >= findings.data.total}
                  onClick={() => filter('page', String(findings.data!.page + 1))}
                >
                  Next
                </button>
              </div>
            </>
          )
        )}
      </div>
      <p className="disclaimer">
        Score starts at 100, deducting severity weights × final confidence, capped at 30 per rule.
        Marking a finding changes your review status, not the original scan score.
      </p>
    </main>
  );
}
export function Compare() {
  const { scanId = '', otherScanId = '' } = useParams(),
    q = useCompare(scanId, otherScanId);
  if (q.isPending) return <Loading />;
  if (q.error) return <ErrorBox error={q.error} />;
  const d = q.data!;
  return (
    <main className="wrap page">
      <PageTitle
        eyebrow="SCAN COMPARISON"
        title="See what changed."
        description={`Earlier: ${d.oldScan.createdAt.toLocaleString()} → Later: ${d.newScan.createdAt.toLocaleString()}`}
      />
      <div className="notice">
        <CheckCircle2 /> Score change: {d.scoreChange > 0 ? '+' : ''}
        {d.scoreChange} · Models: {d.oldScan.mlModelVersion ?? 'rules only'} →{' '}
        {d.newScan.mlModelVersion ?? 'rules only'}
      </div>
      {(['fixed', 'new', 'unchanged', 'reopened'] as const).map((k) => (
        <section className="panel comparison-section" key={k}>
          <div className="panel-heading">
            <h2>
              {k[0].toUpperCase() + k.slice(1)} ({d[k].length})
            </h2>
          </div>
          <FindingTable findings={d[k]} />
        </section>
      ))}
      <p className="disclaimer">
        “Fixed” means the fingerprint is absent in the later scan. It is not proof of a correct
        security fix.
      </p>
    </main>
  );
}
