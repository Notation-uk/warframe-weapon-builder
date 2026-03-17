import { useState } from 'react';
import type { FormulaBreakdown, DamageTable } from '../../types/api';
import { formatDps, formatMultiplier } from '../../utils/format';
import DamageTableDisplay from './DamageTableDisplay';

interface DamageBreakdownCardProps {
  breakdown: FormulaBreakdown;
}

interface StepDef {
  label: string;
  table: DamageTable;
  multiplierLabel?: string;
  multiplierValue?: number;
}

export default function DamageBreakdownCard({
  breakdown,
}: DamageBreakdownCardProps) {
  const steps: StepDef[] = [
    {
      label: 'Base Damage',
      table: breakdown.base_damage,
    },
    {
      label: 'After Additive Mods',
      table: breakdown.after_additive_mods,
      multiplierLabel: 'Additive Multiplier',
      multiplierValue: breakdown.additive_multiplier,
    },
    {
      label: 'After Multishot',
      table: breakdown.after_multishot,
      multiplierLabel: 'Multishot Multiplier',
      multiplierValue: breakdown.multishot_multiplier,
    },
    {
      label: 'After Elementals',
      table: breakdown.after_elementals,
    },
    {
      label: 'After Faction Mod',
      table: breakdown.after_faction,
      multiplierLabel: 'Faction Multiplier',
      multiplierValue: breakdown.faction_multiplier,
    },
    {
      label: 'After Crits',
      table: breakdown.after_crits,
      multiplierLabel: 'Avg Crit Multiplier',
      multiplierValue: breakdown.avg_crit_multiplier,
    },
    {
      label: 'After Resistances',
      table: breakdown.after_resistances,
    },
  ];

  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-4">
      <h3 className="mb-4 text-sm font-bold uppercase tracking-wider text-[#00bfff]">
        Damage Pipeline
      </h3>

      <div className="space-y-0">
        {steps.map((step, idx) => (
          <div key={step.label}>
            <StepRow step={step} />
            {idx < steps.length - 1 && (
              <div className="flex justify-center py-1">
                <div className="h-4 w-px bg-[#2a3548]" />
                <svg
                  className="h-4 w-4 text-[#2a3548]"
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                  strokeWidth={2}
                  stroke="currentColor"
                >
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    d="M19 14l-7 7m0 0l-7-7m7 7V3"
                  />
                </svg>
              </div>
            )}
          </div>
        ))}

        {/* Final DPS result */}
        <div className="flex justify-center py-1">
          <div className="h-4 w-px bg-[#2a3548]" />
          <svg
            className="h-4 w-4 text-[#2a3548]"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M19 14l-7 7m0 0l-7-7m7 7V3"
            />
          </svg>
        </div>
        <div className="rounded border border-[#00bfff]/30 bg-[#00bfff]/5 p-3 text-center">
          <p className="text-xs uppercase tracking-wider text-[#8899aa]">
            Final DPS
          </p>
          <p className="mt-1 text-2xl font-bold text-[#00bfff]">
            {formatDps(breakdown.final_dps)}
          </p>
        </div>
      </div>
    </div>
  );
}

function StepRow({ step }: { step: StepDef }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded border border-[#2a3548]/50 bg-[#0a0e14]/50 p-3">
      <button
        type="button"
        onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center justify-between text-left"
      >
        <div className="flex items-center gap-2">
          <svg
            className={`h-3 w-3 text-[#8899aa] transition-transform ${expanded ? 'rotate-90' : ''}`}
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={2}
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M9 5l7 7-7 7"
            />
          </svg>
          <span className="text-sm font-medium text-[#e0e6ed]">
            {step.label}
          </span>
        </div>
        <div className="flex items-center gap-3">
          {step.multiplierLabel && step.multiplierValue != null && (
            <span className="text-xs text-[#d4a843]">
              {step.multiplierLabel}: {formatMultiplier(step.multiplierValue)}
            </span>
          )}
          <span className="text-xs text-[#8899aa]">
            Total: {step.table.total.toFixed(1)}
          </span>
        </div>
      </button>

      {expanded && (
        <div className="mt-3 border-t border-[#2a3548]/50 pt-3">
          <DamageTableDisplay damageTable={step.table} />
        </div>
      )}
    </div>
  );
}
