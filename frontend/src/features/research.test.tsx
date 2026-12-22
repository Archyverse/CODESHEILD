import React from 'react';
import { it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { Methodology } from './Methodology';
import Research from './Research';
import { researchMapper } from '../mappers/researchMapper';
import type { ExperimentDto } from '../api/dto/researchDto';

const state = vi.hoisted(() => ({ data: undefined as unknown }));
vi.mock('./researchHooks', () => ({
  useExperiments: () => ({
    data: state.data,
    isPending: false,
    error: null,
    refetch: vi.fn(),
    isFetching: false,
  }),
}));
const report: ExperimentDto = {
  id: 'logistic',
  name: 'Logistic regression',
  family: 'Classical ML',
  created_at: '2026-01-01T00:00:00Z',
  dataset: {
    fingerprint: 'abc',
    total_records: 6,
    group_count: 3,
    splits: { train: 2, validation: 2, test: 2 },
    labels: { SAFE: 3, XSS: 3 },
    languages: { python: 6 },
    fixture_only: true,
    sources: ['curated_pair'],
  },
  validation_macro_f1: 0.5,
  test_metrics: {
    accuracy: 0.5,
    macro_precision: 0.5,
    macro_recall: 0.5,
    macro_f1: 0.5,
    false_positive_rate: 1,
    confusion_matrix: [
      [0, 1],
      [0, 1],
    ],
    label_order: ['SAFE', 'XSS'],
    per_class: {
      SAFE: { precision: 0, recall: 0, 'f1-score': 0, support: 1 },
      XSS: { precision: 0.5, recall: 1, 'f1-score': 0.666, support: 1 },
    },
    sample_count: 2,
  },
  training_seconds: 1,
  model_size_bytes: 1000,
  mean_latency_ms: 0.5,
  p95_latency_ms: 1,
  errors: [
    {
      sample_id: 's',
      language: 'python',
      actual: 'SAFE',
      predicted: 'XSS',
      code: '<script>alert(1)</script>',
    },
  ],
  feature_associations: [],
  training_history: [],
  selected_parameters: { C: 0.5 },
};
function setup() {
  state.data = researchMapper({ experiments: [report], warnings: [] });
}
it('maps research metrics and timestamps at the API boundary', () => {
  const d = researchMapper({ experiments: [report], warnings: [] });
  expect(d.experiments[0].createdAt).toBeInstanceOf(Date);
  expect(d.experiments[0].testMetrics.perClass.XSS.f1).toBe(0.666);
});
it('explains all algorithms and distinguishes measured models from presets', () => {
  setup();
  render(
    <MemoryRouter>
      <Methodology activeVersion={null} />
    </MemoryRouter>,
  );
  for (const name of [
    'Logistic regression',
    'Linear SVM',
    'Complement Naive Bayes',
    'Random forest',
    'BERT Tiny',
    'DistilBERT',
    'CodeBERT',
  ])
    expect(screen.getByRole('heading', { name })).toBeInTheDocument();
  expect(screen.getAllByText('Measured experiment')).toHaveLength(1);
  expect(screen.getAllByText('Training preset')).toHaveLength(6);
  expect(screen.getByText(/SVM margins as model confidence/)).toBeInTheDocument();
});
it('shows measured results, a confusion matrix, and escaped error examples', () => {
  setup();
  const { container } = render(
    <MemoryRouter>
      <Research />
    </MemoryRouter>,
  );
  expect(screen.getByRole('heading', { name: 'ML Lab' })).toBeInTheDocument();
  expect(
    screen.getByRole('table', { name: 'Logistic regression test confusion matrix' }),
  ).toBeInTheDocument();
  fireEvent.click(screen.getByText(/SAFE → XSS/));
  expect(container.querySelector('script')).toBeNull();
  expect(screen.getByText(/small, hand-authored paired examples/)).toBeInTheDocument();
});
