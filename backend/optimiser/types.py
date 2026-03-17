"""
Types for the optimiser module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.formula.types import (
    DPSMode,
    EnemyConfig,
    Faction,
    FormulaBreakdown,
    Mod,
    Weapon,
)


@dataclass(frozen=True)
class OptimiserRequest:
    """Input to the optimiser."""
    weapon: Weapon
    available_mods: list[Mod]
    enemy_config: EnemyConfig
    dps_mode: DPSMode
    max_mod_slots: int = 8
    beam_width: int = 50
    top_n: int = 5
    # Polarity constraints: map of slot_index → required polarity.
    # If a mod's polarity matches, it costs less capacity (not modelled yet,
    # but the constraint is here for future forma support).
    polarity_slots: dict[int, str] = field(default_factory=dict)
    # Optional: restrict to a specific faction for faction mod relevance.
    target_faction: Optional[Faction] = None


@dataclass
class ScoredBuild:
    """A scored mod loadout with full pipeline breakdown."""
    mods: list[Mod]
    score: float  # the objective value (damage, DPS, or 1/TTK depending on mode)
    breakdown: FormulaBreakdown
    # Per-step contribution deltas for transparency.
    step_contributions: dict[str, float] = field(default_factory=dict)


@dataclass
class OptimiserResult:
    """Output from the optimiser — top N builds ranked by score."""
    builds: list[ScoredBuild]
    request: OptimiserRequest
    pruned_mod_count: int  # how many mods survived pruning
    total_candidates_evaluated: int
