export type ScanMode = 'rules' | 'hybrid';
export type FindingStatus = 'open' | 'fixed' | 'false_positive' | 'accepted_risk';
export interface Project {
  id: string;
  name: string;
  description: string;
  createdAt: Date;
}
export interface SourceFile {
  relativePath: string;
  language: string;
  lineCount: number;
}
export interface Scan {
  id: string;
  projectId: string;
  status: string;
  scanMode: ScanMode;
  detectedLanguages: string[];
  totalFiles: number;
  totalLines: number;
  progress: number;
  currentStage: string;
  securityScore: number | null;
  mlEnabled: boolean;
  mlStatus: string;
  mlModelVersion: string | null;
  errorMessage: string | null;
  createdAt: Date;
  startedAt: Date | null;
  completedAt: Date | null;
  files: SourceFile[];
}
export interface Finding {
  id: string;
  scanId: string;
  title: string;
  description: string;
  severity: string;
  cweId: string;
  filePath: string;
  startLine: number;
  snippetStartLine: number;
  codeSnippet: string;
  impact: string;
  recommendation: string;
  secureExample: string;
  ruleConfidence: number;
  mlLabel: string | null;
  mlConfidence: number | null;
  mlModelVersion: string | null;
  finalConfidence: number;
  modelDisagreement: boolean;
  status: FindingStatus;
  dataFlow: string[];
}
export interface ModelStatus {
  available: boolean;
  modelVersion: string | null;
  runtime: string;
  message: string | null;
  metrics: Record<string, unknown> | null;
}
export interface FindingPage {
  items: Finding[];
  total: number;
  page: number;
  pageSize: number;
}
export interface Comparison {
  oldScan: Scan;
  newScan: Scan;
  fixed: Finding[];
  new: Finding[];
  unchanged: Finding[];
  reopened: Finding[];
  scoreChange: number;
}
export interface Note {
  id: string;
  content: string;
  createdAt: Date;
}
