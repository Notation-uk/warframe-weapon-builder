// ── Weapon type ──────────────────────────────────────────────────────
export type WeaponType = 'Primary' | 'Secondary' | 'Melee';

export const WEAPON_TYPE_LIST: WeaponType[] = [
  'Primary',
  'Secondary',
  'Melee',
];

// ── DPS mode ─────────────────────────────────────────────────────────
export type DPSMode = 'single_shot_max' | 'aoe_clear' | 'average_ttk';

export const DPS_MODE_LABELS: Record<DPSMode, string> = {
  single_shot_max: 'Single Shot (Max)',
  aoe_clear: 'AoE Clear',
  average_ttk: 'Average TTK',
};

// ── Faction ──────────────────────────────────────────────────────────
export type Faction =
  | 'Grineer'
  | 'Corpus'
  | 'Infested'
  | 'Corrupted'
  | 'Narmer'
  | 'Murmur'
  | 'Sentient';

export const FACTION_LIST: Faction[] = [
  'Grineer',
  'Corpus',
  'Infested',
  'Corrupted',
  'Narmer',
  'Murmur',
  'Sentient',
];

// ── Mod effect type ──────────────────────────────────────────────────
export type ModEffectType =
  | 'additive_damage'
  | 'multishot'
  | 'elemental'
  | 'faction'
  | 'crit_chance'
  | 'crit_multiplier'
  | 'status_chance'
  | 'fire_rate'
  | 'other';

export const EFFECT_TYPE_LABELS: Record<ModEffectType, string> = {
  additive_damage: 'Base Damage',
  multishot: 'Multishot',
  elemental: 'Elemental',
  faction: 'Faction',
  crit_chance: 'Critical Chance',
  crit_multiplier: 'Critical Multiplier',
  status_chance: 'Status Chance',
  fire_rate: 'Fire Rate',
  other: 'Other',
};

// ── Damage type names (all 14 physical/elemental + Void + Tau) ──────
export type DamageTypeName =
  | 'Impact'
  | 'Puncture'
  | 'Slash'
  | 'Heat'
  | 'Cold'
  | 'Electricity'
  | 'Toxin'
  | 'Blast'
  | 'Radiation'
  | 'Gas'
  | 'Magnetic'
  | 'Viral'
  | 'Corrosive'
  | 'Void'
  | 'Tau'
  | 'True';
