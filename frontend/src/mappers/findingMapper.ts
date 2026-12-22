import type { FindingDto, PageDto, NoteDto } from '../api/dto';
import type { Finding, FindingPage, Note } from '../models';
export const findingMapper = (d: FindingDto): Finding => ({
  id: d.id,
  scanId: d.scan_id,
  title: d.title,
  description: d.description,
  severity: d.severity,
  cweId: d.cwe_id,
  filePath: d.file_path,
  startLine: d.start_line,
  snippetStartLine: d.snippet_start_line,
  codeSnippet: d.code_snippet,
  impact: d.impact,
  recommendation: d.recommendation,
  secureExample: d.secure_example,
  ruleConfidence: d.rule_confidence,
  mlLabel: d.ml_label,
  mlConfidence: d.ml_confidence,
  mlModelVersion: d.ml_model_version,
  finalConfidence: d.final_confidence,
  modelDisagreement: d.model_disagreement,
  status: d.status,
  dataFlow: d.data_flow,
});
export const pageMapper = (d: PageDto): FindingPage => ({
  items: d.items.map(findingMapper),
  total: d.total,
  page: d.page,
  pageSize: d.page_size,
});
export const noteMapper = (d: NoteDto): Note => ({
  id: d.id,
  content: d.content,
  createdAt: new Date(d.created_at),
});
