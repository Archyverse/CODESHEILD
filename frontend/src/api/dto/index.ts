import type { FindingStatus, ScanMode } from '../../models';
export interface ProjectDto {
  id: string;
  name: string;
  description: string;
  created_at: string;
}
export interface ScanDto {
  id: string;
  project_id: string;
  status: string;
  scan_mode: ScanMode;
  detected_languages: string[];
  total_files: number;
  total_lines: number;
  progress: number;
  current_stage: string;
  security_score: number | null;
  ml_enabled: boolean;
  ml_status: string;
  ml_model_version: string | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  files: { relative_path: string; language: string; line_count: number }[];
}
export interface FindingDto {
  id: string;
  scan_id: string;
  title: string;
  description: string;
  severity: string;
  cwe_id: string;
  file_path: string;
  start_line: number;
  snippet_start_line: number;
  code_snippet: string;
  impact: string;
  recommendation: string;
  secure_example: string;
  rule_confidence: number;
  ml_label: string | null;
  ml_confidence: number | null;
  ml_model_version: string | null;
  final_confidence: number;
  model_disagreement: boolean;
  status: FindingStatus;
  data_flow: string[];
}
export interface ModelDto {
  available: boolean;
  model_version: string | null;
  runtime: string;
  message: string | null;
  metrics: Record<string, unknown> | null;
}
export interface PageDto {
  items: FindingDto[];
  total: number;
  page: number;
  page_size: number;
}
export interface ComparisonDto {
  old_scan: ScanDto;
  new_scan: ScanDto;
  fixed: FindingDto[];
  new: FindingDto[];
  unchanged: FindingDto[];
  reopened: FindingDto[];
  score_change: number;
}
export interface NoteDto {
  id: string;
  content: string;
  created_at: string;
}
