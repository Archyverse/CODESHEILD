import { Link, useNavigate, useParams } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { FolderGit2, Plus, ArrowUpRight, Trash2 } from 'lucide-react';
import { useProjects, useProject, useScans, useCreateProject, useDeleteProject } from './hooks';
import { PageTitle, Loading, ErrorBox, Empty, Badge } from '../components/shared';
const schema = z.object({
  name: z.string().trim().min(1, 'Give your project a name').max(120),
  description: z.string().max(2000),
});
export function Dashboard() {
  const q = useProjects();
  return (
    <main className="wrap page">
      <PageTitle
        eyebrow="YOUR WORKSPACE"
        title="Projects"
        description="A little visibility goes a long way. Start with your code."
        action={
          <Link className="button primary" to="/projects/new">
            <Plus size={18} /> New project
          </Link>
        }
      />
      <div className="workspace-banner">
        <FolderGit2 />
        <div>
          <b>Code security, close to home.</b>
          <p>Create a project to keep your scans, review decisions, and progress together.</p>
        </div>
        <Badge value="Local workspace" />
      </div>
      <ErrorBox error={q.error} retry={() => void q.refetch()} />
      {q.isPending ? (
        <Loading />
      ) : !q.data?.length ? (
        <Empty text="Your workspace is ready for its first project" />
      ) : (
        <div className="project-grid">
          {q.data.map((p) => (
            <Link className="card project-card" key={p.id} to={`/projects/${p.id}`}>
              <div>
                <FolderGit2 />
                <ArrowUpRight size={18} />
              </div>
              <h3>{p.name}</h3>
              <p>{p.description || 'No description yet'}</p>
              <small>Created {p.createdAt.toLocaleDateString()}</small>
            </Link>
          ))}
        </div>
      )}
    </main>
  );
}
export function NewProject() {
  const nav = useNavigate(),
    mutation = useCreateProject();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', description: '' },
  });
  return (
    <main className="wrap page narrow">
      <PageTitle
        eyebrow="NEW PROJECT"
        title="Give your code a home."
        description="Keep related scans and findings in one place."
      />
      <form
        className="card form"
        onSubmit={handleSubmit(async (v) => {
          try {
            const p = await mutation.mutateAsync(v);
            nav(`/projects/${p.id}/scan`);
          } catch {
            /* Error is displayed below. */
          }
        })}
      >
        <label>
          Project name
          <input {...register('name')} placeholder="e.g. campus-portal" autoFocus maxLength={120} />
        </label>
        {errors.name && (
          <p role="alert" className="field-error">
            {errors.name.message}
          </p>
        )}
        <label>
          Description <span className="muted">(optional)</span>
          <textarea {...register('description')} placeholder="What are you building?" rows={4} />
        </label>
        <ErrorBox error={mutation.error} />
        <div className="actions">
          <button className="primary" disabled={mutation.isPending}>
            {mutation.isPending ? 'Creating…' : 'Create project'}
          </button>
          <Link to="/dashboard" className="button">
            Cancel
          </Link>
        </div>
      </form>
    </main>
  );
}
export function ProjectPage() {
  const { projectId = '' } = useParams(),
    p = useProject(projectId),
    q = useScans(projectId),
    del = useDeleteProject(),
    nav = useNavigate();
  if (p.isPending) return <Loading />;
  if (p.error) return <ErrorBox error={p.error} />;
  return (
    <main className="wrap page">
      <PageTitle
        eyebrow="PROJECT"
        title={p.data?.name ?? 'Project'}
        description={p.data?.description || 'Your scan history and security reviews.'}
        action={
          <Link className="button primary" to={`/projects/${projectId}/scan`}>
            <Plus size={17} /> New scan
          </Link>
        }
      />
      <ErrorBox error={q.error} />
      <div className="panel">
        <div className="panel-heading">
          <h2>Scan history</h2>
          <span className="muted">{q.data?.length ?? 0} scans</span>
        </div>
        {q.isPending ? (
          <Loading />
        ) : !q.data?.length ? (
          <Empty text="No scans yet" />
        ) : (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Scan</th>
                  <th>Mode</th>
                  <th>Status</th>
                  <th>Score</th>
                  <th>Compare</th>
                </tr>
              </thead>
              <tbody>
                {q.data.map((s, i) => (
                  <tr key={s.id}>
                    <td>
                      <Link
                        className="table-link"
                        to={`/scans/${s.id}/${s.status === 'completed' ? 'results' : 'progress'}`}
                      >
                        {s.createdAt.toLocaleString()}
                      </Link>
                      <small>
                        {s.totalFiles} files · {s.detectedLanguages.join(', ')}
                      </small>
                    </td>
                    <td>{s.scanMode}</td>
                    <td>
                      <Badge value={s.status} />
                    </td>
                    <td>{s.securityScore ?? '—'}</td>
                    <td>
                      {s.status === 'completed' && q.data[i + 1]?.status === 'completed' && (
                        <Link to={`/scans/${q.data[i + 1].id}/compare/${s.id}`}>
                          Compare to previous
                        </Link>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      <div className="danger-zone">
        <button
          onClick={() => {
            if (
              window.confirm(
                'Delete this project and all scans, findings and notes? This cannot be undone.',
              )
            )
              del.mutate(projectId, { onSuccess: () => nav('/dashboard') });
          }}
          disabled={del.isPending}
        >
          <Trash2 size={16} /> Delete project
        </button>
        <ErrorBox error={del.error} />
      </div>
    </main>
  );
}
