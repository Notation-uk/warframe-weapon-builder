import type { StepContributions } from '../../types/api';
import { formatMultiplier } from '../../utils/format';

interface StepContributionsChartProps {
  contributions: StepContributions;
}

interface BarDef {
  label: string;
  value: number;
  color: string;
}

export default function StepContributionsChart({
  contributions,
}: StepContributionsChartProps) {
  const bars: BarDef[] = [
    {
      label: 'Base Damage',
      value: contributions.base_damage,
      color: '#00bfff', // accent cyan
    },
    {
      label: 'Additive Mods',
      value: contributions.additive_mods_multiplier,
      color: '#2ed573', // green
    },
    {
      label: 'Multishot',
      value: contributions.multishot_multiplier,
      color: '#ff9f43', // orange
    },
    {
      label: 'Elemental',
      value: contributions.elemental_damage_added,
      color: '#a55eea', // purple
    },
    {
      label: 'Faction',
      value: contributions.faction_multiplier,
      color: '#d4a843', // gold
    },
    {
      label: 'Critical',
      value: contributions.avg_crit_multiplier,
      color: '#ff4757', // red
    },
  ];

  const maxValue = Math.max(...bars.map((b) => b.value), 1);

  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-4">
      <h3 className="mb-4 text-sm font-bold uppercase tracking-wider text-[#00bfff]">
        Step Contributions
      </h3>

      <div className="space-y-2">
        {bars.map((bar) => {
          const barWidth = Math.max((bar.value / maxValue) * 100, 0);
          return (
            <div key={bar.label} className="flex items-center gap-3">
              <span className="w-28 shrink-0 text-right text-xs text-[#8899aa]">
                {bar.label}
              </span>
              <div className="relative h-5 flex-1 overflow-hidden rounded bg-[#1a2233]">
                <div
                  className="h-full rounded transition-all"
                  style={{
                    width: `${barWidth}%`,
                    backgroundColor: bar.color,
                    opacity: 0.75,
                  }}
                />
              </div>
              <span className="w-16 shrink-0 text-right text-xs font-medium text-[#e0e6ed]">
                {formatMultiplier(bar.value)}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
