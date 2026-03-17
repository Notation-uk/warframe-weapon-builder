import { useEffect, useState } from 'react';
import { getMods } from '../api/mods';
import type { ModSummary } from '../types/api';
import type { WeaponType } from '../types/enums';

interface UseModsParams {
  search?: string;
  weapon_type?: WeaponType;
  has_effects?: boolean;
}

interface UseModsResult {
  mods: ModSummary[];
  loading: boolean;
  error: string | null;
}

/**
 * Fetches mods matching the given search/filter params.
 * Defaults has_effects to true so only mods with quantified effects
 * are returned (matching the curated mod set).
 * Re-fetches whenever params change.
 */
export function useMods(params: UseModsParams): UseModsResult {
  const [mods, setMods] = useState<ModSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const hasEffects = params.has_effects ?? true;

  useEffect(() => {
    let stale = false;

    async function fetch() {
      setLoading(true);
      setError(null);

      try {
        const data = await getMods({
          search: params.search,
          weapon_type: params.weapon_type,
          has_effects: hasEffects,
          limit: 500,
        });
        if (!stale) {
          setMods(data);
        }
      } catch (err) {
        if (!stale) {
          setError(err instanceof Error ? err.message : 'Failed to load mods');
        }
      } finally {
        if (!stale) {
          setLoading(false);
        }
      }
    }

    fetch();

    return () => {
      stale = true;
    };
  }, [params.search, params.weapon_type, hasEffects]);

  return { mods, loading, error };
}
