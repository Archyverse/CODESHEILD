// Components use these hooks, never raw fetch calls. Query keys keep caching predictable.
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { projectsApi } from '../api/projectsApi';
import { scansApi } from '../api/scansApi';
import { findingsApi } from '../api/findingsApi';
import { modelApi } from '../api/modelApi';
import type { FindingStatus, ScanMode } from '../models';
export const keys = {
  projects: ['projects'] as const,
  project: (id: string) => ['project', id] as const,
  scans: (id: string) => ['scans', id] as const,
  scan: (id: string) => ['scan', id] as const,
  findings: (id: string, p = '') => ['findings', id, p] as const,
  finding: (id: string) => ['finding', id] as const,
  notes: (id: string) => ['notes', id] as const,
  model: ['model'] as const,
};
export const useProjects = () => useQuery({ queryKey: keys.projects, queryFn: projectsApi.list });
export const useProject = (id: string) =>
  useQuery({ queryKey: keys.project(id), queryFn: () => projectsApi.get(id) });
export const useScans = (id: string) =>
  useQuery({ queryKey: keys.scans(id), queryFn: () => scansApi.list(id) });
export const useScan = (id: string) =>
  useQuery({
    queryKey: keys.scan(id),
    queryFn: () => scansApi.get(id),
    refetchInterval: (q) =>
      q.state.data && !['completed', 'failed', 'uploaded', 'rejected'].includes(q.state.data.status)
        ? 1000
        : false,
  });
export const useFindings = (id: string, p: string) =>
  useQuery({ queryKey: keys.findings(id, p), queryFn: () => findingsApi.list(id, p) });
export const useFinding = (id: string) =>
  useQuery({ queryKey: keys.finding(id), queryFn: () => findingsApi.get(id) });
export const useModel = () => useQuery({ queryKey: keys.model, queryFn: modelApi.status });
export const useNotes = (id: string) =>
  useQuery({ queryKey: keys.notes(id), queryFn: () => findingsApi.notes(id) });
export const useCompare = (a: string, b: string) =>
  useQuery({ queryKey: ['compare', a, b], queryFn: () => scansApi.compare(a, b) });
export function useCreateProject() {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: projectsApi.create,
    onSuccess: () => cache.invalidateQueries({ queryKey: keys.projects }),
  });
}
export function useDeleteProject() {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: projectsApi.remove,
    onSuccess: () => cache.invalidateQueries({ queryKey: keys.projects }),
  });
}
export function useSubmitScan(id: string) {
  return useMutation({
    mutationFn: async (data: {
      code: string;
      language: string;
      mode: ScanMode;
      files: File[];
      input: 'paste' | 'upload';
    }) =>
      data.input === 'paste'
        ? scansApi.paste(id, data.code, data.language, data.mode)
        : scansApi.upload(id, data.files, data.mode),
  });
}
export function useStartScan() {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: scansApi.start,
    onSuccess: (s) => cache.setQueryData(keys.scan(s.id), s),
  });
}
export function useSetStatus(id: string) {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: (status: FindingStatus) => findingsApi.setStatus(id, status),
    onSuccess: (f) => {
      cache.setQueryData(keys.finding(id), f);
      void cache.invalidateQueries({ queryKey: ['findings'] });
    },
  });
}
export function useAddNote(id: string) {
  const cache = useQueryClient();
  return useMutation({
    mutationFn: (content: string) => findingsApi.addNote(id, content),
    onSuccess: () => cache.invalidateQueries({ queryKey: keys.notes(id) }),
  });
}
