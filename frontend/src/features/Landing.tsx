import { Link } from 'react-router-dom';
import {
  ArrowUpRight,
  ArrowRight,
  Code2,
  ShieldCheck,
  ScanLine,
  Workflow,
  LockKeyhole,
  Check,
  Terminal,
} from 'lucide-react';
export default function Landing() {
  return (
    <>
      <section className="hero wrap">
        <div className="hero-copy">
          <div className="pill">
            <span /> LOCAL-FIRST CODE SECURITY
          </div>
          <h1>
            Understand the risks.
            <br />
            <span>Build with confidence.</span>
          </h1>
          <p>
            A clearer view of your code’s security. Find common vulnerabilities, inspect the
            evidence, and learn how to fix them—all on your own machine.
          </p>
          <div className="actions">
            <Link className="button primary" to="/dashboard">
              Scan your code <ArrowRight size={18} />
            </Link>
            <Link className="button" to="/sample-report">
              View sample report <ArrowUpRight size={17} />
            </Link>
          </div>
          <div className="hero-note">
            <ShieldCheck size={16} /> No cloud uploads. No code execution. No account needed.
          </div>
          <div className="languages">
            <span>BUILT FOR</span>
            {['Python', 'JavaScript', 'TypeScript', 'HTML', 'SQL'].map((x) => (
              <b key={x}>{x}</b>
            ))}
          </div>
        </div>
        <div className="hero-preview">
          <div className="preview-top">
            <span>
              <ShieldCheck size={17} /> CodeShield
            </span>
            <span className="preview-label">ILLUSTRATIVE SCAN</span>
          </div>
          <div className="preview-body">
            <div className="preview-title">
              <div>
                <small>PROJECT OVERVIEW</small>
                <h3>my-web-app</h3>
              </div>
              <span className="badge completed">
                <Check size={12} /> Complete
              </span>
            </div>
            <div className="preview-metrics">
              <div className="score-ring">
                72<span>/ 100</span>
              </div>
              <div>
                <b>Some room to improve</b>
                <p>3 findings worth a closer look</p>
                <span className="badge medium">Moderate risk</span>
              </div>
            </div>
            <div className="code-preview">
              <div>
                <i />
                <i />
                <i />
                <span>app.py</span>
              </div>
              <pre>
                <span>12</span> user_id = request.args.get("id"){'\n'}
                <mark>
                  <span>13</span> query = f"SELECT * FROM users{'\n'}
                  <span> </span> WHERE id = {'{user_id}'}"
                </mark>
                {'\n'}
                <span>14</span> cursor.execute(query)
              </pre>
            </div>
            <div className="preview-finding">
              <span className="finding-dot" />
              <div>
                <b>Dynamic SQL query</b>
                <small>Use a parameterized query instead.</small>
              </div>
              <span className="badge high">High</span>
            </div>
            <div className="preview-bottom">
              <Workflow size={15} /> Static evidence + optional ML confidence <Check size={15} />
            </div>
          </div>
        </div>
      </section>
      <section className="feature-strip">
        <div className="wrap three-cols">
          <div>
            <LockKeyhole />
            <span>
              <b>Your code stays yours</b>
              <small>Local analysis. Private by design.</small>
            </span>
          </div>
          <div>
            <Code2 />
            <span>
              <b>Evidence, not guesswork</b>
              <small>File, line, and a clear explanation.</small>
            </span>
          </div>
          <div>
            <Terminal />
            <span>
              <b>Light on resources</b>
              <small>One server. No cloud infrastructure.</small>
            </span>
          </div>
        </div>
      </section>
      <section className="wrap section">
        <div className="section-heading">
          <div className="eyebrow">FROM CODE TO CLARITY</div>
          <h2>A security review you can follow.</h2>
          <p>Three simple steps. Actionable results.</p>
        </div>
        <div className="three-cols steps">
          {[
            [
              Code2,
              '01',
              'Bring your code',
              'Paste a snippet or upload files and ZIP projects. Choose the code you want to review.',
            ],
            [
              ScanLine,
              '02',
              'Run a local scan',
              'Readable static rules trace risky patterns. An optional local classifier adds a second signal.',
            ],
            [
              ShieldCheck,
              '03',
              'Review and improve',
              'Inspect each finding, follow safer examples, and compare your next scan.',
            ],
          ].map(([Icon, n, title, desc]) => {
            const I = Icon as typeof Code2;
            return (
              <article className="card" key={String(n)}>
                <div className="step-top">
                  <I />
                  <span>{String(n)}</span>
                </div>
                <h3>{String(title)}</h3>
                <p>{String(desc)}</p>
              </article>
            );
          })}
        </div>
      </section>
      <section className="wrap split-section">
        <div>
          <div className="eyebrow">TWO SIGNALS. ONE CLEAR REVIEW.</div>
          <h2>
            Rules find the evidence.
            <br />
            ML adds perspective.
          </h2>
          <p>
            Deterministic checks own the location, explanation, and fix. The optional CodeBERT
            classifier adjusts confidence without inventing findings.
          </p>
          <Link className="text-link" to="/model">
            See model transparency <ArrowRight size={16} />
          </Link>
        </div>
        <div className="category-grid">
          {[
            'SQL injection',
            'Command injection',
            'Cross-site scripting',
            'Path traversal',
            'Hard-coded secrets',
            'Unsafe deserialization',
            'Weak cryptography',
            'Insecure configuration',
          ].map((x) => (
            <div key={x}>
              <Check size={16} />
              {x}
            </div>
          ))}
        </div>
      </section>
      <section className="wrap local-banner">
        <LockKeyhole size={32} />
        <div>
          <h2>Small setup. Full ownership.</h2>
          <p>
            Rules-only scanning runs without a model or internet connection. Source uploads are
            deleted after scanning; only review evidence is kept.
          </p>
        </div>
        <Link className="button primary" to="/projects/new">
          Create your first project <ArrowRight size={17} />
        </Link>
      </section>
      <div className="wrap disclaimer">
        CodeShield is an educational static-analysis tool. A clean scan does not guarantee secure
        code. Review findings in context and use additional security testing.
      </div>
    </>
  );
}
