/**
 * Extracts weapon and mod data from the warframe-items npm package
 * and writes it to JSON files for the Python seed script to consume.
 *
 * Usage: node backend/data/extract_warframe_items.mjs
 * Output: backend/data/extracted_weapons.json, backend/data/extracted_mods.json
 */

import Items from 'warframe-items';
import { writeFileSync } from 'fs';
import { resolve, dirname } from 'path';
import { fileURLToPath } from 'url';

const __dirname = dirname(fileURLToPath(import.meta.url));

// ---------------------------------------------------------------------------
// Weapons
// ---------------------------------------------------------------------------

const allItems = new Items({ category: ['Primary', 'Secondary', 'Melee'] });

const weapons = [];

for (const item of allItems) {
  // Skip non-weapon items and components
  if (!item.damagePerShot && !item.damage) continue;
  if (item.name && item.name.includes(' Prime Blueprint')) continue;
  if (item.name && item.name.includes(' Barrel')) continue;
  if (item.name && item.name.includes(' Receiver')) continue;
  if (item.name && item.name.includes(' Stock')) continue;
  if (item.name && item.name.includes(' String')) continue;
  if (item.name && item.name.includes(' Grip')) continue;
  if (item.name && item.name.includes(' Blade')) continue;
  if (item.name && item.name.includes(' Hilt')) continue;
  if (item.name && item.name.includes(' Head')) continue;
  if (item.name && item.name.includes(' Handle')) continue;
  if (item.name && item.name.includes(' Lower Limb')) continue;
  if (item.name && item.name.includes(' Upper Limb')) continue;
  if (item.name && item.name.includes(' Neuroptics')) continue;
  if (item.name && item.name.includes(' Chassis')) continue;
  if (item.name && item.name.includes(' Systems')) continue;
  if (item.name && item.name.includes(' Cerebrum')) continue;
  if (item.name && item.name.includes(' Carapace')) continue;

  const weaponType = item.category || item.productCategory;
  if (!['Primary', 'Secondary', 'Melee'].includes(weaponType)) continue;

  // Parse damage per shot into a damage type map
  const baseDamage = {};
  if (item.damagePerShot) {
    // damagePerShot is an array: [impact, puncture, slash, heat, cold, elec, toxin, blast, rad, gas, mag, viral, corr, void]
    const typeNames = [
      'Impact', 'Puncture', 'Slash', 'Heat', 'Cold', 'Electricity', 'Toxin',
      'Blast', 'Radiation', 'Gas', 'Magnetic', 'Viral', 'Corrosive', 'Void'
    ];
    for (let i = 0; i < item.damagePerShot.length && i < typeNames.length; i++) {
      if (item.damagePerShot[i] > 0) {
        baseDamage[typeNames[i]] = item.damagePerShot[i];
      }
    }
  }

  // Skip items with no damage
  if (Object.keys(baseDamage).length === 0) continue;

  weapons.push({
    name: item.name,
    weapon_type: weaponType,
    weapon_subtype: weaponType === 'Primary' ? (item.type || null) : null,
    base_damage: baseDamage,
    fire_rate: item.fireRate || 1.0,
    reload_time: item.reloadTime || 0,
    magazine_size: item.magazineSize || 1,
    crit_chance: item.criticalChance || 0,
    crit_multiplier: item.criticalMultiplier || 1.0,
    status_chance: item.procChance || item.statusChance || 0,
    aoe_radius: 0, // warframe-items doesn't reliably expose this
    is_incarnon: false,
    multishot: item.multishot || 1.0,
    description: item.description || null,
    wiki_url: item.wikiaUrl || null,
    total_damage: item.totalDamage || Object.values(baseDamage).reduce((a, b) => a + b, 0),
  });
}

// Sort by name for consistent output
weapons.sort((a, b) => a.name.localeCompare(b.name));

writeFileSync(
  resolve(__dirname, 'extracted_weapons.json'),
  JSON.stringify(weapons, null, 2),
);
console.log(`Extracted ${weapons.length} weapons`);


// ---------------------------------------------------------------------------
// Mods
// ---------------------------------------------------------------------------

// Only extract mods that apply to player weapons
const VALID_MOD_TYPES = new Set([
  'Primary Mod', 'Secondary Mod', 'Melee Mod', 'Shotgun Mod', 'Mod Set Mod',
]);

const modItems = new Items({ category: ['Mods'] });

// Map <DT_*_COLOR> tags in stat strings to our DamageType names.
const ELEMENTAL_TAG_MAP = {
  // Physical
  DT_IMPACT_COLOR:      'Impact',
  DT_PUNCTURE_COLOR:    'Puncture',
  DT_SLASH_COLOR:       'Slash',
  // Primary elements
  DT_FIRE_COLOR:        'Heat',
  DT_FREEZE_COLOR:      'Cold',
  DT_ELECTRICITY_COLOR: 'Electricity',
  DT_POISON_COLOR:      'Toxin',
  // Combined elements
  DT_EXPLOSION_COLOR:   'Blast',
  DT_RADIATION_COLOR:   'Radiation',
  DT_GAS_COLOR:         'Gas',
  DT_MAGNETIC_COLOR:    'Magnetic',
  DT_VIRAL_COLOR:       'Viral',
  DT_CORROSIVE_COLOR:   'Corrosive',
};

/**
 * Parse a single stat string from levelStats into a structured effect object.
 * Returns null for any pattern we don't recognise (conditional effects, reload
 * speed, punch-through, etc.) — those are silently skipped.
 *
 * Handled patterns (at max rank):
 *   "+X% Damage"               → additive_damage
 *   "+X% Multishot"            → multishot
 *   "+X% Critical Chance ..."  → crit_chance
 *   "+X% Critical Damage"      → crit_multiplier
 *   "+X% Status Chance"        → status_chance
 *   "+X% Status Damage"        → status_damage
 *   "+X% Fire Rate ..."        → fire_rate
 *   "+X% <DT_*_COLOR>Element"  → elemental
 *   "x1.X Damage to Faction"   → faction  (value = multiplier − 1)
 *   "On [Melee] Kill:\n+X% Stat for Ys. Stacks up to Nx." → same effect at full stacks (X × N)
 *   Negative values on the above → preserved (e.g. Heavy Caliber −15% Damage)
 *
 * Intentionally skipped on-kill bonuses (require separate modelling):
 *   "Direct Damage per Status Type" (Galvanized Aptitude/Shot/Savvy) — not per-status multiplier
 *   Headshot-triggered effects (Galvanized Scope/Crosshairs)
 */
function parseStatString(stat) {
  // Elemental: "+X% <DT_FIRE_COLOR>Heat"
  const elemMatch = stat.match(/^([+-]?\d+(?:\.\d+)?)% <(\w+)>(\w+)$/);
  if (elemMatch) {
    const damageType = ELEMENTAL_TAG_MAP[elemMatch[2]];
    if (!damageType) return null;
    return {
      effect_type: 'elemental',
      value: round4(parseFloat(elemMatch[1]) / 100),
      damage_type: damageType,
    };
  }

  // Faction: "x1.3 Damage to Grineer"
  const factionMatch = stat.match(/^x(\d+(?:\.\d+)?) Damage to \w+$/);
  if (factionMatch) {
    return {
      effect_type: 'faction',
      value: round4(parseFloat(factionMatch[1]) - 1.0),
      damage_type: null,
    };
  }

  // On-kill stack bonus: "On Kill:\n+X% Stat for Ys. Stacks up to Nx."
  // Assumes max stacks (typical in sustained Warframe gameplay).
  // Skips headshot-dependent and "Direct Damage per Status Type" bonuses.
  const stackMatch = stat.match(/^On (?:Melee )?Kill:\\n\+(\d+(?:\.\d+)?)% (.+?) for \d+s\. Stacks up to (\d+)x\.$/);
  if (stackMatch) {
    const totalValue = round4((parseFloat(stackMatch[1]) / 100) * parseInt(stackMatch[3]));
    const label = stackMatch[2].trim();
    if (label === 'Multishot')               return { effect_type: 'multishot',      value: totalValue, damage_type: null };
    if (label === 'Status Chance')           return { effect_type: 'status_chance',  value: totalValue, damage_type: null };
    if (label === 'Status Damage')           return { effect_type: 'status_damage',  value: totalValue, damage_type: null };
    if (label.startsWith('Critical Chance')) return { effect_type: 'crit_chance',    value: totalValue, damage_type: null };
    if (label === 'Critical Damage')         return { effect_type: 'crit_multiplier', value: totalValue, damage_type: null };
    if (label.startsWith('Fire Rate'))       return { effect_type: 'fire_rate',       value: totalValue, damage_type: null };
    return null;
  }

  // Simple percentage: "+X% StatName [optional suffix]"
  const pctMatch = stat.match(/^([+-]?\d+(?:\.\d+)?)% (.+)$/);
  if (pctMatch) {
    const value = round4(parseFloat(pctMatch[1]) / 100);
    const label = pctMatch[2].trim();

    if (label === 'Damage' || label === 'Melee Damage') return { effect_type: 'additive_damage', value, damage_type: null };
    if (label === 'Multishot')                      return { effect_type: 'multishot',        value, damage_type: null };
    if (label.startsWith('Critical Chance'))        return { effect_type: 'crit_chance',      value, damage_type: null };
    if (label === 'Critical Damage')                return { effect_type: 'crit_multiplier',   value, damage_type: null };
    if (label === 'Status Chance')                  return { effect_type: 'status_chance',     value, damage_type: null };
    if (label === 'Status Damage')                  return { effect_type: 'status_damage',     value, damage_type: null };
    if (label.startsWith('Fire Rate'))              return { effect_type: 'fire_rate',         value, damage_type: null };
    if (label === 'Attack Speed')                   return { effect_type: 'fire_rate',         value, damage_type: null };
    if (label === 'Status Duration')                return { effect_type: 'status_duration',   value, damage_type: null };
    if (label.startsWith('Melee Damage per Status')) return { effect_type: 'condition_overload', value, damage_type: null };
    // Everything else (Reload Speed, Accuracy, Punch Through, Magazine, etc.) → skip
    return null;
  }

  return null;
}

function round4(n) {
  return Math.round(n * 10000) / 10000;
}

function parseEffectsAndRaw(levelStats) {
  if (!levelStats || levelStats.length === 0) return { effects: [], raw_stats: [] };
  const maxStats = levelStats[levelStats.length - 1].stats || [];
  const effects = [];
  for (const stat of maxStats) {
    const effect = parseStatString(stat);
    if (effect) effects.push(effect);
  }
  return { effects, raw_stats: maxStats };
}

// Known generic category/subtype names — NOT specific weapon names
const GENERIC_COMPAT_NAMES = new Set([
  'RIFLE', 'SHOTGUN', 'SNIPER', 'BOW', 'LAUNCHER',
  'PISTOL', 'DUAL', 'THROWN', 'SECONDARY', 'PRIMARY',
  'MELEE', 'ANY', 'AURA', 'MOD',
  'COMPANION', 'ROBOTIC', 'BEAST', 'PREDASITE', 'VULPAPHYLA',
  'RIFLE (NO AOE)', 'PISTOL (NO AOE)', 'ASSAULT RIFLE',
  'ASSAULT SAW', 'BLADE AND WHIP', 'CLAWS', 'DAGGERS',
  'DUAL CLEAVERS', 'DUAL DAGGERS', 'DUAL NIKANAS', 'DUAL SWORDS',
  'FISTS', 'GLAIVES', 'GUNBLADE', 'HAMMERS', 'HEAVY BLADE',
  'HEAVY SCYTHE', 'MACHETES', 'NIKANAS', 'NUNCHAKU', 'POLEARMS',
  'RAPIERS', 'SCYTHES', 'SPARRING', 'STAVES', 'SWORD AND SHIELD',
  'SWORDS', 'THROWN MELEE', 'TONFAS', 'TWO-HANDED NIKANA',
  'WARFANS', 'WHIPS', 'KAVAT CLAWS', 'KUBROW CLAWS', 'HELMINTH CLAWS',
]);

function getCompatInfo(compatName) {
  if (!compatName) return { types: [], weapon_subtype: null, is_weapon_specific: false };
  const c = compatName.toUpperCase();
  const types = [];
  if (['RIFLE', 'SHOTGUN', 'SNIPER', 'BOW', 'LAUNCHER'].some(t => c.includes(t))) types.push('Primary');
  if (['PISTOL', 'DUAL', 'THROWN', 'SECONDARY'].some(t => c.includes(t)))         types.push('Secondary');
  if (['MELEE', 'SWORD', 'POLEARM', 'HEAVY', 'NIKANA', 'STAFF', 'NUNCHAKU',
       'WHIP', 'DAGGER', 'HAMMER', 'SPARRING', 'SCYTHE', 'CLAWS'].some(t => c.includes(t))) types.push('Melee');

  // Determine weapon subtype (only for Primary mods — Rifle vs Shotgun distinction)
  let weapon_subtype = null;
  if (c === 'RIFLE' || c === 'RIFLE (NO AOE)' || c === 'ASSAULT RIFLE') weapon_subtype = 'Rifle';
  else if (c === 'SHOTGUN') weapon_subtype = 'Shotgun';
  else if (c === 'SNIPER') weapon_subtype = 'Sniper';
  else if (c === 'BOW') weapon_subtype = 'Bow';

  // Is this a specific weapon name (not a generic category)?
  const is_weapon_specific = !GENERIC_COMPAT_NAMES.has(c);

  return { types, weapon_subtype, is_weapon_specific };
}

// Deduplicate: same mod name can appear multiple times (Flawed, standard, Primed
// variants all share a name in warframe-items). Keep the highest fusionLimit
// version — that is always the standard or Primed copy, not the Flawed one.
const modsByName = new Map();
for (const item of modItems) {
  if (!item.name) continue;
  if (item.isAugment) continue;
  if (!VALID_MOD_TYPES.has(item.type)) continue;
  const existing = modsByName.get(item.name);
  if (!existing || (item.fusionLimit || 0) > (existing.fusionLimit || 0)) {
    modsByName.set(item.name, item);
  }
}

const mods = [];
for (const item of modsByName.values()) {
  // Skip non-weapon mods (Companion, Warframe, Archwing, etc.)
  if (!VALID_MOD_TYPES.has(item.type)) continue;

  const { effects, raw_stats } = parseEffectsAndRaw(item.levelStats);
  const { types: compatible_weapon_types, weapon_subtype, is_weapon_specific } = getCompatInfo(item.compatName);
  mods.push({
    name: item.name,
    max_rank: item.fusionLimit || 5,
    polarity: item.polarity || '',
    tradeable: item.tradable !== false,
    compatible_weapon_types,
    weapon_subtype,
    is_weapon_specific,
    effects,
    raw_stats,
    source: 'extracted',
    description: item.description || null,
    wiki_url: item.wikiaUrl || null,
  });
}

mods.sort((a, b) => a.name.localeCompare(b.name));

writeFileSync(
  resolve(__dirname, 'extracted_mods.json'),
  JSON.stringify(mods, null, 2),
);
console.log(`Extracted ${mods.length} mods`);
