import React from 'react';
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ErrorBox, Loading, FindingTable, percent } from './shared';
import { projectMapper } from '../mappers/projectMapper';
import { findingMapper } from '../mappers/findingMapper';
import { modelMapper } from '../mappers/modelMapper';
import { validateUpload } from '../features/Scans';
import { http, ApiError } from '../api/httpClient';

describe('mapper boundaries', () => {
  it('converts backend timestamps into dates', () => {
    expect(
      projectMapper({ id: '1', name: 'a', description: '', created_at: '2026-01-01T00:00:00Z' })
        .createdAt,
    ).toBeInstanceOf(Date);
  });
  it('preserves null confidence and disagreement', () => {
    const d = findingMapper({
      id: 'f',
      scan_id: 's',
      title: 'Eval',
      description: 'desc',
      severity: 'Critical',
      cwe_id: 'CWE-95',
      file_path: 'a.py',
      start_line: 4,
      snippet_start_line: 2,
      code_snippet: 'eval(x)',
      impact: 'risk',
      recommendation: 'parse',
      secure_example: 'json.loads(x)',
      rule_confidence: 0.9,
      ml_label: null,
      ml_confidence: null,
      ml_model_version: null,
      final_confidence: 0.9,
      model_disagreement: false,
      status: 'open',
      data_flow: [],
    });
    expect(d.mlConfidence).toBeNull();
    expect(d.startLine).toBe(4);
    expect(d.ruleConfidence).toBe(0.9);
  });
  it('maps unavailable model status', () => {
    expect(
      modelMapper({
        available: false,
        model_version: null,
        runtime: 'onnx',
        message: 'No model',
        metrics: null,
      }).modelVersion,
    ).toBeNull();
  });
});
describe('feedback and upload boundaries', () => {
  it('shows loading state', () => {
    render(<Loading />);
    expect(screen.getByRole('status')).toBeInTheDocument();
  });
  it('provides retry', () => {
    const retry = vi.fn();
    render(<ErrorBox error={new Error('Server failed')} retry={retry} />);
    fireEvent.click(screen.getByText('Try again'));
    expect(retry).toHaveBeenCalledOnce();
  });
  it('has an empty state', () => {
    render(
      <MemoryRouter>
        <FindingTable findings={[]} />
      </MemoryRouter>,
    );
    expect(screen.getByText('No findings match this view')).toBeInTheDocument();
  });
  it('rejects unsupported and empty uploads', () => {
    expect(validateUpload([])).not.toBeNull();
    expect(validateUpload([new File(['x'], 'a.exe')])).not.toBeNull();
    expect(validateUpload([new File(['print(1)'], 'a.py')])).toBeNull();
  });
  it('does not represent absent ML as zero confidence', () => {
    expect(percent(null)).toBe('Not used');
    expect(percent(0.9)).toBe('90%');
  });
  it('maps structured API errors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        json: async () => ({
          error: { message: 'Upload too big', code: 'UPLOAD_LIMIT', request_id: 'r' },
        }),
      }),
    );
    await expect(http('/projects')).rejects.toBeInstanceOf(ApiError);
    vi.unstubAllGlobals();
  });
});
