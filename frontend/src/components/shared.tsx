import { Link } from 'react-router-dom';
import { AlertCircle, ArrowRight, ShieldCheck, FileCode2 } from 'lucide-react';
import type { Finding } from '../models';
export function ErrorBox({ error, retry }: { error: Error | null; retry?: () => void }) {
  return error ? (
    <div role="alert" className="notice error">
      <AlertCircle size={18} />
      <span>{error.message}</span>
      {retry && <button onClick={retry}>Try again</button>}
    </div>
  ) : null;
}
export function Loading() {
  return (
    <div role="status" className="loading">
      <div className="skeleton" />
      <div className="skeleton short" />
      Loading your workspace…
    </div>
  );
}
export function Empty({ text }: { text: string }) {
  return (
    <div className="empty">
      <FileCode2 size={32} />
      <h3>{text}</h3>
      <p>Your next code review starts here.</p>
    </div>
  );
}
export function Badge({ value }: { value: string }) {
  return <span className={`badge ${value.toLowerCase()}`}>{value.replaceAll('_', ' ')}</span>;
}
export function PageTitle({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow: string;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="page-title">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </div>
  );
}
export function FindingTable({ findings }: { findings: Finding[] }) {
  if (!findings.length) return <Empty text="No findings match this view" />;
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Severity</th>
            <th>Finding</th>
            <th>Location</th>
            <th>Final confidence</th>
            <th>Status</th>
            <th>
              <span className="sr-only">Open</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {findings.map((f) => (
            <tr key={f.id}>
              <td>
                <Badge value={f.severity} />
              </td>
              <td>
                <Link className="table-link" to={`/scans/${f.scanId}/findings/${f.id}`}>
                  {f.title}
                </Link>
                <small>
                  {f.cweId}
                  {f.modelDisagreement ? ' · Model disagrees' : ''}
                </small>
              </td>
              <td>
                <code>
                  {f.filePath}:{f.startLine}
                </code>
              </td>
              <td>
                {Math.round(f.finalConfidence * 100)}%
                <small>{f.mlLabel ? 'ML enriched' : 'Rules only'}</small>
              </td>
              <td>
                <Badge value={f.status} />
              </td>
              <td>
                <Link aria-label={`Inspect ${f.title}`} to={`/scans/${f.scanId}/findings/${f.id}`}>
                  <ArrowRight size={18} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Privacy() {
  return (
    <div className="privacy">
      <ShieldCheck size={17} /> Analyzed locally. Your code is never executed.
    </div>
  );
}
export const percent = (n: number | null) => (n === null ? 'Not used' : `${Math.round(n * 100)}%`);
