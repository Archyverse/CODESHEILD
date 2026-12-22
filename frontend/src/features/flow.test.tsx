import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { NewScan, Results, Progress } from './Scans';
import { FindingDetail, ModelPage } from './Details';
import type { Scan, Finding } from '../models';

const fixture = vi.hoisted(() => ({
  scan: undefined as unknown,
  finding: undefined as unknown,
  status: vi.fn(),
  modelAvailable: false,
}));
vi.mock('./researchHooks', () => ({
  useExperiments: () => ({
    data: { experiments: [], warnings: [] },
    isPending: false,
    error: null,
  }),
}));
vi.mock('./hooks', () => ({
  useScan: () => ({ data: fixture.scan, isPending: false, error: null }),
  useFindings: () => ({
    data: { items: [fixture.finding], total: 1, page: 1, pageSize: 50 },
    isPending: false,
    error: null,
  }),
  useFinding: () => ({ data: fixture.finding, isPending: false, error: null }),
  useSetStatus: () => ({ mutate: fixture.status, isPending: false, error: null }),
  useNotes: () => ({ data: [], error: null }),
  useAddNote: () => ({ mutateAsync: vi.fn(), error: null }),
  useModel: () => ({
    data: {
      available: fixture.modelAvailable,
      modelVersion: fixture.modelAvailable ? 'crossvul-logistic-v1' : null,
      message: fixture.modelAvailable ? 'Ready' : 'No local model',
      metrics: null,
    },
    isPending: false,
    error: null,
  }),
  useStartScan: () => ({ mutate: vi.fn(), isPending: false, error: null }),
  useSubmitScan: () => ({ mutateAsync: vi.fn(), isPending: false, error: null }),
}));
const scan: Scan = {
  id: 'scan',
  projectId: 'project',
  status: 'completed',
  scanMode: 'hybrid',
  detectedLanguages: ['python'],
  totalFiles: 1,
  totalLines: 4,
  progress: 100,
  currentStage: 'Complete',
  securityScore: 79,
  mlEnabled: false,
  mlStatus: 'rules_only_fallback',
  mlModelVersion: null,
  errorMessage: null,
  createdAt: new Date('2026-01-01'),
  startedAt: null,
  completedAt: null,
  files: [],
};
const finding: Finding = {
  id: 'finding',
  scanId: 'scan',
  title: 'Dynamic execution',
  description: 'Review input',
  severity: 'Critical',
  cweId: 'CWE-95',
  filePath: 'app.py',
  startLine: 2,
  snippetStartLine: 1,
  codeSnippet: '<script>alert(1)</script>\neval(x)',
  impact: 'Risk',
  recommendation: 'Parse data',
  secureExample: 'json.loads(x)',
  ruleConfidence: 0.85,
  finalConfidence: 0.85,
  mlLabel: null,
  mlConfidence: null,
  mlModelVersion: null,
  modelDisagreement: false,
  status: 'open',
  dataFlow: [],
};
fixture.scan = scan;
fixture.finding = finding;

function page(element: React.ReactNode, path: string, route: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path={route} element={element} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('review pages', () => {
  it('keeps hybrid unavailable until a scanner model is installed', () => {
    fixture.modelAvailable = false;
    page(<NewScan />, '/projects/project/new', '/projects/:projectId/new');
    expect(screen.getByRole('radio', { name: /Hybrid/ })).toBeDisabled();
    expect(screen.getByText(/ML Lab experiments are separate from scanning/)).toBeInTheDocument();
  });
  it('selects Hybrid by default when the installed model is available', () => {
    fixture.modelAvailable = true;
    page(<NewScan />, '/projects/project/new', '/projects/:projectId/new');
    expect(screen.getByRole('radio', { name: /Hybrid/ })).toBeChecked();
    fireEvent.click(screen.getByRole('radio', { name: /Rules only/ }));
    expect(screen.getByRole('radio', { name: /Rules only/ })).toBeChecked();
    fixture.modelAvailable = false;
  });
  it('displays actual rules fallback and URL filters', () => {
    page(<Results />, '/scans/scan/results?severity=High', '/scans/:scanId/results');
    expect(screen.getByText(/no model enrichment was used/)).toBeInTheDocument();
    expect(screen.getByRole('combobox', { name: 'Severity' })).toHaveValue('High');
    fireEvent.change(screen.getByRole('combobox', { name: 'Severity' }), {
      target: { value: 'Critical' },
    });
    expect(screen.getByRole('combobox', { name: 'Severity' })).toHaveValue('Critical');
  });
  it('escapes evidence and sends status updates', () => {
    const { container } = page(
      <FindingDetail />,
      '/scans/scan/findings/finding',
      '/scans/:scanId/findings/:findingId',
    );
    expect(container.querySelector('script')).toBeNull();
    expect(screen.getByText('ML confidence')).toBeInTheDocument();
    expect(screen.getAllByText('Not used').length).toBeGreaterThan(0);
    fireEvent.change(screen.getByRole('combobox', { name: /^Status$/ }), {
      target: { value: 'fixed' },
    });
    expect(fixture.status).toHaveBeenCalledWith('fixed', expect.any(Object));
  });
  it('shows model unavailability honestly', () => {
    page(<ModelPage />, '/model', '/model');
    expect(screen.getByText('Rules-only scanning is ready')).toBeInTheDocument();
    expect(screen.getByText(/No trained model metrics are installed/)).toBeInTheDocument();
  });
  it('offers recovery after a failed scan', () => {
    fixture.scan = {
      ...scan,
      status: 'failed',
      errorMessage: 'Upload valid Python',
      currentStage: 'Failed',
    };
    page(<Progress />, '/scans/scan/progress', '/scans/:scanId/progress');
    expect(screen.getByRole('link', { name: 'Upload again' })).toHaveAttribute(
      'href',
      '/projects/project/scan',
    );
    fixture.scan = scan;
  });
});
