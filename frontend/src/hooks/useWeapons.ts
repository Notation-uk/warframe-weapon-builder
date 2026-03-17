import { useEffect, useState } from 'react';
import { getWeapons } from '../api/weapons';
import type { WeaponSummary } from '../types/api';
import type { WeaponType } from '../types/enums';

interface UseWeaponsParams {
  search?: string;
  weapon_type?: WeaponType;
}

interface UseWeaponsResult {
  weapons: WeaponSummary[];
  loading: boolean;
  error: string | null;
}

/**
 * Fetches all weapons matching the given search/filter params.
 * Re-fetches whenever params change. Uses a stale flag for cleanup
 * to avoid updating state after the effect has been superseded.
 */
export function useWeapons(params: UseWeaponsParams): UseWeaponsResult {
  const [weapons, setWeapons] = useState<WeaponSummary[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;

    async function fetch() {
      setLoading(true);
      setError(null);

      try {
        const data = await getWeapons({
          search: params.search,
          weapon_type: params.weapon_type,
          limit: 500,
        });
        if (!stale) {
          setWeapons(data);
        }
      } catch (err) {
        if (!stale) {
          setError(err instanceof Error ? err.message : 'Failed to load weapons');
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
  }, [params.search, params.weapon_type]);

  return { weapons, loading, error };
}
