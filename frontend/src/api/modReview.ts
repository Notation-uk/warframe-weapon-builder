import type { ModEffectType } from '../types/enums';
import { apiFetch } from './client';

export interface ModEffect {
  effect_type: ModEffectType | string;
  value: number;
  damage_type: string | null;
}

export interface ModReviewEntry {
  id: number;
  name: string;
  max_rank: number;
  polarity: string;
  compatible_weapon_types: string[];
  effects: ModEffect[];
  raw_stats: string[];
  source: 'curated' | 'extracted';
  wiki_url: string | null;
}

export async function getModsForReview(params: {
  search?: string;
  weapon_type?: string;
  filter_by?: string;
  limit?: number;
  offset?: number;
}): Promise<ModReviewEntry[]> {
  const qs = new URLSearchParams();
  if (params.search)      qs.set('search', params.search);
  if (params.weapon_type) qs.set('weapon_type', params.weapon_type);
  if (params.filter_by)   qs.set('filter_by', params.filter_by);
  if (params.limit != null)  qs.set('limit',  String(params.limit));
  if (params.offset != null) qs.set('offset', String(params.offset));
  const q = qs.toString();
  return apiFetch<ModReviewEntry[]>(`/maintenance/mods${q ? `?${q}` : ''}`);
}

export async function updateModEffects(
  modId: number,
  effects: ModEffect[],
): Promise<ModReviewEntry> {
  return apiFetch<ModReviewEntry>(`/maintenance/mods/${modId}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ effects }),
  });
}
