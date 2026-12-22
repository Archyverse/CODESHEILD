import { http } from './httpClient';
import type { ScanDto, ComparisonDto } from './dto';
import { scanMapper, comparisonMapper } from '../mappers/scanMapper';
import type { ScanMode } from '../models';
export const scansApi = {
  list: async (id: string) => (await http<ScanDto[]>(`/projects/${id}/scans`)).map(scanMapper),
  get: async (id: string) => scanMapper(await http<ScanDto>(`/scans/${id}`)),
  paste: async (id: string, code: string, language: string, scanMode: ScanMode) =>
    scanMapper(
      await http<ScanDto>(`/projects/${id}/scans/paste`, {
        method: 'POST',
        body: JSON.stringify({ code, language, scan_mode: scanMode }),
      }),
    ),
  upload: async (id: string, files: File[], mode: ScanMode) => {
    const body = new FormData();
    files.forEach((f) => body.append('files', f));
    body.append('scan_mode', mode);
    return scanMapper(
      await http<ScanDto>(`/projects/${id}/scans/upload`, { method: 'POST', body }),
    );
  },
  start: async (id: string) =>
    scanMapper(await http<ScanDto>(`/scans/${id}/start`, { method: 'POST' })),
  compare: async (a: string, b: string) =>
    comparisonMapper(await http<ComparisonDto>(`/scans/${a}/compare/${b}`)),
};
