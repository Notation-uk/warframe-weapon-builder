import { useEffect, useState } from 'react';
import { getEnemies } from '../api/enemies';
import type { EnemySummary } from '../types/api';
import type { Faction } from '../types/enums';

interface UseEnemiesParams {
  search?: string;
  faction?: Faction;
}

interface UseEnemiesResult {
  enemies: EnemySummary[];
  loading: boolean;
  error: string | null;
}

/**
 * Fetches enemies matching the given search/filter params.
 * Re-fetches whenever params change.
 */
export function useEnemies(params: UseEnemiesParams): UseEnemiesResult {
  const [enemies, setEnemies] = useState<EnemySummary[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let stale = false;

    async function fetch() {
      setLoading(true);
      setError(null);

      try {
        const data = await getEnemies({
          search: params.search,
          faction: params.faction,
          limit: 500,
        });
        if (!stale) {
          setEnemies(data);
        }
      } catch (err) {
        if (!stale) {
          setError(err instanceof Error ? err.message : 'Failed to load enemies');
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
  }, [params.search, params.faction]);

  return { enemies, loading, error };
}
