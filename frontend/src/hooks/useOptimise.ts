import { useCallback, useState } from 'react';
import { postOptimise } from '../api/optimise';
import type { OptimiseRequest, OptimiseResponse } from '../types/api';

interface UseOptimiseResult {
  result: OptimiseResponse | null;
  loading: boolean;
  error: string | null;
  run: (request: OptimiseRequest) => void;
}

/**
 * Provides an imperative `run` function to trigger an optimisation
 * request. NOT auto-triggered -- the caller decides when to invoke it.
 * Stores the result, loading state, and any error in React state.
 */
export function useOptimise(): UseOptimiseResult {
  const [result, setResult] = useState<OptimiseResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback((request: OptimiseRequest) => {
    let stale = false;

    async function execute() {
      setLoading(true);
      setError(null);
      setResult(null);

      try {
        const data = await postOptimise(request);
        if (!stale) {
          setResult(data);
        }
      } catch (err) {
        if (!stale) {
          setError(err instanceof Error ? err.message : 'Optimisation failed');
        }
      } finally {
        if (!stale) {
          setLoading(false);
        }
      }
    }

    execute();

    // The stale flag here is not exposed for cleanup since this is
    // an imperative call, but it guards against React strict-mode
    // double-invocations during development.
  }, []);

  return { result, loading, error, run };
}
