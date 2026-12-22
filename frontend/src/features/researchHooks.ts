import { useQuery } from '@tanstack/react-query';
import { researchApi } from '../api/researchApi';
export const researchKeys = { experiments: ['research', 'experiments'] as const };
export const useExperiments = () =>
  useQuery({ queryKey: researchKeys.experiments, queryFn: researchApi.experiments });
