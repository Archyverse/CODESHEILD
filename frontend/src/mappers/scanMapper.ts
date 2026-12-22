// Convert backend snake_case and date strings at the API boundary, before UI rendering.
import type { ScanDto, ComparisonDto } from '../api/dto';
import type { Scan, Comparison } from '../models';
import { findingMapper } from './findingMapper';
export const scanMapper = (d: ScanDto): Scan => ({
  id: d.id,
  projectId: d.project_id,
  status: d.status,
  scanMode: d.scan_mode,
  detectedLanguages: d.detected_languages,
  totalFiles: d.total_files,
  totalLines: d.total_lines,
  progress: d.progress,
  currentStage: d.current_stage,
  securityScore: d.security_score,
  mlEnabled: d.ml_enabled,
  mlStatus: d.ml_status,
  mlModelVersion: d.ml_model_version,
  errorMessage: d.error_message,
  createdAt: new Date(d.created_at),
  startedAt: d.started_at ? new Date(d.started_at) : null,
  completedAt: d.completed_at ? new Date(d.completed_at) : null,
  files: d.files.map((f) => ({
    relativePath: f.relative_path,
    language: f.language,
    lineCount: f.line_count,
  })),
});
export const comparisonMapper = (d: ComparisonDto): Comparison => ({
  oldScan: scanMapper(d.old_scan),
  newScan: scanMapper(d.new_scan),
  fixed: d.fixed.map(findingMapper),
  new: d.new.map(findingMapper),
  unchanged: d.unchanged.map(findingMapper),
  reopened: d.reopened.map(findingMapper),
  scoreChange: d.score_change,
});
