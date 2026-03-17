"""
Beam search optimiser.

Two-stage approach:
1. Pruning — reduce the mod pool to relevant candidates.
2. Beam search — iteratively build loadouts, keeping the top `beam_width`
   candidates at each step, and scoring each by running the full formula pipeline.

The beam search works by:
- Starting with an empty loadout.
- At each step, for every candidate in the beam, try adding each remaining mod.
- Score all expansions, keep the top `beam_width`.
- Repeat until all slots are filled or no more mods improve the score.
- Return the top N final loadouts.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass

from backend.formula.types import (
    DPSMode,
    EnemyConfig,
    Faction,
    FormulaBreakdown,
    Mod,
    Weapon,
)
from .pruner import prune_mods
from .scorer import score_build, compute_step_contributions
from .types import OptimiserRequest, OptimiserResult, ScoredBuild


@dataclass
class _BeamCandidate:
    """Internal candidate during beam search."""
    mods: list[Mod]
    used_names: frozenset[str]          # for quick duplicate checking
    used_exclusion_groups: frozenset[str]  # at most one mod per group
    score: float

    def __lt__(self, other: _BeamCandidate) -> bool:
        # For heapq min-heap: lower score = lower priority (we want to keep high scores).
        return self.score < other.score


def beam_search(
    weapon: Weapon,
    pruned_mods: list[Mod],
    enemy_config: EnemyConfig,
    dps_mode: DPSMode,
    max_slots: int = 8,
    beam_width: int = 50,
    top_n: int = 5,
) -> list[ScoredBuild]:
    """
    Run beam search across the pruned mod pool.

    Args:
        weapon: The weapon to optimise for.
        pruned_mods: Pre-pruned mod pool.
        enemy_config: Enemy configuration.
        dps_mode: Objective function mode.
        max_slots: Maximum mod slots on the weapon (usually 8).
        beam_width: How many candidates to keep at each expansion step.
        top_n: How many final results to return.

    Returns:
        Top N ScoredBuild results, sorted by score descending.
    """
    # Seed the beam with the empty loadout.
    empty_score, empty_breakdown = score_build(weapon, [], enemy_config, dps_mode)
    beam: list[_BeamCandidate] = [
        _BeamCandidate(mods=[], used_names=frozenset(), used_exclusion_groups=frozenset(), score=empty_score),
    ]

    total_evaluated = 0

    # Track global best builds across all depths (not just final depth).
    global_best: list[_BeamCandidate] = list(beam)

    for slot_idx in range(max_slots):
        if not pruned_mods:
            break

        next_beam: list[_BeamCandidate] = []

        for candidate in beam:
            for mod in pruned_mods:
                # Can't use the same mod twice.
                if mod.name in candidate.used_names:
                    continue

                # Can't use two mods from the same exclusion group (e.g. Serration + Primed Serration).
                if mod.exclusion_group and mod.exclusion_group in candidate.used_exclusion_groups:
                    continue

                # Build the new loadout.
                new_mods = candidate.mods + [mod]
                new_used = candidate.used_names | {mod.name}
                new_groups = candidate.used_exclusion_groups
                if mod.exclusion_group:
                    new_groups = new_groups | {mod.exclusion_group}

                # Score it.
                score, _ = score_build(weapon, new_mods, enemy_config, dps_mode)
                total_evaluated += 1

                new_candidate = _BeamCandidate(
                    mods=new_mods,
                    used_names=new_used,
                    used_exclusion_groups=new_groups,
                    score=score,
                )
                next_beam.append(new_candidate)

        if not next_beam:
            break

        # Keep only top `beam_width` candidates.
        next_beam.sort(key=lambda c: c.score, reverse=True)
        beam = next_beam[:beam_width]

        # Update global best.
        global_best.extend(beam)

    # Deduplicate global best by mod set composition.
    seen_sets: set[frozenset[str]] = set()
    unique_best: list[_BeamCandidate] = []
    # Sort all candidates we've ever seen by score.
    global_best.sort(key=lambda c: c.score, reverse=True)
    for candidate in global_best:
        key = candidate.used_names
        if key not in seen_sets:
            seen_sets.add(key)
            unique_best.append(candidate)

    # Take top N and produce full breakdowns.
    results: list[ScoredBuild] = []
    for candidate in unique_best[:top_n]:
        score, breakdown = score_build(
            weapon, candidate.mods, enemy_config, dps_mode,
        )
        contributions = compute_step_contributions(weapon, candidate.mods, breakdown)
        results.append(ScoredBuild(
            mods=candidate.mods,
            score=score,
            breakdown=breakdown,
            step_contributions=contributions,
        ))

    return results


def optimise(request: OptimiserRequest) -> OptimiserResult:
    """
    Main entry point: prune mods, run beam search, return ranked results.
    """
    # Stage 1: Prune.
    pruned = prune_mods(
        request.available_mods,
        request.weapon,
        request.dps_mode,
        request.target_faction,
    )

    # Stage 2: Search.
    builds = beam_search(
        weapon=request.weapon,
        pruned_mods=pruned,
        enemy_config=request.enemy_config,
        dps_mode=request.dps_mode,
        max_slots=request.max_mod_slots,
        beam_width=request.beam_width,
        top_n=request.top_n,
    )

    # Count total candidates evaluated (approximate — the search tracks this
    # but we don't thread it back here; use the build count as proxy).
    total_evaluated = sum(
        len(pruned) * (i + 1) for i in range(min(request.max_mod_slots, len(pruned)))
    )

    return OptimiserResult(
        builds=builds,
        request=request,
        pruned_mod_count=len(pruned),
        total_candidates_evaluated=total_evaluated,
    )
