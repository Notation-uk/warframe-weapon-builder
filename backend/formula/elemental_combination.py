"""
Warframe elemental combination rules.

Elements combine in mod slot order (left to right, top to bottom).
Two primary elements meeting combine into a combined element.
If a weapon has an innate combined element, mods of its component types
feed into it rather than creating a new combined element.

Combination table:
    Heat + Cold        = Blast
    Heat + Electricity = Radiation
    Heat + Toxin       = Gas
    Cold + Electricity = Magnetic
    Cold + Toxin       = Viral
    Electricity + Toxin = Corrosive

Source: https://warframe.fandom.com/wiki/Damage#Combining_Elements
"""

from __future__ import annotations

from .types import DamageType, PRIMARY_ELEMENTS, COMBINED_ELEMENTS


# ---------------------------------------------------------------------------
# Combination lookup
# ---------------------------------------------------------------------------

# Maps frozenset of two primary elements → combined element.
COMBINATION_TABLE: dict[frozenset[DamageType], DamageType] = {
    frozenset({DamageType.HEAT, DamageType.COLD}): DamageType.BLAST,
    frozenset({DamageType.HEAT, DamageType.ELECTRICITY}): DamageType.RADIATION,
    frozenset({DamageType.HEAT, DamageType.TOXIN}): DamageType.GAS,
    frozenset({DamageType.COLD, DamageType.ELECTRICITY}): DamageType.MAGNETIC,
    frozenset({DamageType.COLD, DamageType.TOXIN}): DamageType.VIRAL,
    frozenset({DamageType.ELECTRICITY, DamageType.TOXIN}): DamageType.CORROSIVE,
}

# Reverse lookup: combined element → (component_a, component_b) as a frozenset.
COMBINED_COMPONENTS: dict[DamageType, frozenset[DamageType]] = {
    v: k for k, v in COMBINATION_TABLE.items()
}

# Priority order for combination — when two unpaired primaries meet,
# this defines which pair is checked first.
# Source: https://warframe.fandom.com/wiki/Damage#Combining_Elements
# The game combines in order: Heat, Cold, Electricity, Toxin.
# When scanning left-to-right through the mod list, the first two
# unpaired primaries that can combine will combine.
ELEMENT_PRIORITY = [
    DamageType.HEAT,
    DamageType.COLD,
    DamageType.ELECTRICITY,
    DamageType.TOXIN,
]


def combine_elements(
    innate_elements: list[DamageType],
    mod_elements: list[tuple[DamageType, float]],
    base_total_damage: float,
) -> list[tuple[DamageType, float]]:
    """
    Combine elemental mods in slot order, respecting innate weapon elements.

    Warframe's combination algorithm (simplified):
    1. Start with innate combined elements on the weapon. Mods of their
       component types feed into them (additive).
    2. Walk through mod elemental entries in slot order.
    3. For each primary element, check if it can combine with a previous
       unpaired primary → form a combined element.
    4. Remaining unpaired primaries stay as-is.

    Args:
        innate_elements: Damage types the weapon has innately (from base_damage).
                         Combined types here act as "anchors" for their components.
        mod_elements: List of (DamageType, bonus_multiplier) from mods, in slot order.
                      bonus_multiplier is the mod's value (e.g. 0.9 for +90% Toxin).
                      The actual added damage = base_total_damage * bonus_multiplier.
        base_total_damage: Total base damage of the weapon (sum of all innate types).
                           Elemental mods add damage as a percentage of this total.

    Returns:
        List of (DamageType, absolute_damage) for all resulting elements,
        both combined and uncombined. Order matches combination order.

    Source: https://warframe.fandom.com/wiki/Damage#Combining_Elements
    """
    # Identify innate combined elements — mods of their components feed into them.
    innate_combined: set[DamageType] = set()
    innate_primary: set[DamageType] = set()
    for dt in innate_elements:
        if dt in COMBINED_ELEMENTS:
            innate_combined.add(dt)
        elif dt in PRIMARY_ELEMENTS:
            innate_primary.add(dt)

    # Build a working list of (element, accumulated_bonus_damage).
    # Start: one entry per mod elemental in slot order.
    entries: list[tuple[DamageType, float]] = []
    for dt, mult in mod_elements:
        bonus_damage = base_total_damage * mult
        entries.append((dt, bonus_damage))

    # Phase 1: Feed component mods into innate combined elements.
    # If the weapon innately has e.g. Blast (Heat+Cold), and a mod adds Heat,
    # that Heat feeds into the Blast rather than standing alone.
    fed_into_combined: dict[DamageType, float] = {dt: 0.0 for dt in innate_combined}
    remaining_entries: list[tuple[DamageType, float]] = []
    consumed_components: set[DamageType] = set()

    # Determine which components are "claimed" by innate combined elements.
    claimed_by_innate: dict[DamageType, DamageType] = {}
    for combined_dt in innate_combined:
        for comp in COMBINED_COMPONENTS[combined_dt]:
            # Only claim if the component is NOT also innate as a standalone.
            # (e.g., weapon has innate Heat AND innate Blast — Heat stays separate)
            if comp not in innate_primary:
                claimed_by_innate[comp] = combined_dt

    for dt, dmg in entries:
        if dt in claimed_by_innate:
            target = claimed_by_innate[dt]
            fed_into_combined[target] += dmg
        else:
            remaining_entries.append((dt, dmg))

    # Phase 2: Combine remaining primary elements in slot order.
    # Walk entries left-to-right. For each primary, check if a previous
    # unpaired primary can combine with it.
    combined_results: list[tuple[DamageType, float]] = []
    unpaired: list[tuple[DamageType, float, int]] = []  # (type, dmg, original_index)

    for idx, (dt, dmg) in enumerate(remaining_entries):
        if dt not in PRIMARY_ELEMENTS:
            # Already a combined element mod (e.g. from a mod that directly adds Viral).
            # These don't combine further.
            combined_results.append((dt, dmg))
            continue

        # Check against unpaired primaries in order.
        paired = False
        for i, (udt, udmg, uidx) in enumerate(unpaired):
            pair_key = frozenset({udt, dt})
            if pair_key in COMBINATION_TABLE:
                combined_dt = COMBINATION_TABLE[pair_key]
                combined_results.append((combined_dt, udmg + dmg))
                unpaired.pop(i)
                paired = True
                break

        if not paired:
            unpaired.append((dt, dmg, idx))

    # Leftover unpaired primaries stay as their element.
    for udt, udmg, _ in unpaired:
        combined_results.append((udt, udmg))

    # Phase 3: Build final output — innate combined (with fed bonuses) first,
    # then newly combined/unpaired in combination order.
    final: list[tuple[DamageType, float]] = []

    for combined_dt in innate_combined:
        final.append((combined_dt, fed_into_combined[combined_dt]))

    final.extend(combined_results)

    return final
