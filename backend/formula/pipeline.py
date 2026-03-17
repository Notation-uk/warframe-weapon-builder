"""
Warframe damage formula pipeline.

Each step is a pure function with clear inputs and outputs.
The pipeline processes damage through a series of multiplier buckets:

    base_damage → additive_mods → multishot → elementals → faction → crits → resistances → DPS

Sources:
    - General formula: https://warframe.fandom.com/wiki/Damage
    - Crit tiers:      https://warframe.fandom.com/wiki/Critical_Hit
    - Armour DR:       https://warframe.fandom.com/wiki/Armor
    - DPS formula:     https://warframe.fandom.com/wiki/Sustained_DPS
"""

from __future__ import annotations

import math
from typing import Optional

from .types import (
    DamageTable,
    DamageType,
    Enemy,
    EnemyConfig,
    EnemyHealthLayer,
    Faction,
    FormulaBreakdown,
    HealthClass,
    HealthType,
    HEALTH_TYPE_CLASS,
    Mod,
    ModEffectType,
    PHYSICAL_TYPES,
    PRIMARY_ELEMENTS,
    Weapon,
    WeaponType,
)

# Proc tick constants  (ticks × fraction_per_tick = total multiplier)
_SLASH_PROC_TICKS = 6          # 6 ticks over 6 seconds
_SLASH_PROC_FRACTION = 0.35    # each tick = 35% of hit's Slash damage
_SLASH_PROC_TOTAL = _SLASH_PROC_TICKS * _SLASH_PROC_FRACTION  # = 2.1×

_HEAT_PROC_TICKS = 6           # 6 ticks over 6 seconds
_HEAT_PROC_FRACTION = 0.50     # each tick = 50% of hit's Heat damage
_HEAT_PROC_TOTAL = _HEAT_PROC_TICKS * _HEAT_PROC_FRACTION    # = 3.0×

# Viral multiplier at 10 stacks (steady-state assumption)
_VIRAL_MULTIPLIER_MAX_STACKS = 3.25
from .elemental_combination import combine_elements
from .resistance_tables import get_damage_modifier


# ===========================================================================
# Step 1: Base damage
# ===========================================================================

def apply_base_damage(weapon: Weapon) -> DamageTable:
    """
    Extract the weapon's raw damage values split by damage type.

    This is the starting point of the pipeline — just the weapon's innate
    damage profile with no mods applied.
    """
    return weapon.base_damage


# ===========================================================================
# Step 2: Additive damage mods
# ===========================================================================

def apply_additive_damage_mods(base: DamageTable, mods: list[Mod]) -> tuple[DamageTable, float]:
    """
    Mods like Serration (+165% damage) and Hornet Strike are additive
    within their bucket. Sum their percentages, apply as a single multiplier.

    Formula: base × (1 + total_additive_percent)

    Source: https://warframe.fandom.com/wiki/Damage#Base_Damage_Mods
    """
    total_percent = 0.0
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.ADDITIVE_DAMAGE:
                total_percent += effect.value

    multiplier = 1.0 + total_percent
    return base.scale(multiplier), multiplier


# ===========================================================================
# Step 3: Multishot
# ===========================================================================

def apply_multishot(damage: DamageTable, weapon: Weapon, mods: list[Mod]) -> tuple[DamageTable, float]:
    """
    Multishot is a separate multiplier bucket.

    Multishot mods (Split Chamber, Barrel Diffusion) add to the weapon's
    base multishot. The effective multishot is used as a straight multiplier
    on expected damage (fractional projectiles = probability).

    Formula: damage × total_multishot
    Where total_multishot = weapon.multishot × (1 + sum_of_multishot_mod_values)

    Source: https://warframe.fandom.com/wiki/Multishot
    """
    total_multishot_bonus = 0.0
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.MULTISHOT:
                total_multishot_bonus += effect.value

    effective_multishot = weapon.multishot * (1.0 + total_multishot_bonus)
    return damage.scale(effective_multishot), effective_multishot


# ===========================================================================
# Step 4: Elemental mods
# ===========================================================================

def apply_elemental_mods(
    damage: DamageTable,
    weapon: Weapon,
    mods: list[Mod],
) -> DamageTable:
    """
    Add elemental damage from mods and combine elements per Warframe's rules.

    Elemental mods add damage as a percentage of the weapon's TOTAL BASE DAMAGE
    (before other mods). The added elemental damage is then combined per the
    elemental combination rules (mod slot order matters).

    Important: The base_total used for calculating elemental bonus is the
    total damage AFTER additive mods and multishot have been applied,
    but the elemental percentage itself is based on the modded base.
    Actually — elemental mods multiply off the modded base damage total
    (after Serration etc. but the percentage is from the modded base).

    Correction: Elemental damage is calculated as:
        elemental_bonus = modded_base_total × elemental_mod_percent

    Where modded_base_total is the total after additive damage mods.
    The elemental damage is then ADDED to the existing damage table.

    Source: https://warframe.fandom.com/wiki/Damage#Elemental_Damage
    """
    # Gather elemental mod entries in slot order.
    # Physical-type mods (Impact/Puncture/Slash) are separated out — they scale
    # off the weapon's existing damage of that type only, not the total.
    # True elemental mods (Heat/Cold/Electricity/Toxin and their combos) scale
    # off the total damage and pass through the combination engine.
    physical_mods: list[tuple[DamageType, float]] = []
    elemental_mods: list[tuple[DamageType, float]] = []
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.ELEMENTAL and effect.damage_type is not None:
                if effect.damage_type in PHYSICAL_TYPES:
                    physical_mods.append((effect.damage_type, effect.value))
                else:
                    elemental_mods.append((effect.damage_type, effect.value))

    if not physical_mods and not elemental_mods:
        return damage

    result = damage

    # Physical damage mods: add value × existing_damage_of_that_type.
    # Contributes 0 if the weapon has no base damage of that type.
    for dt, mult in physical_mods:
        existing = damage.values.get(dt, 0.0)
        if existing > 0.0:
            result = result.with_type(dt, existing * mult)

    # Elemental mods: pass through the combination engine (scale off total).
    if elemental_mods:
        base_total = damage.total
        innate_elements = list(weapon.base_damage.values.keys())
        combined = combine_elements(innate_elements, elemental_mods, base_total)
        for dt, bonus_dmg in combined:
            result = result.with_type(dt, bonus_dmg)

    return result


# ===========================================================================
# Step 5: Condition Overload (melee only)
# ===========================================================================

def apply_condition_overload(
    damage: DamageTable,
    weapon: Weapon,
    mods: list[Mod],
    damage_after_elementals: DamageTable,
) -> tuple[DamageTable, float]:
    """
    Condition Overload: each unique status type active on the target adds a
    multiplicative +X% to melee damage. With N unique statuses and value X:
        multiplier = (1 + X)^N

    Only applies to melee weapons. Unique status count is estimated from the
    number of distinct damage types in damage_after_elementals — the set of
    proc types this weapon can realistically maintain.
    """
    if weapon.weapon_type != WeaponType.MELEE:
        return damage, 1.0

    total_co = sum(
        e.value for mod in mods for e in mod.effects
        if e.effect_type == ModEffectType.CONDITION_OVERLOAD
    )
    if total_co <= 0.0:
        return damage, 1.0

    unique_statuses = len(damage_after_elementals.values)
    if unique_statuses == 0:
        return damage, 1.0

    co_multiplier = (1.0 + total_co) ** unique_statuses
    return damage.scale(co_multiplier), co_multiplier


# ===========================================================================
# Step 6: Faction mod
# ===========================================================================

def apply_faction_mod(damage: DamageTable, mods: list[Mod]) -> tuple[DamageTable, float]:
    """
    Faction damage mods (Bane of Grineer, etc.) apply AFTER all other
    damage buckets, meaning they multiply the already-combined total.

    This is the "double dip" behaviour: faction mods effectively multiply
    BOTH the direct hit damage AND any status proc damage that derives
    from the modded damage value. The faction mod is NOT additive with
    any other bucket — it is its own final multiplier.

    Formula: damage × (1 + faction_mod_percent)

    IMPORTANT — Double dip explanation:
    Because faction mods apply as a separate final multiplier AFTER all
    elemental and base damage calculations are complete, they benefit from
    every prior multiplier in the pipeline. This makes them disproportionately
    strong compared to their listed percentage. A +30% Bane mod can be worth
    more effective DPS than a +90% elemental mod in many configurations.

    Source: https://warframe.fandom.com/wiki/Damage#Faction_Damage_Mods
    Confirmed by TheKengineer: "Damage 101" series
    https://www.youtube.com/watch?v=k3EvlJDhKds (timestamp ~8:20)
    """
    faction_percent = 0.0
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.FACTION:
                faction_percent += effect.value

    if faction_percent == 0.0:
        return damage, 1.0

    multiplier = 1.0 + faction_percent
    return damage.scale(multiplier), multiplier


# ===========================================================================
# Step 6: Critical hits
# ===========================================================================

def compute_avg_crit_multiplier(
    base_crit_chance: float,
    base_crit_multiplier: float,
    mods: list[Mod],
) -> float:
    """
    Compute the expected (average) critical multiplier.

    Warframe supports multiple crit tiers:
      - Yellow crit: crit_chance in [0, 1)   → multiplier = crit_multiplier
      - Orange crit: crit_chance in [1, 2)   → multiplier = 2 × crit_multiplier - 1
        (i.e., the bonus portion of the crit multiplier is doubled)
      - Red crit:    crit_chance >= 2         → multiplier = 3 × crit_multiplier - 2
        (the bonus portion tripled)

    Formula for expected damage multiplier:
        For crit_chance <= 1.0:
            avg = (1 - cc) × 1.0 + cc × cm
        For crit_chance <= 2.0:
            avg = (2.0 - cc) × cm + (cc - 1.0) × (2 × cm - 1)
            (guaranteed at least yellow; chance of orange)
        For crit_chance <= 3.0:
            avg = (3.0 - cc) × (2 × cm - 1) + (cc - 2.0) × (3 × cm - 2)
            (guaranteed at least orange; chance of red)

    General tier formula (for any crit_chance):
        tier = floor(crit_chance)
        fractional = crit_chance - tier
        lower_mult = 1 + tier × (cm - 1)
        upper_mult = 1 + (tier + 1) × (cm - 1)
        avg = (1 - fractional) × lower_mult + fractional × upper_mult

    Source: https://warframe.fandom.com/wiki/Critical_Hit
    """
    # Sum crit mods.
    crit_chance_bonus = 0.0
    crit_mult_bonus = 0.0
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.CRIT_CHANCE:
                crit_chance_bonus += effect.value
            elif effect.effect_type == ModEffectType.CRIT_MULTIPLIER:
                crit_mult_bonus += effect.value

    total_cc = base_crit_chance * (1.0 + crit_chance_bonus)
    total_cm = base_crit_multiplier * (1.0 + crit_mult_bonus)

    if total_cc <= 0.0:
        return 1.0

    # General tier formula.
    tier = int(total_cc)  # floor
    fractional = total_cc - tier
    lower_mult = 1.0 + tier * (total_cm - 1.0)
    upper_mult = 1.0 + (tier + 1) * (total_cm - 1.0)
    avg_crit = (1.0 - fractional) * lower_mult + fractional * upper_mult

    return avg_crit


def apply_critical_path(
    damage: DamageTable,
    weapon: Weapon,
    mods: list[Mod],
) -> tuple[DamageTable, float]:
    """
    Apply expected crit multiplier to the damage table.

    This converts damage into "expected damage per shot" by averaging
    over the crit probability distribution.
    """
    avg_crit = compute_avg_crit_multiplier(
        weapon.crit_chance, weapon.crit_multiplier, mods,
    )
    return damage.scale(avg_crit), avg_crit


# ===========================================================================
# Step 7: Enemy resistances
# ===========================================================================

def _scale_enemy_value(base_value: float, base_level: int, current_level: int) -> float:
    """
    Scale an enemy's health/shield/armour from base level to current level.

    Warframe uses piecewise scaling that got reworked in multiple updates.
    Simplified scaling (post-rework):
        scaled = base_value × (1 + (current_level - base_level)^2 × 0.015)

    This is an approximation. The actual formula has breakpoints at levels
    where scaling rates change. For the optimiser's purposes this is
    sufficiently accurate for comparative ranking.

    Source: https://warframe.fandom.com/wiki/Enemy_Level_Scaling
    """
    if current_level <= base_level:
        return base_value
    level_diff = current_level - base_level
    return base_value * (1.0 + (level_diff ** 2) * 0.015)


def _scale_armour(base_armour: float, base_level: int, current_level: int,
                  steel_path: bool) -> float:
    """
    Scale armour with optional Steel Path multiplier.

    Steel Path multiplies base armour by 2.5 BEFORE level scaling.

    Source: https://warframe.fandom.com/wiki/Steel_Path
    """
    effective_base = base_armour * (2.5 if steel_path else 1.0)
    return _scale_enemy_value(effective_base, base_level, current_level)


def apply_enemy_resistances(
    damage: DamageTable,
    enemy_config: EnemyConfig,
) -> DamageTable:
    """
    Apply per-damage-type multipliers against the enemy's active health layer.

    Processing order: Shield → Armour → Health
    Each layer has its own damage type modifier table.

    Armour damage reduction formula:
        DR_multiplier = 300 / (300 + armour)
    This means effective_hp = hp × (1 + armour / 300)
    Or equivalently, incoming damage is multiplied by 300 / (300 + armour).

    Source: https://warframe.fandom.com/wiki/Armor
    """
    enemy = enemy_config.enemy
    level = enemy_config.level

    # Find the health layer to calculate against.
    # For single-shot/DPS, we apply modifiers of the outermost layer
    # (shield if present, otherwise health), with armour providing DR.
    health_layer: Optional[EnemyHealthLayer] = None
    armour_layer: Optional[EnemyHealthLayer] = None
    shield_layer: Optional[EnemyHealthLayer] = None

    for layer in enemy.health_layers:
        layer_class = HEALTH_TYPE_CLASS[layer.health_type]
        if layer_class == HealthClass.HEALTH:
            health_layer = layer
        elif layer_class == HealthClass.ARMOUR:
            armour_layer = layer
        elif layer_class == HealthClass.SHIELD:
            shield_layer = layer

    # Determine the "target" layer for damage type modifiers.
    # If shields are present and not stripped, they are the target.
    # Otherwise, the health layer is the target.
    # Armour provides DR on top of the health layer.
    target_layer = shield_layer if shield_layer and shield_layer.base_value > 0 else health_layer
    if target_layer is None:
        return damage  # No valid target, return unmodified.

    # Apply damage type modifiers for the target layer.
    modified_values: dict[DamageType, float] = {}
    for dt, dmg_val in damage.values.items():
        modifier = get_damage_modifier(target_layer.health_type, dt)
        # modifier is e.g. +0.75 (75% bonus) or -0.50 (50% reduction)
        modified_values[dt] = dmg_val * (1.0 + modifier)

    # If the target is health (not shields) and armour is present, apply armour DR.
    if target_layer is not shield_layer and armour_layer and armour_layer.base_value > 0:
        scaled_armour = _scale_armour(
            armour_layer.base_value,
            enemy.base_level,
            level,
            enemy_config.steel_path,
        )

        # Armour also has its own damage type modifier table.
        # The armour DR formula with damage type modifiers:
        #   DR = 1 - armour / (armour + 300)
        # But the armour's effective value is modified by the damage type
        # modifier against the armour type.
        #
        # Per the wiki: the damage type bonus/malus against armour
        # modifies the armour value used in the DR calculation:
        #   effective_armour = armour × (1 - armour_damage_modifier)
        # So +75% bonus against armour means armour is reduced by 75% for DR calc.
        #
        # Source: https://warframe.fandom.com/wiki/Armor#Damage_Calculation
        for dt in modified_values:
            armour_modifier = get_damage_modifier(armour_layer.health_type, dt)
            # armour_modifier > 0 means this damage type is GOOD against this armour
            # → reduces effective armour for DR calculation.
            effective_armour = scaled_armour * (1.0 - armour_modifier)
            effective_armour = max(0.0, effective_armour)
            dr_multiplier = 300.0 / (300.0 + effective_armour)
            modified_values[dt] = modified_values[dt] * dr_multiplier

    return DamageTable(modified_values)


# ===========================================================================
# Step 8: DPS computation
# ===========================================================================

def compute_dps(
    damage_per_shot: DamageTable,
    weapon: Weapon,
    mods: list[Mod],
) -> float:
    """
    Compute sustained DPS factoring in fire rate, reload, and magazine.

    Sustained DPS formula:
        total_dmg_per_mag = damage_per_shot × magazine_size
        time_per_mag = (magazine_size / fire_rate) + reload_time
        sustained_dps = total_dmg_per_mag / time_per_mag

    Fire rate mods are additive within their bucket.

    Source: https://warframe.fandom.com/wiki/Sustained_DPS
    """
    fire_rate_bonus = 0.0
    for mod in mods:
        for effect in mod.effects:
            if effect.effect_type == ModEffectType.FIRE_RATE:
                fire_rate_bonus += effect.value

    effective_fire_rate = weapon.fire_rate * (1.0 + fire_rate_bonus)
    effective_fire_rate = max(effective_fire_rate, 0.05)  # floor to avoid div by zero

    total_dmg_per_mag = damage_per_shot.total * weapon.magazine_size
    time_to_empty_mag = weapon.magazine_size / effective_fire_rate
    time_per_mag = time_to_empty_mag + weapon.reload_time

    if time_per_mag <= 0:
        return 0.0

    return total_dmg_per_mag / time_per_mag


# ===========================================================================
# Step 9: Status proc DPS
# ===========================================================================

def _dot_proc_raw(
    damage_type: DamageType,
    tick_total: float,
    effective_status: float,
    proc_base: DamageTable,
    damage_after_elementals: DamageTable,
    status_damage_mult: float,
    status_duration_mult: float,
) -> float:
    """
    Compute raw (pre-resistance) expected proc damage per trigger for one DoT type.

    Multishot cancels out (proof in compute_status_proc_dps docstring), so the
    formula reduces to a single trigger's expected contribution:

        raw = effective_status × type_fraction × type_on_trigger
              × tick_total × status_damage_mult × status_duration_mult
    """
    type_on_trigger = proc_base.values.get(damage_type, 0.0)
    if type_on_trigger <= 0.0 or effective_status <= 0.0:
        return 0.0
    total_after_elem = damage_after_elementals.total
    if total_after_elem <= 0.0:
        return 0.0
    type_fraction = damage_after_elementals.values.get(damage_type, 0.0) / total_after_elem
    return (
        effective_status * type_fraction * type_on_trigger
        * tick_total * status_damage_mult * status_duration_mult
    )


def compute_status_proc_dps(
    weapon: Weapon,
    mods: list[Mod],
    damage_after_elementals: DamageTable,
    damage_after_crits: DamageTable,
    enemy_config: Optional[EnemyConfig],
) -> tuple[float, float, float, float]:
    """
    Compute sustained DPS from status procs.

    Returns (slash_proc_dps, heat_proc_dps, viral_multiplier, effective_status_chance).

    --- Proc base damage (crit scaling) ---
    For melee weapons, crits scale proc damage (proc uses damage_after_crits).
    For ranged weapons, procs do not crit — proc uses damage_after_elementals.

    --- Slash procs ---
    True damage (bypasses armour DR and resistance modifiers entirely).
    35% per tick × 6 ticks = 2.1× the hit's Slash damage.

    Proof that multishot cancels:
        expected_procs_per_trigger = effective_status × multishot × slash_fraction
        slash_per_proc_instance    = slash_per_trigger / multishot
        proc_dmg_per_trigger       = procs × slash_per_proc × 2.1
                                   = effective_status × slash_frac × slash_per_trigger × 2.1

    Source: https://warframe.fandom.com/wiki/Slash#Status_Effect

    --- Heat procs ---
    NOT true damage — goes through the full resistance chain (armour DR + health modifier).
    50% per tick × 6 ticks = 3.0× the hit's Heat damage.
    Without enemy_config, returns unresisted proc DPS as an optimistic estimate.

    Source: https://warframe.fandom.com/wiki/Heat#Status_Effect

    --- Viral multiplier ---
    Viral (Cold + Toxin) procs amplify ALL damage to health by ×3.25 at 10 stacks
    (steady-state assumption for sustained DPS).
    Applies only when targeting a health layer — does NOT boost shield damage.

    Source: https://warframe.fandom.com/wiki/Viral#Status_Effect
    """
    # --- Effective status chance (after mods) ---
    status_bonus = sum(
        e.value for m in mods for e in m.effects
        if e.effect_type == ModEffectType.STATUS_CHANCE
    )
    effective_status = weapon.status_chance * (1.0 + status_bonus)

    # --- Effective fire rate (for sustained rate) ---
    fire_rate_bonus = sum(
        e.value for m in mods for e in m.effects
        if e.effect_type == ModEffectType.FIRE_RATE
    )
    effective_fire_rate = max(weapon.fire_rate * (1.0 + fire_rate_bonus), 0.05)

    # --- Sustained fire rate (accounts for reload cycle) ---
    sustained_rate = weapon.magazine_size / (
        weapon.magazine_size / effective_fire_rate + weapon.reload_time
    )

    # --- Status damage and duration multipliers ---
    # status_damage: multiplies damage per tick (Boreal's Contempt, Melee Elementalist, etc.)
    # status_duration: multiplies number of ticks (Lasting Sting, etc.)
    # Both are additive within their bucket, multiplicative with each other.
    status_damage_mult = 1.0 + sum(
        e.value for m in mods for e in m.effects
        if e.effect_type == ModEffectType.STATUS_DAMAGE
    )
    status_duration_mult = 1.0 + sum(
        e.value for m in mods for e in m.effects
        if e.effect_type == ModEffectType.STATUS_DURATION
    )

    # --- Proc base: crits scale melee procs but NOT ranged procs ---
    proc_base = (
        damage_after_crits
        if weapon.weapon_type == WeaponType.MELEE
        else damage_after_elementals
    )

    # --- Slash proc (true damage — no resistance step) ---
    slash_raw = _dot_proc_raw(
        DamageType.SLASH, _SLASH_PROC_TOTAL,
        effective_status, proc_base, damage_after_elementals,
        status_damage_mult, status_duration_mult,
    )
    slash_proc_dps = slash_raw * sustained_rate

    # --- Heat proc (goes through resistance chain) ---
    heat_raw = _dot_proc_raw(
        DamageType.HEAT, _HEAT_PROC_TOTAL,
        effective_status, proc_base, damage_after_elementals,
        status_damage_mult, status_duration_mult,
    )
    if heat_raw > 0.0:
        if enemy_config is not None:
            heat_table = DamageTable({DamageType.HEAT: heat_raw})
            heat_resisted = apply_enemy_resistances(heat_table, enemy_config)
            heat_proc_dps = heat_resisted.total * sustained_rate
        else:
            # No enemy config — return unresisted (optimistic) estimate
            heat_proc_dps = heat_raw * sustained_rate
    else:
        heat_proc_dps = 0.0

    # --- Viral multiplier ---
    viral_multiplier = 1.0
    has_viral = damage_after_elementals.values.get(DamageType.VIRAL, 0.0) > 0.0
    if has_viral and enemy_config is not None:
        has_active_shields = any(
            HEALTH_TYPE_CLASS[layer.health_type] == HealthClass.SHIELD
            and layer.base_value > 0.0
            for layer in enemy_config.enemy.health_layers
        )
        if not has_active_shields:
            viral_multiplier = _VIRAL_MULTIPLIER_MAX_STACKS

    return slash_proc_dps, heat_proc_dps, viral_multiplier, effective_status


# ===========================================================================
# Full pipeline runner
# ===========================================================================

def run_full_pipeline(
    weapon: Weapon,
    mods: list[Mod],
    enemy_config: Optional[EnemyConfig] = None,
) -> tuple[DamageTable, FormulaBreakdown]:
    """
    Run the complete damage pipeline and return both final damage and breakdown.

    Returns:
        (final_damage_table, breakdown) — breakdown has each step's output.
    """
    breakdown = FormulaBreakdown()

    # Step 1: Base damage
    base = apply_base_damage(weapon)
    breakdown.base_damage = base

    # Step 2: Additive damage mods
    after_additive, add_mult = apply_additive_damage_mods(base, mods)
    breakdown.after_additive_mods = after_additive
    breakdown.additive_multiplier = add_mult

    # Step 3: Multishot
    after_ms, ms_mult = apply_multishot(after_additive, weapon, mods)
    breakdown.after_multishot = after_ms
    breakdown.multishot_multiplier = ms_mult

    # Step 4: Elemental mods
    after_elem = apply_elemental_mods(after_ms, weapon, mods)
    breakdown.after_elementals = after_elem

    # Step 5: Condition Overload (melee only — own multiplicative bucket)
    after_co, co_mult = apply_condition_overload(after_elem, weapon, mods, after_elem)
    breakdown.condition_overload_multiplier = co_mult

    # Step 6: Faction mod
    after_faction, fac_mult = apply_faction_mod(after_co, mods)
    breakdown.after_faction = after_faction
    breakdown.faction_multiplier = fac_mult

    # Step 7: Critical path
    after_crit, crit_mult = apply_critical_path(after_faction, weapon, mods)
    breakdown.after_crits = after_crit
    breakdown.avg_crit_multiplier = crit_mult

    # Step 8: Enemy resistances (optional)
    if enemy_config:
        after_resist = apply_enemy_resistances(after_crit, enemy_config)
        breakdown.after_resistances = after_resist
    else:
        after_resist = after_crit
        breakdown.after_resistances = after_crit

    # Step 9: DPS
    dps = compute_dps(after_resist, weapon, mods)
    breakdown.final_dps = dps

    # Step 10: Status proc DPS
    slash_proc_dps, heat_proc_dps, viral_multiplier, effective_status = compute_status_proc_dps(
        weapon, mods, after_elem, after_crit, enemy_config,
    )
    proc_dps = slash_proc_dps + heat_proc_dps
    breakdown.effective_status_chance = effective_status
    breakdown.slash_proc_dps = slash_proc_dps
    breakdown.heat_proc_dps = heat_proc_dps
    breakdown.viral_multiplier = viral_multiplier
    breakdown.proc_dps = proc_dps
    breakdown.total_dps = (dps + proc_dps) * viral_multiplier

    return after_resist, breakdown
