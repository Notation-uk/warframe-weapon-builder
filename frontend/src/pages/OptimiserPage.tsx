import { useCallback, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import DamageBreakdownCard from '../components/damage/DamageBreakdownCard';
import StepContributionsChart from '../components/damage/StepContributionsChart';
import EnemyConfigPanel from '../components/enemies/EnemyConfigPanel';
import PageContainer from '../components/layout/PageContainer';
import ModCard from '../components/mods/ModCard';
import Badge from '../components/ui/Badge';
import ErrorMessage from '../components/ui/ErrorMessage';
import LoadingSpinner from '../components/ui/LoadingSpinner';
import SearchableSelect from '../components/ui/SearchableSelect';
import { useEnemies } from '../hooks/useEnemies';
import { useOptimise } from '../hooks/useOptimise';
import { useWeapons } from '../hooks/useWeapons';
import type { ScoredBuild, WeaponSummary } from '../types/api';
import {
  DPS_MODE_LABELS,
  FACTION_LIST,
  type DPSMode,
  type Faction,
} from '../types/enums';
import { formatDps, formatNumber } from '../utils/format';

// ── Component ───────────────────────────────────────────────────────

export default function OptimiserPage() {
  const { weaponId: weaponIdParam } = useParams<{ weaponId?: string }>();
  const navigate = useNavigate();

  // ── Config state ──────────────────────────────────────────────────
  const [weaponId, setWeaponId] = useState<number | null>(
    weaponIdParam ? parseInt(weaponIdParam, 10) || null : null,
  );
  const [weaponName, setWeaponName] = useState<string>('');
  const [enemyId, setEnemyId] = useState<number | null>(null);
  const [level, setLevel] = useState(100);
  const [steelPath, setSteelPath] = useState(false);
  const [dpsMode, setDpsMode] = useState<DPSMode>('average_ttk');
  const [targetFaction, setTargetFaction] = useState<Faction | null>(null);
  const [beamWidth, setBeamWidth] = useState(50);
  const [topN, setTopN] = useState(5);
  const [showAdvanced, setShowAdvanced] = useState(false);

  // ── Data hooks ────────────────────────────────────────────────────
  const { weapons } = useWeapons({});
  const { enemies } = useEnemies({});
  const { result, loading, error, run } = useOptimise();

  // Pre-select weapon name if loaded from URL param
  const selectedWeapon = weapons.find((w) => w.id === weaponId);

  // ── Run optimiser ─────────────────────────────────────────────────
  const handleOptimise = useCallback(() => {
    if (weaponId === null || enemyId === null) return;

    run({
      weapon_id: weaponId,
      enemy_config: {
        enemy_id: enemyId,
        level,
        steel_path: steelPath,
      },
      dps_mode: dpsMode,
      target_faction: targetFaction ?? undefined,
      beam_width: beamWidth,
      top_n: topN,
    });
  }, [
    weaponId,
    enemyId,
    level,
    steelPath,
    dpsMode,
    targetFaction,
    beamWidth,
    topN,
    run,
  ]);

  // ── Expanded builds state ─────────────────────────────────────────
  const [expandedRanks, setExpandedRanks] = useState<Set<number>>(new Set());

  function toggleExpanded(rank: number) {
    setExpandedRanks((prev) => {
      const next = new Set(prev);
      if (next.has(rank)) {
        next.delete(rank);
      } else {
        next.add(rank);
      }
      return next;
    });
  }

  // ── Render ────────────────────────────────────────────────────────
  return (
    <PageContainer>
      <h1 className="mb-6 text-2xl font-bold text-[#e0e6ed]">
        Auto Optimiser
      </h1>

      {/* ── Config card ──────────────────────────────────────────────── */}
      <div className="rounded border border-[#2a3548] bg-[#131924] p-6 space-y-5">
        {/* Weapon selector */}
        <div>
          <label className="mb-1 block text-xs text-[#8899aa]">
            Weapon
          </label>
          <SearchableSelect<WeaponSummary>
            items={weapons}
            onSelect={(w) => {
              setWeaponId(w.id);
              setWeaponName(w.name);
            }}
            renderItem={(w) => (
              <div className="flex items-center justify-between">
                <span>{w.name}</span>
                <span className="text-xs text-[#8899aa]">
                  {w.weapon_type}
                </span>
              </div>
            )}
            filterFn={(w, q) =>
              w.name.toLowerCase().includes(q.toLowerCase())
            }
            placeholder="Select a weapon..."
            selectedLabel={selectedWeapon?.name ?? (weaponName || undefined)}
          />
        </div>

        {/* Enemy config */}
        <EnemyConfigPanel
          enemies={enemies}
          selectedEnemyId={enemyId}
          level={level}
          steelPath={steelPath}
          dpsMode={dpsMode}
          onEnemyChange={setEnemyId}
          onLevelChange={setLevel}
          onSteelPathChange={setSteelPath}
          onDpsModeChange={setDpsMode}
        />

        {/* Target faction */}
        <div>
          <label className="mb-2 block text-xs text-[#8899aa]">
            Target Faction (optional)
          </label>
          <div className="flex flex-wrap gap-1">
            <button
              type="button"
              onClick={() => setTargetFaction(null)}
              className={`rounded px-2 py-1.5 text-xs font-medium transition-colors ${
                targetFaction === null
                  ? 'bg-[#00bfff]/20 text-[#00bfff] border border-[#00bfff]/40'
                  : 'bg-[#0a0e14] text-[#8899aa] border border-[#2a3548] hover:text-[#e0e6ed]'
              }`}
            >
              None
            </button>
            {FACTION_LIST.map((f) => (
              <button
                key={f}
                type="button"
                onClick={() => setTargetFaction(f)}
                className={`rounded px-2 py-1.5 text-xs font-medium transition-colors ${
                  targetFaction === f
                    ? 'bg-[#00bfff]/20 text-[#00bfff] border border-[#00bfff]/40'
                    : 'bg-[#0a0e14] text-[#8899aa] border border-[#2a3548] hover:text-[#e0e6ed]'
                }`}
              >
                {f}
              </button>
            ))}
          </div>
        </div>

        {/* Advanced settings */}
        <div>
          <button
            type="button"
            onClick={() => setShowAdvanced((v) => !v)}
            className="flex items-center gap-2 text-xs text-[#8899aa] transition-colors hover:text-[#e0e6ed]"
          >
            <svg
              className={`h-3 w-3 transition-transform ${showAdvanced ? 'rotate-90' : ''}`}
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
            Advanced Settings
          </button>

          {showAdvanced && (
            <div className="mt-3 grid grid-cols-1 gap-4 sm:grid-cols-2">
              {/* Beam width */}
              <div>
                <label className="mb-1 flex items-center justify-between text-xs text-[#8899aa]">
                  <span>Beam Width</span>
                  <span className="text-[#e0e6ed]">{beamWidth}</span>
                </label>
                <input
                  type="range"
                  min={1}
                  max={200}
                  value={beamWidth}
                  onChange={(e) => setBeamWidth(parseInt(e.target.value, 10))}
                  className="w-full accent-[#00bfff]"
                />
              </div>
              {/* Top N */}
              <div>
                <label className="mb-1 flex items-center justify-between text-xs text-[#8899aa]">
                  <span>Top N Results</span>
                  <span className="text-[#e0e6ed]">{topN}</span>
                </label>
                <input
                  type="range"
                  min={1}
                  max={20}
                  value={topN}
                  onChange={(e) => setTopN(parseInt(e.target.value, 10))}
                  className="w-full accent-[#00bfff]"
                />
              </div>
            </div>
          )}
        </div>

        {/* Optimise button */}
        <button
          type="button"
          onClick={handleOptimise}
          disabled={weaponId === null || enemyId === null || loading}
          className="w-full rounded bg-[#00bfff] px-4 py-3 text-sm font-bold text-[#0a0e14] transition-colors hover:bg-[#00bfff]/90 disabled:cursor-not-allowed disabled:opacity-40"
        >
          {loading ? 'Optimising...' : 'Optimise'}
        </button>
      </div>

      {/* ── Loading ──────────────────────────────────────────────────── */}
      {loading && (
        <div className="mt-8">
          <LoadingSpinner message="Optimising... this may take a moment" />
        </div>
      )}

      {/* ── Error ────────────────────────────────────────────────────── */}
      {error && (
        <div className="mt-8">
          <ErrorMessage message={error} />
        </div>
      )}

      {/* ── Results ──────────────────────────────────────────────────── */}
      {result && !loading && (
        <div className="mt-8 space-y-4">
          {/* Results header */}
          <div className="rounded border border-[#2a3548] bg-[#131924] p-4">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-lg font-bold text-[#e0e6ed]">
                {result.weapon_name}
              </h2>
              <Badge label={result.enemy_name} variant="default" />
              <Badge
                label={DPS_MODE_LABELS[result.dps_mode]}
                variant="accent"
              />
            </div>
            <div className="mt-2 flex flex-wrap gap-4 text-xs text-[#8899aa]">
              <span>
                Evaluated{' '}
                <span className="text-[#e0e6ed]">
                  {formatNumber(result.total_candidates_evaluated)}
                </span>{' '}
                candidates
              </span>
              <span>
                Pruned to{' '}
                <span className="text-[#e0e6ed]">
                  {formatNumber(result.pruned_mod_count)}
                </span>{' '}
                mods
              </span>
            </div>
          </div>

          {/* Build cards */}
          {result.builds.map((build) => (
            <BuildCard
              key={build.rank}
              build={build}
              weaponId={weaponId!}
              expanded={expandedRanks.has(build.rank)}
              onToggle={() => toggleExpanded(build.rank)}
              onLoadInBuilder={() => {
                navigate(`/builder/${weaponId}`, {
                  state: { mods: build.mods },
                });
              }}
            />
          ))}
        </div>
      )}
    </PageContainer>
  );
}

// ── Build card subcomponent ─────────────────────────────────────────

function getRankVariant(
  rank: number,
): 'gold' | 'default' | 'accent' {
  if (rank === 1) return 'gold';
  if (rank <= 3) return 'default';
  return 'default';
}

function getRankLabel(rank: number): string {
  if (rank === 1) return '#1';
  if (rank === 2) return '#2';
  if (rank === 3) return '#3';
  return `#${rank}`;
}

function BuildCard({
  build,
  weaponId,
  expanded,
  onToggle,
  onLoadInBuilder,
}: {
  build: ScoredBuild;
  weaponId: number;
  expanded: boolean;
  onToggle: () => void;
  onLoadInBuilder: () => void;
}) {
  return (
    <div className="rounded border border-[#2a3548] bg-[#131924] p-4">
      {/* Header row */}
      <div className="flex items-center gap-4">
        {/* Rank badge */}
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-sm font-bold ${
            build.rank === 1
              ? 'bg-[#d4a843]/20 text-[#d4a843]'
              : build.rank === 2
                ? 'bg-[#a0aab5]/20 text-[#a0aab5]'
                : build.rank === 3
                  ? 'bg-[#cd7f32]/20 text-[#cd7f32]'
                  : 'bg-[#2a3548] text-[#8899aa]'
          }`}
        >
          {getRankLabel(build.rank)}
        </div>

        {/* Score */}
        <div className="flex-1">
          <p className="text-2xl font-bold text-[#00bfff]">
            {formatDps(build.score)}
          </p>
          <p className="text-xs text-[#8899aa]">DPS</p>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onLoadInBuilder}
            className="rounded border border-[#00bfff]/40 bg-[#00bfff]/10 px-3 py-1.5 text-xs font-medium text-[#00bfff] transition-colors hover:bg-[#00bfff]/20"
          >
            Load in Builder
          </button>
          <button
            type="button"
            onClick={onToggle}
            className="rounded border border-[#2a3548] bg-[#0a0e14] px-3 py-1.5 text-xs font-medium text-[#8899aa] transition-colors hover:text-[#e0e6ed]"
          >
            {expanded ? 'Hide Details' : 'Details'}
          </button>
        </div>
      </div>

      {/* Mod strip */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {build.mods.map((mod) => (
          <ModCard key={mod.id} mod={mod} compact />
        ))}
      </div>

      {/* Expandable breakdown */}
      {expanded && (
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <DamageBreakdownCard breakdown={build.breakdown} />
          <StepContributionsChart
            contributions={build.step_contributions}
          />
        </div>
      )}
    </div>
  );
}
