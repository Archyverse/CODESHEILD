import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter, Routes, Route, NavLink, Link, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ShieldCheck, ArrowUpRight } from 'lucide-react';
import Landing from './features/Landing';
import Research from './features/Research';
import { Dashboard, NewProject, ProjectPage } from './features/Projects';
import { NewScan, Progress, Results, Compare } from './features/Scans';
import { FindingDetail, ModelPage, SampleReport } from './features/Details';
import './styles.css';
const client = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 10000, refetchOnWindowFocus: false },
    mutations: { retry: 0 },
  },
});
function App() {
  const location = useLocation();
  React.useEffect(() => {
    window.scrollTo(0, 0);
  }, [location.pathname]);
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header>
        <nav className="wrap">
          <Link to="/" className="brand">
            <span>
              <ShieldCheck size={23} />
            </span>
            CodeShield<span className="brand-tag">LOCAL</span>
          </Link>
          <div className="nav-links">
            <NavLink to="/dashboard">Workspace</NavLink>
            <NavLink to="/model" end>
              Model & methodology
            </NavLink>
            <NavLink to="/model/lab">ML Lab</NavLink>
            <a href="/docs" target="_blank" rel="noreferrer" className="docs-link">
              API docs <ArrowUpRight size={14} />
            </a>
          </div>
          <Link className="button primary nav-cta" to="/projects/new">
            Start a scan <ArrowUpRight size={16} />
          </Link>
        </nav>
      </header>
      <div id="content">
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/projects/new" element={<NewProject />} />
          <Route path="/projects/:projectId" element={<ProjectPage />} />
          <Route path="/projects/:projectId/scan" element={<NewScan />} />
          <Route path="/scans/:scanId/progress" element={<Progress />} />
          <Route path="/scans/:scanId/results" element={<Results />} />
          <Route path="/scans/:scanId/findings/:findingId" element={<FindingDetail />} />
          <Route path="/scans/:scanId/compare/:otherScanId" element={<Compare />} />
          <Route path="/model" element={<ModelPage />} />
          <Route path="/model/lab" element={<Research />} />
          <Route path="/sample-report" element={<SampleReport />} />
          <Route
            path="*"
            element={
              <main className="wrap page">
                <h1>We couldn’t find that page.</h1>
                <Link className="button primary" to="/dashboard">
                  Back to workspace
                </Link>
              </main>
            }
          />
        </Routes>
      </div>
      <footer className="wrap">
        <Link to="/" className="brand">
          <ShieldCheck size={20} />
          CodeShield
        </Link>
        <span>Understand. Review. Improve.</span>
        <small>Educational security analysis · Built to run locally</small>
      </footer>
    </>
  );
}
ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
