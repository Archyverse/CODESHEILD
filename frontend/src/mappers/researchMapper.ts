import type { ExperimentsDto } from '../api/dto/researchDto';
import type { Experiments } from '../models/research';
export const researchMapper = (d: ExperimentsDto): Experiments => ({
  warnings: d.warnings,
  experiments: d.experiments.map((r) => ({
    id: r.id,
    name: r.name,
    family: r.family,
    createdAt: new Date(r.created_at),
    dataset: {
      fingerprint: r.dataset.fingerprint,
      totalRecords: r.dataset.total_records,
      groupCount: r.dataset.group_count,
      splits: r.dataset.splits,
      labels: r.dataset.labels,
      languages: r.dataset.languages,
      fixtureOnly: r.dataset.fixture_only,
      sources: r.dataset.sources,
    },
    validationMacroF1: r.validation_macro_f1,
    testMetrics: {
      accuracy: r.test_metrics.accuracy,
      macroPrecision: r.test_metrics.macro_precision,
      macroRecall: r.test_metrics.macro_recall,
      macroF1: r.test_metrics.macro_f1,
      falsePositiveRate: r.test_metrics.false_positive_rate,
      confusionMatrix: r.test_metrics.confusion_matrix,
      labelOrder: r.test_metrics.label_order,
      perClass: Object.fromEntries(
        Object.entries(r.test_metrics.per_class).map(([label, v]) => [
          label,
          { precision: v.precision, recall: v.recall, f1: v['f1-score'], support: v.support },
        ]),
      ),
      sampleCount: r.test_metrics.sample_count,
    },
    trainingSeconds: r.training_seconds,
    modelSizeBytes: r.model_size_bytes,
    meanLatencyMs: r.mean_latency_ms,
    p95LatencyMs: r.p95_latency_ms,
    errors: r.errors.map((e) => ({
      sampleId: e.sample_id,
      language: e.language,
      actual: e.actual,
      predicted: e.predicted,
      code: e.code,
    })),
    featureAssociations: r.feature_associations,
    trainingHistory: r.training_history.map((h) => ({
      epoch: h.epoch,
      validationLoss: h.validation_loss,
      validationMacroF1: h.validation_macro_f1,
    })),
    selectedParameters: r.selected_parameters,
  })),
});
