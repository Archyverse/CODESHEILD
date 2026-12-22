export interface ExperimentDto {
  id: string;
  name: string;
  family: string;
  created_at: string;
  dataset: {
    fingerprint: string;
    total_records: number;
    group_count: number;
    splits: Record<string, number>;
    labels: Record<string, number>;
    languages: Record<string, number>;
    fixture_only: boolean;
    sources: string[];
  };
  validation_macro_f1: number;
  test_metrics: {
    accuracy: number;
    macro_precision: number;
    macro_recall: number;
    macro_f1: number;
    false_positive_rate: number | null;
    confusion_matrix: number[][];
    label_order: string[];
    per_class: Record<
      string,
      { precision: number; recall: number; 'f1-score': number; support: number }
    >;
    sample_count: number;
  };
  training_seconds: number;
  model_size_bytes: number;
  mean_latency_ms: number;
  p95_latency_ms: number;
  errors: {
    sample_id: string;
    language: string;
    actual: string;
    predicted: string;
    code: string;
  }[];
  feature_associations: { label: string; terms: string[] }[];
  training_history: { epoch: number; validation_loss: number; validation_macro_f1: number }[];
  selected_parameters: Record<string, unknown>;
}
export interface ExperimentsDto {
  experiments: ExperimentDto[];
  warnings: string[];
}
