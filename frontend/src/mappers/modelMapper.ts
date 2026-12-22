import type { ModelDto } from '../api/dto';
import type { ModelStatus } from '../models';
export const modelMapper = (d: ModelDto): ModelStatus => ({
  available: d.available,
  modelVersion: d.model_version,
  runtime: d.runtime,
  message: d.message,
  metrics: d.metrics,
});
