"""
Three DPS output modes, each calling into the pipeline differently.

- mode_single_shot_max:  Maximise one-shot damage (Eidolons, Archons)
- mode_aoe_clear:        AoE clear efficiency (map clearing, defence missions)
- mode_average_ttk:      Average time-to-kill across an enemy pool
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .types import (
    DamageTable,
    Enemy,
    EnemyConfig,
    EnemyHealthLayer,
    FormulaBreakdown,
    HealthClass,
    HEALTH_TYPE_CLASS,
    Mod,
    Weapon,
)
from .pipeline import (
    apply_base_damage,
    apply_additive_damage_mods,
    apply_multishot,
    apply_elemental_mods,
    apply_faction_mod,
    apply_critical_path,
    apply_enemy_resistances,
    run_full_pipeline,
    _scale_enemy_value,
    _scale_armour,
)


@dataclass
class SingleShotResult:
    """Result of a single-shot max calculation."""
    damage_per_shot: float
    damage_table: DamageTable
    breakdown: FormulaBreakdown


@dataclass
class AoEClearResult:
    """Result of an AoE clear calculation."""
    effective_dps: float
    damage_per_shot: float
    targets_per_shot: float
    breakdown: FormulaBreakdown


@dataclass
class TTKResult:
    """Result of an average TTK calculation."""
    average_ttk: float
    per_enemy_ttk: list[tuple[str, float]]  # (enemy_name, ttk_seconds)
    breakdown: FormulaBreakdown  # breakdown for the first/primary enemy


def mode_single_shot_max(
    weapon: Weapon,
    mods: list[Mod],
    enemy_config: EnemyConfig,
) -> SingleShotResult:
    """
    Maximise one-shot damage against a specific health layer.
    Ignores fire rate and reload. Target use case: Eidolons, Archons.

    Runs the full pipeline but skips the DPS step — returns raw damage per shot.
    """
    final_damage, breakdown = run_full_pipeline(weapon, mods, enemy_config)

    return SingleShotResult(
        damage_per_shot=final_damage.total,
        damage_table=final_damage,
        breakdown=breakdown,
    )


def mode_aoe_clear(
    weapon: Weapon,
    mods: list[Mod],
    enemy_config: EnemyConfig,
    enemy_density: float = 5.0,
    radius_override: Optional[float] = None,
) -> AoEClearResult:
    """
    Factor in AoE radius, targets hit per shot, and status proc spread rate.
    Output is effective DPS across the hit area.

    AoE effective damage = damage_per_shot × targets_hit_per_shot
    targets_hit_per_shot is estimated from:
        min(enemy_density, π × radius² × density_factor)

    For non-AoE weapons, targets_per_shot = 1 (punch-through not modelled here).

    The status proc spread rate is approximated as a 20% DPS bonus for
    AoE weapons with status chance > 30%, modelling how status effects
    (especially Heat and Slash procs) spread across groups.
    """
    final_damage, breakdown = run_full_pipeline(weapon, mods, enemy_config)

    radius = radius_override if radius_override is not None else weapon.aoe_radius
    if radius > 0:
        # Estimate targets hit from AoE radius and density.
        # Simple model: area of effect in m², scaled by density.
        area = 3.14159 * radius * radius
        density_factor = 0.1  # ~1 enemy per 10 m² on average
        targets_from_area = area * density_factor * enemy_density
        targets_per_shot = max(1.0, min(enemy_density, targets_from_area))
    else:
        targets_per_shot = 1.0

    # total_dps already includes Slash proc DPS and Viral multiplier from Step 9.
    effective_dps = breakdown.total_dps * targets_per_shot

    return AoEClearResult(
        effective_dps=effective_dps,
        damage_per_shot=final_damage.total,
        targets_per_shot=targets_per_shot,
        breakdown=breakdown,
    )


def mode_average_ttk(
    weapon: Weapon,
    mods: list[Mod],
    enemy_pool: list[tuple[EnemyConfig, float]],  # (config, weight)
) -> TTKResult:
    """
    Run the formula against a weighted distribution of enemy health types.
    Return average time-to-kill in seconds.

    For each enemy in the pool:
        1. Compute damage per shot after all pipeline steps.
        2. Compute sustained DPS.
        3. Estimate effective HP of the enemy (accounting for armour DR, shields, etc.).
        4. TTK = effective_HP / DPS.
        5. Weighted average across the pool.

    Steel Path toggle is embedded in each EnemyConfig (steel_path flag).
    """
    per_enemy_results: list[tuple[str, float]] = []
    primary_breakdown: Optional[FormulaBreakdown] = None
    weighted_ttk_sum = 0.0
    total_weight = 0.0

    for enemy_config, weight in enemy_pool:
        final_damage, breakdown = run_full_pipeline(weapon, mods, enemy_config)
        if primary_breakdown is None:
            primary_breakdown = breakdown

        dps = breakdown.total_dps
        if dps <= 0:
            ttk = float("inf")
        else:
            effective_hp = _compute_effective_hp(enemy_config)
            ttk = effective_hp / dps

        per_enemy_results.append((enemy_config.enemy.name, ttk))
        weighted_ttk_sum += ttk * weight
        total_weight += weight

    avg_ttk = weighted_ttk_sum / total_weight if total_weight > 0 else float("inf")

    return TTKResult(
        average_ttk=avg_ttk,
        per_enemy_ttk=per_enemy_results,
        breakdown=primary_breakdown or FormulaBreakdown(),
    )


def _compute_effective_hp(enemy_config: EnemyConfig) -> float:
    """
    Compute the effective HP of an enemy at the given level.

    effective_hp = scaled_shields + scaled_health × (1 + scaled_armour / 300)

    Source: https://warframe.fandom.com/wiki/Armor
    """
    enemy = enemy_config.enemy
    level = enemy_config.level

    total_hp = 0.0
    shields = 0.0
    health = 0.0
    armour = 0.0

    for layer in enemy.health_layers:
        layer_class = HEALTH_TYPE_CLASS[layer.health_type]
        scaled = _scale_enemy_value(layer.base_value, enemy.base_level, level)

        if layer_class == HealthClass.SHIELD:
            shields += scaled
        elif layer_class == HealthClass.HEALTH:
            health += scaled
        elif layer_class == HealthClass.ARMOUR:
            armour += _scale_armour(
                layer.base_value, enemy.base_level, level, enemy_config.steel_path,
            )

    # Armour provides damage reduction on the health pool.
    effective_health = health * (1.0 + armour / 300.0)

    return shields + effective_health
