import type { WeaponDetail, WeaponSummary } from '../types/api';
import type { WeaponType } from '../types/enums';
import { apiFetch } from './client';

export interface GetWeaponsParams {
  search?: string;
  weapon_type?: WeaponType;
  limit?: number;
  offset?: number;
}

export async function getWeapons(
  params: GetWeaponsParams = {},
): Promise<WeaponSummary[]> {
  const qs = new URLSearchParams();
  if (params.search !== undefined) qs.set('search', params.search);
  if (params.weapon_type !== undefined) qs.set('weapon_type', params.weapon_type);
  if (params.limit !== undefined) qs.set('limit', String(params.limit));
  if (params.offset !== undefined) qs.set('offset', String(params.offset));

  const query = qs.toString();
  return apiFetch<WeaponSummary[]>(`/weapons${query ? `?${query}` : ''}`);
}

export async function getWeapon(id: number): Promise<WeaponDetail> {
  return apiFetch<WeaponDetail>(`/weapons/${id}`);
}
