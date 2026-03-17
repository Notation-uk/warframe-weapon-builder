import type { WeaponDetail, DamageTable } from '../../types/api';
import { formatPercent, formatNumber } from '../../utils/format';
import Badge from '../ui/Badge';
import DamageTableDisplay from '../damage/DamageTableDisplay';

interface WeaponStatsPanelProps {
  weapon: WeaponDetail;
}

export default function WeaponStatsPanel({ weapon }: WeaponStatsPanelProps) {
  // Build a DamageTable from the weapon's base_damage record
  const damageTable: DamageTable = {
    values: weapon.base_damage,
    total: weapon.total_damage,
  };

  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-4">
      {/* Header */}
      <div className="mb-4 flex items-center gap-2">
        <h2 className="text-lg font-bold text-[#e0e6ed]">{weapon.name}</h2>
        <Badge label={weapon.weapon_type} variant="accent" />
        {weapon.is_incarnon && <Badge label="Incarnon" variant="gold" />}
      </div>

      {/* Damage breakdown */}
      <div className="mb-4">
        <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#8899aa]">
          Base Damage
        </h3>
        <DamageTableDisplay damageTable={damageTable} />
      </div>

      {/* Stats table */}
      <div className="grid grid-cols-2 gap-x-6 gap-y-2">
        <StatRow label="Total Damage" value={formatNumber(weapon.total_damage)} />
        <StatRow label="Fire Rate" value={formatNumber(weapon.fire_rate)} />
        <StatRow label="Reload Time" value={`${weapon.reload_time.toFixed(1)}s`} />
        <StatRow label="Magazine Size" value={String(weapon.magazine_size)} />
        <StatRow
          label="Crit Chance"
          value={formatPercent(weapon.crit_chance)}
          highlight={weapon.crit_chance >= 0.25}
        />
        <StatRow
          label="Crit Multiplier"
          value={`${weapon.crit_multiplier.toFixed(1)}x`}
          highlight={weapon.crit_multiplier >= 2.5}
        />
        <StatRow
          label="Status Chance"
          value={formatPercent(weapon.status_chance)}
          highlight={weapon.status_chance >= 0.25}
        />
        <StatRow label="Multishot" value={formatNumber(weapon.multishot)} />
        {weapon.aoe_radius > 0 && (
          <StatRow label="AoE Radius" value={`${weapon.aoe_radius.toFixed(1)}m`} />
        )}
      </div>
    </div>
  );
}

function StatRow({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className="flex items-center justify-between border-b border-[#2a3548]/40 py-1">
      <span className="text-xs text-[#8899aa]">{label}</span>
      <span
        className={`text-sm font-medium ${
          highlight ? 'text-[#d4a843]' : 'text-[#e0e6ed]'
        }`}
      >
        {value}
      </span>
    </div>
  );
}
