import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import PageContainer from '../components/layout/PageContainer';
import ErrorMessage from '../components/ui/ErrorMessage';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import SearchInput from '../components/ui/SearchInput';
import { useWeapons } from '../hooks/useWeapons';
import type { WeaponSummary } from '../types/api';
import { WEAPON_TYPE_LIST, type WeaponType } from '../types/enums';
import { formatNumber, formatPercent } from '../utils/format';

// ── Sort helpers ────────────────────────────────────────────────────

type SortKey =
  | 'name'
  | 'weapon_type'
  | 'total_damage'
  | 'fire_rate'
  | 'crit_chance'
  | 'crit_multiplier'
  | 'status_chance';

type SortDir = 'asc' | 'desc';

interface ColumnDef {
  key: SortKey;
  label: string;
  align?: 'left' | 'right';
}

const COLUMNS: ColumnDef[] = [
  { key: 'name', label: 'Name', align: 'left' },
  { key: 'weapon_type', label: 'Type', align: 'left' },
  { key: 'total_damage', label: 'Total DMG', align: 'right' },
  { key: 'fire_rate', label: 'Fire Rate', align: 'right' },
  { key: 'crit_chance', label: 'Crit %', align: 'right' },
  { key: 'crit_multiplier', label: 'Crit Mult', align: 'right' },
  { key: 'status_chance', label: 'Status %', align: 'right' },
];

function compareWeapons(
  a: WeaponSummary,
  b: WeaponSummary,
  key: SortKey,
): number {
  switch (key) {
    case 'name':
      return a.name.localeCompare(b.name);
    case 'weapon_type':
      return a.weapon_type.localeCompare(b.weapon_type);
    case 'total_damage':
      return a.total_damage - b.total_damage;
    case 'fire_rate':
      return a.fire_rate - b.fire_rate;
    case 'crit_chance':
      return a.crit_chance - b.crit_chance;
    case 'crit_multiplier':
      return a.crit_multiplier - b.crit_multiplier;
    case 'status_chance':
      return a.status_chance - b.status_chance;
    default:
      return 0;
  }
}

// ── Component ───────────────────────────────────────────────────────

export default function WeaponIndexPage() {
  const navigate = useNavigate();

  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<WeaponType | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>('name');
  const [sortDir, setSortDir] = useState<SortDir>('asc');

  const { weapons, loading, error } = useWeapons({
    search: search || undefined,
    weapon_type: typeFilter ?? undefined,
  });

  // Client-side sort
  const sorted = useMemo(() => {
    const copy = [...weapons];
    copy.sort((a, b) => {
      const cmp = compareWeapons(a, b, sortKey);
      return sortDir === 'asc' ? cmp : -cmp;
    });
    return copy;
  }, [weapons, sortKey, sortDir]);

  function handleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortKey(key);
      setSortDir('asc');
    }
  }

  function sortArrow(key: SortKey) {
    if (sortKey !== key) return null;
    return sortDir === 'asc' ? ' \u25B2' : ' \u25BC';
  }

  return (
    <PageContainer>
      {/* Title */}
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-[#e0e6ed]">Weapon Index</h1>
        <p className="mt-1 text-sm text-[#8899aa]">
          {weapons.length} weapon{weapons.length !== 1 ? 's' : ''} available
        </p>
      </div>

      {/* Search + filter row */}
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
        <SearchInput
          value={search}
          onChange={setSearch}
          placeholder="Search weapons..."
          className="sm:w-72"
        />

        <div className="flex gap-1">
          <FilterButton
            label="All"
            active={typeFilter === null}
            onClick={() => setTypeFilter(null)}
          />
          {WEAPON_TYPE_LIST.map((wt) => (
            <FilterButton
              key={wt}
              label={wt}
              active={typeFilter === wt}
              onClick={() => setTypeFilter(wt)}
            />
          ))}
        </div>
      </div>

      {/* Content */}
      {loading && <LoadingSpinner message="Loading weapons..." />}
      {error && <ErrorMessage message={error} />}

      {!loading && !error && (
        <div className="overflow-x-auto rounded border border-[#2a3548]">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[#2a3548] bg-[#131924]">
                {COLUMNS.map((col) => (
                  <th
                    key={col.key}
                    onClick={() => handleSort(col.key)}
                    className={`cursor-pointer select-none px-4 py-3 text-xs font-semibold uppercase tracking-wider text-[#8899aa] transition-colors hover:text-[#e0e6ed] ${
                      col.align === 'right' ? 'text-right' : 'text-left'
                    }`}
                  >
                    {col.label}
                    {sortArrow(col.key)}
                  </th>
                ))}
                <th className="px-4 py-3 text-right text-xs font-semibold uppercase tracking-wider text-[#8899aa]">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {sorted.map((w) => (
                <tr
                  key={w.id}
                  className="border-b border-[#2a3548]/50 transition-colors hover:bg-[#131924]/60"
                >
                  <td className="px-4 py-3 font-medium text-[#e0e6ed]">
                    <span className="flex items-center gap-2">
                      {w.name}
                      {w.is_incarnon && (
                        <span className="inline-block rounded bg-[#d4a843]/15 px-1.5 py-0.5 text-[10px] font-medium text-[#d4a843]">
                          Incarnon
                        </span>
                      )}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-[#8899aa]">
                    {w.weapon_type}
                  </td>
                  <td className="px-4 py-3 text-right text-[#e0e6ed]">
                    {formatNumber(w.total_damage)}
                  </td>
                  <td className="px-4 py-3 text-right text-[#e0e6ed]">
                    {formatNumber(w.fire_rate)}
                  </td>
                  <td
                    className={`px-4 py-3 text-right ${
                      w.crit_chance >= 0.25
                        ? 'text-[#d4a843]'
                        : 'text-[#e0e6ed]'
                    }`}
                  >
                    {formatPercent(w.crit_chance)}
                  </td>
                  <td
                    className={`px-4 py-3 text-right ${
                      w.crit_multiplier >= 2.5
                        ? 'text-[#d4a843]'
                        : 'text-[#e0e6ed]'
                    }`}
                  >
                    {w.crit_multiplier.toFixed(1)}x
                  </td>
                  <td
                    className={`px-4 py-3 text-right ${
                      w.status_chance >= 0.25
                        ? 'text-[#d4a843]'
                        : 'text-[#e0e6ed]'
                    }`}
                  >
                    {formatPercent(w.status_chance)}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => navigate(`/builder/${w.id}`)}
                        className="rounded border border-[#00bfff]/40 bg-[#00bfff]/10 px-3 py-1 text-xs font-medium text-[#00bfff] transition-colors hover:bg-[#00bfff]/20"
                      >
                        Build
                      </button>
                      <button
                        type="button"
                        onClick={() => navigate(`/optimiser/${w.id}`)}
                        className="rounded border border-[#d4a843]/40 bg-[#d4a843]/10 px-3 py-1 text-xs font-medium text-[#d4a843] transition-colors hover:bg-[#d4a843]/20"
                      >
                        Optimise
                      </button>
                    </div>
                  </td>
                </tr>
              ))}

              {sorted.length === 0 && (
                <tr>
                  <td
                    colSpan={8}
                    className="px-4 py-12 text-center text-sm text-[#8899aa]"
                  >
                    No weapons match the current filters
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </PageContainer>
  );
}

// ── Subcomponent: filter button ─────────────────────────────────────

function FilterButton({
  label,
  active,
  onClick,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rounded px-3 py-1.5 text-xs font-medium transition-colors ${
        active
          ? 'bg-[#00bfff]/20 text-[#00bfff] border border-[#00bfff]/40'
          : 'bg-[#131924] text-[#8899aa] border border-[#2a3548] hover:text-[#e0e6ed]'
      }`}
    >
      {label}
    </button>
  );
}
