"""
Damage type modifier tables for each health/shield/armour type.

A positive value means bonus damage; negative means resistance.
E.g. +0.75 means the target takes 75% MORE of that damage type.
     -0.50 means the target takes 50% LESS of that damage type.
     0.0   means neutral (no modifier).

Source: https://warframe.fandom.com/wiki/Damage/Impact
        https://warframe.fandom.com/wiki/Damage  (main tables)
"""

from .types import DamageType, HealthType

# Type alias for readability.
ModifierTable = dict[DamageType, float]

# ---------------------------------------------------------------------------
# Health types
# ---------------------------------------------------------------------------

DAMAGE_MODIFIERS: dict[HealthType, ModifierTable] = {
    HealthType.FLESH: {
        DamageType.IMPACT: -0.25,
        DamageType.SLASH: 0.25,
        DamageType.HEAT: 0.0,
        DamageType.TOXIN: 0.50,
        DamageType.VIRAL: 0.50,
        DamageType.GAS: -0.25,
    },
    HealthType.CLONED_FLESH: {
        DamageType.IMPACT: -0.25,
        DamageType.SLASH: 0.25,
        DamageType.HEAT: 0.25,
        DamageType.VIRAL: 0.75,
        DamageType.GAS: -0.50,
    },
    HealthType.FOSSILIZED: {
        DamageType.SLASH: 0.15,
        DamageType.COLD: -0.25,
        DamageType.TOXIN: -0.50,
        DamageType.BLAST: 0.50,
        DamageType.RADIATION: -0.25,
        DamageType.CORROSIVE: 0.75,
    },
    HealthType.INFESTED: {
        DamageType.SLASH: 0.25,
        DamageType.HEAT: 0.25,
        DamageType.GAS: 0.75,
        DamageType.RADIATION: -0.50,
        DamageType.VIRAL: -0.50,
    },
    HealthType.INFESTED_FLESH: {
        DamageType.SLASH: 0.50,
        DamageType.HEAT: 0.50,
        DamageType.GAS: 0.50,
        DamageType.COLD: -0.50,
    },
    HealthType.MACHINERY: {
        DamageType.IMPACT: 0.25,
        DamageType.ELECTRICITY: 0.50,
        DamageType.BLAST: 0.75,
        DamageType.TOXIN: -0.25,
        DamageType.VIRAL: -0.25,
    },
    HealthType.ROBOTIC: {
        DamageType.PUNCTURE: 0.25,
        DamageType.ELECTRICITY: 0.50,
        DamageType.RADIATION: 0.25,
        DamageType.SLASH: -0.25,
        DamageType.TOXIN: -0.25,
    },
    HealthType.OBJECT: {
        # Objects have no damage type modifiers.
    },

    # ---------------------------------------------------------------------------
    # Shield types
    # ---------------------------------------------------------------------------

    HealthType.SHIELD: {
        DamageType.IMPACT: 0.50,
        DamageType.COLD: 0.50,
        DamageType.MAGNETIC: 0.75,
        DamageType.PUNCTURE: -0.20,
        DamageType.RADIATION: -0.25,
    },
    HealthType.PROTO_SHIELD: {
        DamageType.IMPACT: 0.15,
        DamageType.TOXIN: 0.25,
        DamageType.MAGNETIC: 0.75,
        DamageType.CORROSIVE: -0.50,
        DamageType.HEAT: -0.50,
        DamageType.PUNCTURE: -0.50,
    },

    # ---------------------------------------------------------------------------
    # Armour types
    # ---------------------------------------------------------------------------

    HealthType.FERRITE_ARMOUR: {
        DamageType.PUNCTURE: 0.50,
        DamageType.CORROSIVE: 0.75,
        DamageType.SLASH: -0.15,
        DamageType.BLAST: -0.25,
    },
    HealthType.ALLOY_ARMOUR: {
        DamageType.PUNCTURE: 0.15,
        DamageType.COLD: 0.25,
        DamageType.RADIATION: 0.75,
        DamageType.SLASH: -0.50,
        DamageType.ELECTRICITY: -0.50,
        DamageType.MAGNETIC: -0.50,
    },
}


def get_damage_modifier(health_type: HealthType, damage_type: DamageType) -> float:
    """
    Return the damage modifier for a given (health_type, damage_type) pair.
    0.0 means neutral. Positive = bonus, negative = resistance.
    """
    table = DAMAGE_MODIFIERS.get(health_type, {})
    return table.get(damage_type, 0.0)
