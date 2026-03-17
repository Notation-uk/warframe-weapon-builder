import type { ModSummary } from '../types/api';
import type { ModEffectType, WeaponType } from '../types/enums';
import { apiFetch } from './client';

export interface GetModsParams {
  search?: string;
  effect_type?: ModEffectType;
  weapon_type?: WeaponType;
  has_effects?: boolean;
  limit?: number;
  offset?: number;
}

export async function getMods(
  params: GetModsParams = {},
): Promise<ModSummary[]> {
  const qs = new URLSearchParams();
  if (params.search !== undefined) qs.set('search', params.search);
  if (params.effect_type !== undefined) qs.set('effect_type', params.effect_type);
  if (params.weapon_type !== undefined) qs.set('weapon_type', params.weapon_type);
  if (params.has_effects !== undefined) qs.set('has_effects', String(params.has_effects));
  if (params.limit !== undefined) qs.set('limit', String(params.limit));
  if (params.offset !== undefined) qs.set('offset', String(params.offset));

  const query = qs.toString();
  return apiFetch<ModSummary[]>(`/mods${query ? `?${query}` : ''}`);
}
