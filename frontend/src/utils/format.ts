export function formatDps(v: number): string {
  if (v >= 1_000_000) {
    return `${(v / 1_000_000).toFixed(2)}M`;
  }
  if (v >= 1_000) {
    return `${(v / 1_000).toFixed(1)}K`;
  }
  return v.toFixed(1);
}

export function formatPercent(v: number): string {
  return `${(v * 100).toFixed(1)}%`;
}

export function formatMultiplier(v: number): string {
  return `x${v.toFixed(2)}`;
}

export function formatNumber(v: number): string {
  return v.toLocaleString(undefined, { maximumFractionDigits: 1 });
}

export function formatModEffect(v: number): string {
  const sign = v >= 0 ? '+' : '';
  return `${sign}${(v * 100).toFixed(0)}%`;
}
