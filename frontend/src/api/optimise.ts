import type {
  OptimiseRequest,
  OptimiseResponse,
  PreviewRequest,
  PreviewResponse,
} from '../types/api';
import { apiFetch } from './client';

export async function postOptimise(
  body: OptimiseRequest,
): Promise<OptimiseResponse> {
  return apiFetch<OptimiseResponse>('/optimise', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export async function postPreview(
  body: PreviewRequest,
): Promise<PreviewResponse> {
  return apiFetch<PreviewResponse>('/preview', {
    method: 'POST',
    body: JSON.stringify(body),
  });
}
