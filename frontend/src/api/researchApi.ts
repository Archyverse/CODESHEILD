import { http } from './httpClient';
import type { ExperimentsDto } from './dto/researchDto';
import { researchMapper } from '../mappers/researchMapper';
export const researchApi = {
  experiments: async () => researchMapper(await http<ExperimentsDto>('/model/experiments')),
};
