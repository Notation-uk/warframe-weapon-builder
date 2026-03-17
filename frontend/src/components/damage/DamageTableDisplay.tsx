import type { DamageTable } from '../../types/api';
import { getDamageColor } from '../../utils/damageColors';

interface DamageTableDisplayProps {
  damageTable: DamageTable;
  compact?: boolean;
}

export default function DamageTableDisplay({
  damageTable,
  compact = false,
}: DamageTableDisplayProps) {
  const entries = Object.entries(damageTable.values).filter(
    ([, v]) => v > 0,
  );

  if (entries.length === 0) {
    return <p className="text-xs text-[#8899aa]">No damage</p>;
  }

  const maxValue = Math.max(...entries.map(([, v]) => v));
  const total = damageTable.total || entries.reduce((s, [, v]) => s + v, 0);

  // Compact mode: single stacked bar
  if (compact) {
    return (
      <div className="flex h-3 w-full overflow-hidden rounded">
        {entries.map(([type, value]) => (
          <div
            key={type}
            title={`${type}: ${value.toFixed(1)} (${((value / total) * 100).toFixed(1)}%)`}
            className="h-full transition-all"
            style={{
              width: `${(value / total) * 100}%`,
              backgroundColor: getDamageColor(type),
              minWidth: value > 0 ? '2px' : '0',
            }}
          />
        ))}
      </div>
    );
  }

  // Full mode: horizontal bars for each type
  return (
    <div className="space-y-1.5">
      {entries.map(([type, value]) => {
        const pct = (value / total) * 100;
        const barWidth = (value / maxValue) * 100;
        const color = getDamageColor(type);
        return (
          <div key={type} className="flex items-center gap-2 text-xs">
            <span
              className="w-20 shrink-0 truncate font-medium"
              style={{ color }}
            >
              {type}
            </span>
            <div className="relative h-3 flex-1 overflow-hidden rounded bg-[#1a2233]">
              <div
                className="h-full rounded transition-all"
                style={{
                  width: `${barWidth}%`,
                  backgroundColor: color,
                  opacity: 0.8,
                }}
              />
            </div>
            <span className="w-14 shrink-0 text-right text-[#e0e6ed]">
              {value.toFixed(1)}
            </span>
            <span className="w-12 shrink-0 text-right text-[#8899aa]">
              {pct.toFixed(1)}%
            </span>
          </div>
        );
      })}
    </div>
  );
}
