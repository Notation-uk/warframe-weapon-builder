import { useEffect, useMemo, useState } from 'react';
import { postPreview } from '../api/optimise';
import type { EnemyConfigRequest, PreviewResponse } from '../types/api';
import type { DPSMode } from '../types/enums';
import { useDebounce } from './useDebounce';

interface UsePreviewParams {
  weaponId: number | null;
  modIds: number[];
  enemyConfig: EnemyConfigRequest | null;
  dpsMode: DPSMode;
}

interface UsePreviewResult {
  preview: PreviewResponse | null;
  loading: boolean;
  error: string | null;
}

/**
 * Debounces the preview params (300ms) and calls postPreview()
 * whenever the debounced params change, provided both weaponId
 * and enemyConfig are set. Skips the request otherwise.
 */
export function usePreview(params: UsePreviewParams): UsePreviewResult {
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Stabilise the params into a single JSON string for debouncing.
  // This avoids object identity issues with useDebounce.
  const serialised = useMemo(
    () =>
      JSON.stringify({
        weaponId: params.weaponId,
        modIds: params.modIds,
        enemyConfig: params.enemyConfig,
        dpsMode: params.dpsMode,
      }),
    [params.weaponId, params.modIds, params.enemyConfig, params.dpsMode],
  );

  const debouncedSerialised = useDebounce(serialised, 300);

  useEffect(() => {
    const debounced: UsePreviewParams = JSON.parse(debouncedSerialised);

    if (debounced.weaponId === null || debounced.enemyConfig === null) {
      setPreview(null);
      setError(null);
      setLoading(false);
      return;
    }

    let stale = false;

    async function fetch() {
      setLoading(true);
      setError(null);

      try {
        const data = await postPreview({
          weapon_id: debounced.weaponId!,
          mod_ids: debounced.modIds,
          enemy_config: debounced.enemyConfig!,
          dps_mode: debounced.dpsMode,
        });
        if (!stale) {
          setPreview(data);
        }
      } catch (err) {
        if (!stale) {
          setError(err instanceof Error ? err.message : 'Failed to load preview');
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
  }, [debouncedSerialised]);

  return { preview, loading, error };
}
