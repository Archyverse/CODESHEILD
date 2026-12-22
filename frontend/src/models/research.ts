export interface ResearchMetrics {
  accuracy: number;
  macroPrecision: number;
  macroRecall: number;
  macroF1: number;
  falsePositiveRate: number | null;
  confusionMatrix: number[][];
  labelOrder: string[];
  perClass: Record<string, { precision: number; recall: number; f1: number; support: number }>;
  sampleCount: number;
}
export interface Experiment {
  id: string;
  name: string;
  family: string;
  createdAt: Date;
  dataset: {
    fingerprint: string;
    totalRecords: number;
    groupCount: number;
    splits: Record<string, number>;
    labels: Record<string, number>;
    languages: Record<string, number>;
    fixtureOnly: boolean;
    sources: string[];
  };
  validationMacroF1: number;
  testMetrics: ResearchMetrics;
  trainingSeconds: number;
  modelSizeBytes: number;
  meanLatencyMs: number;
  p95LatencyMs: number;
  errors: { sampleId: string; language: string; actual: string; predicted: string; code: string }[];
  featureAssociations: { label: string; terms: string[] }[];
  trainingHistory: { epoch: number; validationLoss: number; validationMacroF1: number }[];
  selectedParameters: Record<string, unknown>;
}
export interface Experiments {
  experiments: Experiment[];
  warnings: string[];
}
