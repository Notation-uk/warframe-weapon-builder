import { useCallback, useEffect, useMemo, useState } from 'react';
import { useLocation, useParams } from 'react-router-dom';
import DamageBreakdownCard from '../components/damage/DamageBreakdownCard';
import StepContributionsChart from '../components/damage/StepContributionsChart';
import EnemyConfigPanel from '../components/enemies/EnemyConfigPanel';
import PageContainer from '../components/layout/PageContainer';
import ModPicker from '../components/mods/ModPicker';
import ModSlotGrid from '../components/mods/ModSlotGrid';
import SearchableSelect from '../components/ui/SearchableSelect';
import WeaponStatsPanel from '../components/weapons/WeaponStatsPanel';
import { BuildProvider, useBuild } from '../context/BuildContext';
import { useEnemies } from '../hooks/useEnemies';
import { useMods } from '../hooks/useMods';
import { useWeapons } from '../hooks/useWeapons';
import type { BuildMod, ModSummary, WeaponSummary } from '../types/api';
import { formatDps } from '../utils/format';

// ── Outer wrapper with provider ─────────────────────────────────────

export default function BuilderPage() {
  return (
    <BuildProvider>
      <BuilderPageInner />
    </BuildProvider>
  );
}

// ── Inner page (has access to BuildContext) ──────────────────────────

function BuilderPageInner() {
  const { weaponId: weaponIdParam } = useParams<{ weaponId?: string }>();
  const location = useLocation();

  const {
    selectedWeaponId,
    selectedWeapon,
    modSlots,
    enemyConfig,
    dpsMode,
    preview,
    previewLoading,
    setWeaponId,
    setModSlot,
    clearModSlot,
    setEnemyId,
    setLevel,
    setSteelPath,
    setDpsMode,
    loadBuild,
  } = useBuild();

  // Load weapon from URL param on mount
  useEffect(() => {
    if (weaponIdParam) {
      const id = parseInt(weaponIdParam, 10);
      if (!isNaN(id) && id !== selectedWeaponId) {
        setWeaponId(id);
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Load build from router state (from optimiser "Load in Builder")
  useEffect(() => {
    const state = location.state as { mods?: BuildMod[] } | null;
    if (state?.mods && state.mods.length > 0) {
      loadBuild(state.mods);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ── Mod picker state ──────────────────────────────────────────────
  const [pickerSlotIndex, setPickerSlotIndex] = useState<number | null>(null);

  const { weapons } = useWeapons({});
  const { mods: availableMods } = useMods({
    weapon_type: selectedWeapon?.weapon_type ?? undefined,
  });
  const { enemies } = useEnemies({});

  const excludeModIds = useMemo(
    () =>
      new Set(
        modSlots
          .filter((m): m is ModSummary => m !== null)
          .map((m) => m.id),
      ),
    [modSlots],
  );

  const handleSlotClick = useCallback((index: number) => {
    setPickerSlotIndex(index);
  }, []);

  const handleSlotClear = useCallback(
    (index: number) => {
      clearModSlot(index);
    },
    [clearModSlot],
  );

  const handleModSelect = useCallback(
    (mod: ModSummary) => {
      if (pickerSlotIndex !== null) {
        setModSlot(pickerSlotIndex, mod);
        setPickerSlotIndex(null);
      }
    },
    [pickerSlotIndex, setModSlot],
  );

  return (
    <PageContainer>
      <h1 className="mb-6 text-2xl font-bold text-[#e0e6ed]">
        Build Editor
      </h1>

      <div className="flex flex-col gap-6 lg:flex-row">
        {/* ── Left column ──────────────────────────────────────────── */}
        <div className="flex-1 space-y-4 lg:w-3/5">
          {/* Weapon selector */}
          <div>
            <label className="mb-1 block text-xs text-[#8899aa]">
              Weapon
            </label>
            <SearchableSelect<WeaponSummary>
              items={weapons}
              onSelect={(w) => setWeaponId(w.id)}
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
              selectedLabel={selectedWeapon?.name}
            />
          </div>

          {/* Weapon stats */}
          {selectedWeapon && <WeaponStatsPanel weapon={selectedWeapon} />}

          {/* Mod slots */}
          {selectedWeapon && (
            <div>
              <h2 className="mb-2 text-sm font-bold uppercase tracking-wider text-[#00bfff]">
                Mod Loadout
              </h2>
              <ModSlotGrid
                slots={modSlots}
                onSlotClick={handleSlotClick}
                onSlotClear={handleSlotClear}
              />
            </div>
          )}
        </div>

        {/* ── Right column ─────────────────────────────────────────── */}
        <div className="space-y-4 lg:w-2/5">
          {/* Enemy config */}
          <EnemyConfigPanel
            enemies={enemies}
            selectedEnemyId={enemyConfig.enemyId}
            level={enemyConfig.level}
            steelPath={enemyConfig.steelPath}
            dpsMode={dpsMode}
            onEnemyChange={setEnemyId}
            onLevelChange={setLevel}
            onSteelPathChange={setSteelPath}
            onDpsModeChange={setDpsMode}
          />

          {/* Score display */}
          <div className="rounded border border-[#2a3548] bg-[#131924] p-4 text-center">
            <p className="text-xs uppercase tracking-wider text-[#8899aa]">
              DPS Score
            </p>
            {previewLoading ? (
              <p className="mt-2 animate-pulse text-lg font-medium text-[#8899aa]">
                Calculating...
              </p>
            ) : preview ? (
              <p className="mt-1 text-3xl font-bold text-[#00bfff]">
                {formatDps(preview.score)}
              </p>
            ) : (
              <p className="mt-2 text-sm text-[#8899aa]">
                Select weapon &amp; enemy to preview
              </p>
            )}
          </div>

          {/* Damage breakdown */}
          {preview && (
            <DamageBreakdownCard breakdown={preview.breakdown} />
          )}

          {/* Step contributions */}
          {preview && (
            <StepContributionsChart
              contributions={preview.step_contributions}
            />
          )}
        </div>
      </div>

      {/* ── Mod picker overlay ──────────────────────────────────────── */}
      {pickerSlotIndex !== null && (
        <ModPicker
          mods={availableMods}
          onSelect={handleModSelect}
          excludeIds={excludeModIds}
          onClose={() => setPickerSlotIndex(null)}
        />
      )}
    </PageContainer>
  );
}
