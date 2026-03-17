import { useEffect, useState } from 'react';

/**
 * Debounces a value by the given delay in milliseconds.
 * Returns the debounced value which only updates after the caller
 * stops changing `value` for at least `delay` ms.
 */
export function useDebounce<T>(value: T, delay: number = 300): T {
  const [debounced, setDebounced] = useState<T>(value);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebounced(value);
    }, delay);

    return () => {
      clearTimeout(timer);
    };
  }, [value, delay]);

  return debounced;
}
