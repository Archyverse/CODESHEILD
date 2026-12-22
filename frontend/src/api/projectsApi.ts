import { http } from './httpClient';
import type { ProjectDto } from './dto';
import { projectMapper } from '../mappers/projectMapper';
export const projectsApi = {
  list: async () => (await http<ProjectDto[]>('/projects')).map(projectMapper),
  get: async (id: string) => projectMapper(await http<ProjectDto>(`/projects/${id}`)),
  create: async (body: { name: string; description: string }) =>
    projectMapper(
      await http<ProjectDto>('/projects', { method: 'POST', body: JSON.stringify(body) }),
    ),
  remove: (id: string) => http<void>(`/projects/${id}`, { method: 'DELETE' }),
};
