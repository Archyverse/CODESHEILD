import { http } from './httpClient';
import type { ModelDto } from './dto';
import { modelMapper } from '../mappers/modelMapper';
export const modelApi = { status: async () => modelMapper(await http<ModelDto>('/model/status')) };
