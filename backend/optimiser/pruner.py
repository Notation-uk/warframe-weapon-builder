"""
Mod pruning engine.

Before searching, discard mods that cannot contribute to the chosen objective.
Group mods by their formula bucket to avoid redundant same-bucket stacking
where a different-bucket mod would score higher.

Pruning rules by DPS mode:
- All modes: discard mods incompatible with the weapon type
- All modes: discard duplicate mods (can't equip two copies of the same mod)
- single_shot_max: deprioritise fire_rate mods (they don't affect single shot)
- aoe_clear: keep status_chance mods (they affect AoE status spread bonus)
- average_ttk: keep everything relevant

Pruning rules by context:
- Faction mods: only keep if target_faction is specified
- Elemental mods: keep all (user may want specific element combos)
"""

from __future__ import annotations

from backend.formula.types import (
    DPSMode,
    Faction,
    Mod,
    ModEffectType,
    Weapon,
    WeaponType,
)

# Max mods to keep per effect-type bucket after pruning.
# This prevents the beam search from being overwhelmed by e.g. 20 elemental mods
# when only 2-3 will ever be optimal.
MAX_PER_BUCKET = 6


def prune_mods(
    available_mods: list[Mod],
    weapon: Weapon,
    dps_mode: DPSMode,
    target_faction: Faction | None = None,
) -> list[Mod]:
    """
    Prune the mod pool to only those relevant to the weapon and objective.

    Returns a reduced list of mods sorted by estimated value within each bucket.
    """
    # Step 1: Basic compatibility filter.
    compatible = _filter_compatible(available_mods, weapon)

    # Step 2: Deduplicate by name (can't equip two of the same mod).
    seen_names: set[str] = set()
    deduped: list[Mod] = []
    for mod in compatible:
        if mod.name not in seen_names:
            seen_names.add(mod.name)
            deduped.append(mod)

    # Step 3: Mode-specific pruning.
    pruned = _prune_by_mode(deduped, dps_mode, target_faction)

    # Step 4: Bucket-limit to avoid combinatorial explosion.
    pruned = _limit_per_bucket(pruned)

    return pruned


def _filter_compatible(mods: list[Mod], weapon: Weapon) -> list[Mod]:
    """Remove mods that can't be equipped on this weapon type."""
    # We don't have compatible_weapon_types on the formula Mod dataclass,
    # so we pass all mods through. The DB layer filters by weapon type
    # before passing to the optimiser. This function is a safety net.
    return mods


def _prune_by_mode(
    mods: list[Mod],
    dps_mode: DPSMode,
    target_faction: Faction | None,
) -> list[Mod]:
    """Apply mode-specific pruning rules."""
    result: list[Mod] = []

    for mod in mods:
        dominated_by_mode = False

        for effect in mod.effects:
            # Faction mods: only relevant if we have a target faction.
            if effect.effect_type == ModEffectType.FACTION and target_faction is None:
                dominated_by_mode = True
                break

            # Fire rate mods are useless for single-shot mode.
            if (
                effect.effect_type == ModEffectType.FIRE_RATE
                and dps_mode == DPSMode.SINGLE_SHOT_MAX
            ):
                # Only skip if fire_rate is the ONLY effect.
                if len(mod.effects) == 1:
                    dominated_by_mode = True
                    break

        if not dominated_by_mode:
            result.append(mod)

    return result


def _get_primary_bucket(mod: Mod) -> ModEffectType:
    """Determine the primary effect bucket of a mod (by its highest-value effect)."""
    if not mod.effects:
        return ModEffectType.OTHER
    return max(mod.effects, key=lambda e: abs(e.value)).effect_type


def _limit_per_bucket(mods: list[Mod]) -> list[Mod]:
    """
    Limit the number of mods per effect-type bucket.

    Within each bucket, keep the highest-value mods first.
    This prevents the search space from exploding when there are
    many similar mods (e.g. 10 different elemental mods).
    """
    buckets: dict[ModEffectType, list[Mod]] = {}
    for mod in mods:
        bucket = _get_primary_bucket(mod)
        buckets.setdefault(bucket, []).append(mod)

    result: list[Mod] = []
    for bucket_type, bucket_mods in buckets.items():
        # Sort by highest total effect value descending.
        bucket_mods.sort(
            key=lambda m: sum(abs(e.value) for e in m.effects),
            reverse=True,
        )
        result.extend(bucket_mods[:MAX_PER_BUCKET])

    return result
