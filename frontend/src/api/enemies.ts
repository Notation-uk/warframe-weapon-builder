import type { EnemySummary } from '../types/api';
import type { Faction } from '../types/enums';
import { apiFetch } from './client';

export interface GetEnemiesParams {
  search?: string;
  faction?: Faction;
  limit?: number;
  offset?: number;
}

export async function getEnemies(
  params: GetEnemiesParams = {},
): Promise<EnemySummary[]> {
  const qs = new URLSearchParams();
  if (params.search !== undefined) qs.set('search', params.search);
  if (params.faction !== undefined) qs.set('faction', params.faction);
  if (params.limit !== undefined) qs.set('limit', String(params.limit));
  if (params.offset !== undefined) qs.set('offset', String(params.offset));

  const query = qs.toString();
  return apiFetch<EnemySummary[]>(`/enemies${query ? `?${query}` : ''}`);
}
