import { http } from './httpClient';
import type { FindingDto, PageDto, NoteDto } from './dto';
import { findingMapper, pageMapper, noteMapper } from '../mappers/findingMapper';
import type { FindingStatus } from '../models';
export const findingsApi = {
  list: async (id: string, params: string) =>
    pageMapper(await http<PageDto>(`/scans/${id}/findings?${params}`)),
  get: async (id: string) => findingMapper(await http<FindingDto>(`/findings/${id}`)),
  setStatus: async (id: string, status: FindingStatus) =>
    findingMapper(
      await http<FindingDto>(`/findings/${id}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    ),
  notes: async (id: string) => (await http<NoteDto[]>(`/findings/${id}/notes`)).map(noteMapper),
  addNote: async (id: string, content: string) =>
    noteMapper(
      await http<NoteDto>(`/findings/${id}/notes`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      }),
    ),
};
