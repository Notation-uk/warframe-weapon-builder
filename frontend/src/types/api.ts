import type { DPSMode, Faction, ModEffectType, WeaponType } from './enums';

// ── Weapons ──────────────────────────────────────────────────────────

export interface WeaponSummary {
  id: number;
  name: string;
  weapon_type: WeaponType;
  base_damage: Record<string, number>;
  total_damage: number;
  fire_rate: number;
  crit_chance: number;
  crit_multiplier: number;
  status_chance: number;
  aoe_radius: number;
  is_incarnon: boolean;
}

export interface WeaponDetail extends WeaponSummary {
  reload_time: number;
  magazine_size: number;
  multishot: number;
  description: string | null;
  wiki_url: string | null;
}

// ── Mods ─────────────────────────────────────────────────────────────

export interface ModEffect {
  effect_type: ModEffectType;
  value: number;
  damage_type: string | null;
}

export interface ModSummary {
  id: number;
  name: string;
  max_rank: number;
  polarity: string;
  tradeable: boolean;
  compatible_weapon_types: string[];
  effects: ModEffect[];
}

// ── Enemies ──────────────────────────────────────────────────────────

export interface HealthLayer {
  health_type: string;
  base_value: number;
}

export interface EnemySummary {
  id: number;
  name: string;
  faction: Faction;
  base_level: number;
  health_layers: HealthLayer[];
}

// ── Formula / Breakdown ──────────────────────────────────────────────

export interface DamageTable {
  values: Record<string, number>;
  total: number;
}

export interface FormulaBreakdown {
  base_damage: DamageTable;
  after_additive_mods: DamageTable;
  additive_multiplier: number;
  after_multishot: DamageTable;
  multishot_multiplier: number;
  after_elementals: DamageTable;
  after_faction: DamageTable;
  faction_multiplier: number;
  after_crits: DamageTable;
  avg_crit_multiplier: number;
  after_resistances: DamageTable;
  final_dps: number;
}

export interface StepContributions {
  base_damage: number;
  additive_mods_multiplier: number;
  multishot_multiplier: number;
  elemental_damage_added: number;
  faction_multiplier: number;
  avg_crit_multiplier: number;
  final_dps: number;
}

// ── Build results ────────────────────────────────────────────────────

export interface BuildMod {
  id: number;
  name: string;
  effects: ModEffect[];
}

export interface ScoredBuild {
  rank: number;
  mods: BuildMod[];
  score: number;
  breakdown: FormulaBreakdown;
  step_contributions: StepContributions;
}

// ── Requests ─────────────────────────────────────────────────────────

export interface EnemyConfigRequest {
  enemy_id: number;
  level?: number;
  steel_path?: boolean;
}

export interface OptimiseRequest {
  weapon_id: number;
  mod_ids?: number[];
  enemy_config: EnemyConfigRequest;
  dps_mode?: DPSMode;
  target_faction?: Faction;
  beam_width?: number;
  top_n?: number;
}

export interface PreviewRequest {
  weapon_id: number;
  mod_ids: number[];
  enemy_config: EnemyConfigRequest;
  dps_mode?: DPSMode;
}

// ── Responses ────────────────────────────────────────────────────────

export interface OptimiseResponse {
  weapon_name: string;
  enemy_name: string;
  dps_mode: DPSMode;
  builds: ScoredBuild[];
  pruned_mod_count: number;
  total_candidates_evaluated: number;
}

export interface PreviewResponse {
  weapon_name: string;
  enemy_name: string;
  dps_mode: DPSMode;
  mods: BuildMod[];
  score: number;
  breakdown: FormulaBreakdown;
  step_contributions: StepContributions;
}
