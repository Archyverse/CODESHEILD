import type { ProjectDto } from '../api/dto';
import type { Project } from '../models';
export const projectMapper = (d: ProjectDto): Project => ({
  id: d.id,
  name: d.name,
  description: d.description,
  createdAt: new Date(d.created_at),
});
