import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { getWeapon } from '../api/weapons';
import { usePreview } from '../hooks/usePreview';
import type {
  BuildMod,
  ModSummary,
  PreviewResponse,
  WeaponDetail,
} from '../types/api';
import type { DPSMode } from '../types/enums';

// ── State shape ─────────────────────────────────────────────────────

interface EnemyConfig {
  enemyId: number | null;
  level: number;
  steelPath: boolean;
}

interface BuildState {
  selectedWeaponId: number | null;
  selectedWeapon: WeaponDetail | null;
  modSlots: (ModSummary | null)[];
  enemyConfig: EnemyConfig;
  dpsMode: DPSMode;
}

// ── Context value ───────────────────────────────────────────────────

interface BuildContextValue extends BuildState {
  // Preview
  preview: PreviewResponse | null;
  previewLoading: boolean;

  // Setters
  setWeaponId: (id: number) => void;
  setModSlot: (index: number, mod: ModSummary) => void;
  clearModSlot: (index: number) => void;
  setEnemyId: (id: number) => void;
  setLevel: (level: number) => void;
  setSteelPath: (sp: boolean) => void;
  setDpsMode: (mode: DPSMode) => void;
  loadBuild: (mods: BuildMod[]) => void;
}

const BuildContext = createContext<BuildContextValue | null>(null);

// ── Provider ────────────────────────────────────────────────────────

const EMPTY_SLOTS: (ModSummary | null)[] = Array.from(
  { length: 8 },
  () => null,
);

export function BuildProvider({ children }: { children: ReactNode }) {
  const [selectedWeaponId, setSelectedWeaponId] = useState<number | null>(null);
  const [selectedWeapon, setSelectedWeapon] = useState<WeaponDetail | null>(
    null,
  );
  const [modSlots, setModSlots] =
    useState<(ModSummary | null)[]>(EMPTY_SLOTS);
  const [enemyConfig, setEnemyConfig] = useState<EnemyConfig>({
    enemyId: null,
    level: 100,
    steelPath: false,
  });
  const [dpsMode, setDpsMode] = useState<DPSMode>('average_ttk');

  // Fetch WeaponDetail when selectedWeaponId changes
  useEffect(() => {
    if (selectedWeaponId === null) {
      setSelectedWeapon(null);
      return;
    }

    let stale = false;

    getWeapon(selectedWeaponId)
      .then((detail) => {
        if (!stale) setSelectedWeapon(detail);
      })
      .catch(() => {
        if (!stale) setSelectedWeapon(null);
      });

    return () => {
      stale = true;
    };
  }, [selectedWeaponId]);

  // Build the mod ID array for the preview hook
  const modIds = useMemo(
    () =>
      modSlots
        .filter((m): m is ModSummary => m !== null)
        .map((m) => m.id),
    [modSlots],
  );

  // Build enemy config for the preview hook (null if no enemy selected)
  const previewEnemyConfig = useMemo(() => {
    if (enemyConfig.enemyId === null) return null;
    return {
      enemy_id: enemyConfig.enemyId,
      level: enemyConfig.level,
      steel_path: enemyConfig.steelPath,
    };
  }, [enemyConfig]);

  const { preview, loading: previewLoading } = usePreview({
    weaponId: selectedWeaponId,
    modIds,
    enemyConfig: previewEnemyConfig,
    dpsMode,
  });

  // ── Setters ─────────────────────────────────────────────────────

  const setWeaponId = useCallback((id: number) => {
    setSelectedWeaponId(id);
    setModSlots(EMPTY_SLOTS);
  }, []);

  const setModSlot = useCallback((index: number, mod: ModSummary) => {
    setModSlots((prev) => {
      const next = [...prev];
      next[index] = mod;
      return next;
    });
  }, []);

  const clearModSlot = useCallback((index: number) => {
    setModSlots((prev) => {
      const next = [...prev];
      next[index] = null;
      return next;
    });
  }, []);

  const setEnemyId = useCallback((id: number) => {
    setEnemyConfig((prev) => ({ ...prev, enemyId: id }));
  }, []);

  const setLevel = useCallback((level: number) => {
    setEnemyConfig((prev) => ({ ...prev, level }));
  }, []);

  const setSteelPath = useCallback((sp: boolean) => {
    setEnemyConfig((prev) => ({ ...prev, steelPath: sp }));
  }, []);

  const loadBuild = useCallback((mods: BuildMod[]) => {
    // Map BuildMod[] into ModSummary-compatible objects for the slots.
    // BuildMod has { id, name, effects } which is a subset of ModSummary.
    // We fill defaults for the missing fields.
    const filled: (ModSummary | null)[] = Array.from(
      { length: 8 },
      (_, i) => {
        const bm = mods[i];
        if (!bm) return null;
        return {
          id: bm.id,
          name: bm.name,
          effects: bm.effects,
          max_rank: 0,
          polarity: '',
          tradeable: false,
          compatible_weapon_types: [],
        } satisfies ModSummary;
      },
    );
    setModSlots(filled);
  }, []);

  // ── Context value ───────────────────────────────────────────────

  const value = useMemo<BuildContextValue>(
    () => ({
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
    }),
    [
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
    ],
  );

  return (
    <BuildContext.Provider value={value}>{children}</BuildContext.Provider>
  );
}

// ── Hook ────────────────────────────────────────────────────────────

export function useBuild(): BuildContextValue {
  const ctx = useContext(BuildContext);
  if (!ctx) {
    throw new Error('useBuild must be used within a BuildProvider');
  }
  return ctx;
}
