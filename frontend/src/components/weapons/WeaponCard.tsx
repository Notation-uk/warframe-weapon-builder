import type { WeaponSummary } from '../../types/api';
import { formatPercent, formatNumber } from '../../utils/format';
import Badge from '../ui/Badge';

interface WeaponCardProps {
  weapon: WeaponSummary;
  onBuild?: () => void;
  onOptimise?: () => void;
}

export default function WeaponCard({
  weapon,
  onBuild,
  onOptimise,
}: WeaponCardProps) {
  return (
    <div className="flex items-center gap-4 rounded border border-[#2a3548] bg-[#131924] px-4 py-3 transition-colors hover:border-[#2a3548]/80">
      {/* Name + Type */}
      <div className="min-w-0 flex-1">
        <div className="flex items-center gap-2">
          <span className="truncate text-sm font-bold text-[#e0e6ed]">
            {weapon.name}
          </span>
          <Badge label={weapon.weapon_type} variant="accent" />
          {weapon.is_incarnon && <Badge label="Incarnon" variant="gold" />}
        </div>
      </div>

      {/* Stats row */}
      <div className="flex shrink-0 items-center gap-4 text-xs">
        <StatCell label="DMG" value={formatNumber(weapon.total_damage)} />
        <StatCell label="FR" value={formatNumber(weapon.fire_rate)} />
        <StatCell
          label="CC"
          value={formatPercent(weapon.crit_chance)}
          highlight={weapon.crit_chance >= 0.25}
        />
        <StatCell
          label="SC"
          value={formatPercent(weapon.status_chance)}
          highlight={weapon.status_chance >= 0.25}
        />
      </div>

      {/* Action buttons */}
      <div className="flex shrink-0 items-center gap-2">
        {onBuild && (
          <button
            type="button"
            onClick={onBuild}
            className="rounded border border-[#00bfff]/40 bg-[#00bfff]/10 px-3 py-1.5 text-xs font-medium text-[#00bfff] transition-colors hover:bg-[#00bfff]/20"
          >
            Build
          </button>
        )}
        {onOptimise && (
          <button
            type="button"
            onClick={onOptimise}
            className="rounded border border-[#d4a843]/40 bg-[#d4a843]/10 px-3 py-1.5 text-xs font-medium text-[#d4a843] transition-colors hover:bg-[#d4a843]/20"
          >
            Optimise
          </button>
        )}
      </div>
    </div>
  );
}

function StatCell({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className="text-center">
      <p className="text-[10px] uppercase text-[#8899aa]">{label}</p>
      <p
        className={`font-medium ${
          highlight ? 'text-[#d4a843]' : 'text-[#e0e6ed]'
        }`}
      >
        {value}
      </p>
    </div>
  );
}
