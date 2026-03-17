"""
Scoring functions that evaluate a mod loadout using the formula pipeline.

Each DPS mode has a distinct scoring function that calls into the pipeline
differently and returns a single score for ranking.
"""

from __future__ import annotations

from backend.formula.types import (
    DPSMode,
    EnemyConfig,
    FormulaBreakdown,
    Mod,
    Weapon,
)
from backend.formula.pipeline import compute_dps, run_full_pipeline
from backend.formula.modes import (
    mode_single_shot_max,
    mode_aoe_clear,
    mode_average_ttk,
)


def score_build(
    weapon: Weapon,
    mods: list[Mod],
    enemy_config: EnemyConfig,
    dps_mode: DPSMode,
) -> tuple[float, FormulaBreakdown]:
    """
    Score a mod loadout by the chosen DPS mode.

    Returns:
        (score, breakdown) — score is the objective value, breakdown
        records every pipeline step for transparency.

    Higher score = better build for all modes.
    """
    if dps_mode == DPSMode.SINGLE_SHOT_MAX:
        result = mode_single_shot_max(weapon, mods, enemy_config)
        return result.damage_per_shot, result.breakdown

    elif dps_mode == DPSMode.AOE_CLEAR:
        result = mode_aoe_clear(weapon, mods, enemy_config)
        return result.effective_dps, result.breakdown

    elif dps_mode == DPSMode.AVERAGE_TTK:
        # For TTK, lower is better. Invert so higher = better for ranking.
        result = mode_average_ttk(weapon, mods, [(enemy_config, 1.0)])
        ttk = result.average_ttk
        # Use 1/TTK as the score (higher = faster kill = better).
        # Guard against division by zero / infinity.
        score = 1.0 / ttk if ttk > 0 and ttk != float("inf") else 0.0
        return score, result.breakdown

    else:
        raise ValueError(f"Unknown DPS mode: {dps_mode}")


def compute_step_contributions(
    weapon: Weapon,
    mods: list[Mod],
    breakdown: FormulaBreakdown,
) -> dict[str, float]:
    """
    Compute the contribution of each pipeline step as a percentage of total damage.

    This helps users understand *why* a build scored the way it did.
    """
    base = breakdown.base_damage.total
    if base == 0:
        return {}

    contributions: dict[str, float] = {}

    contributions["base_damage"] = base
    contributions["additive_mods_multiplier"] = breakdown.additive_multiplier
    contributions["multishot_multiplier"] = breakdown.multishot_multiplier

    # Elemental contribution: how much elemental damage was added.
    elemental_added = breakdown.after_elementals.total - breakdown.after_multishot.total
    contributions["elemental_damage_added"] = elemental_added

    contributions["condition_overload_multiplier"] = breakdown.condition_overload_multiplier
    contributions["faction_multiplier"] = breakdown.faction_multiplier
    contributions["avg_crit_multiplier"] = breakdown.avg_crit_multiplier
    contributions["final_dps"] = breakdown.final_dps
    contributions["slash_proc_dps"] = breakdown.slash_proc_dps
    contributions["heat_proc_dps"] = breakdown.heat_proc_dps
    contributions["proc_dps"] = breakdown.proc_dps
    contributions["viral_multiplier"] = breakdown.viral_multiplier
    contributions["total_dps"] = breakdown.total_dps

    return contributions
