"""
Data types for the Warframe damage formula engine.

All types are plain dataclasses — no database or framework coupling.
The formula engine operates exclusively on these types.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


# ---------------------------------------------------------------------------
# Damage types
# ---------------------------------------------------------------------------

class DamageType(Enum):
    """All damage types in Warframe, including physical, elemental, and combined."""
    # Physical (IPS)
    IMPACT = "Impact"
    PUNCTURE = "Puncture"
    SLASH = "Slash"

    # Primary elements
    HEAT = "Heat"
    COLD = "Cold"
    ELECTRICITY = "Electricity"
    TOXIN = "Toxin"

    # Combined elements (order matters — see elemental_combination.py)
    BLAST = "Blast"           # Heat + Cold
    RADIATION = "Radiation"   # Heat + Electricity
    GAS = "Gas"               # Heat + Toxin
    MAGNETIC = "Magnetic"     # Cold + Electricity
    VIRAL = "Viral"           # Cold + Toxin
    CORROSIVE = "Corrosive"   # Electricity + Toxin

    # Void / special
    VOID = "Void"
    TAU = "Tau"


PHYSICAL_TYPES = frozenset({DamageType.IMPACT, DamageType.PUNCTURE, DamageType.SLASH})

PRIMARY_ELEMENTS = frozenset({
    DamageType.HEAT, DamageType.COLD, DamageType.ELECTRICITY, DamageType.TOXIN,
})

COMBINED_ELEMENTS = frozenset({
    DamageType.BLAST, DamageType.RADIATION, DamageType.GAS,
    DamageType.MAGNETIC, DamageType.VIRAL, DamageType.CORROSIVE,
})


# ---------------------------------------------------------------------------
# Health / armour layer types
# ---------------------------------------------------------------------------

class HealthType(Enum):
    """Enemy health layer types. Each has its own damage-type modifier table."""
    # Health
    FLESH = "Flesh"
    CLONED_FLESH = "Cloned Flesh"
    FOSSILIZED = "Fossilized"
    INFESTED = "Infested"
    INFESTED_FLESH = "Infested Flesh"
    MACHINERY = "Machinery"
    ROBOTIC = "Robotic"
    OBJECT = "Object"

    # Shields
    SHIELD = "Shield"
    PROTO_SHIELD = "Proto Shield"

    # Armour
    FERRITE_ARMOUR = "Ferrite Armour"
    ALLOY_ARMOUR = "Alloy Armour"


class HealthClass(Enum):
    """Broad classification of a health layer."""
    HEALTH = "Health"
    SHIELD = "Shield"
    ARMOUR = "Armour"


# Mapping each HealthType to its broad class.
HEALTH_TYPE_CLASS: dict[HealthType, HealthClass] = {
    HealthType.FLESH: HealthClass.HEALTH,
    HealthType.CLONED_FLESH: HealthClass.HEALTH,
    HealthType.FOSSILIZED: HealthClass.HEALTH,
    HealthType.INFESTED: HealthClass.HEALTH,
    HealthType.INFESTED_FLESH: HealthClass.HEALTH,
    HealthType.MACHINERY: HealthClass.HEALTH,
    HealthType.ROBOTIC: HealthClass.HEALTH,
    HealthType.OBJECT: HealthClass.HEALTH,
    HealthType.SHIELD: HealthClass.SHIELD,
    HealthType.PROTO_SHIELD: HealthClass.SHIELD,
    HealthType.FERRITE_ARMOUR: HealthClass.ARMOUR,
    HealthType.ALLOY_ARMOUR: HealthClass.ARMOUR,
}


# ---------------------------------------------------------------------------
# Faction
# ---------------------------------------------------------------------------

class Faction(Enum):
    GRINEER = "Grineer"
    CORPUS = "Corpus"
    INFESTED = "Infested"
    CORRUPTED = "Corrupted"
    NARMER = "Narmer"
    MURMUR = "Murmur"
    SENTIENT = "Sentient"


# ---------------------------------------------------------------------------
# Weapon type
# ---------------------------------------------------------------------------

class WeaponType(Enum):
    PRIMARY = "Primary"
    SECONDARY = "Secondary"
    MELEE = "Melee"


# ---------------------------------------------------------------------------
# Mod effect type
# ---------------------------------------------------------------------------

class ModEffectType(Enum):
    ADDITIVE_DAMAGE = "additive_damage"
    MULTISHOT = "multishot"
    ELEMENTAL = "elemental"
    FACTION = "faction"
    CRIT_CHANCE = "crit_chance"
    CRIT_MULTIPLIER = "crit_multiplier"
    STATUS_CHANCE = "status_chance"
    STATUS_DAMAGE = "status_damage"           # multiplies damage per DoT tick
    STATUS_DURATION = "status_duration"      # multiplies number of DoT ticks
    CONDITION_OVERLOAD = "condition_overload"  # +X% melee dmg per unique status on target
    FIRE_RATE = "fire_rate"
    OTHER = "other"


# ---------------------------------------------------------------------------
# Core data objects
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class DamageTable:
    """
    Immutable mapping of damage type → value.

    Used to represent a weapon's damage profile, the result of formula steps,
    and damage-type modifier tables for health types.
    """
    values: dict[DamageType, float] = field(default_factory=dict)

    @property
    def total(self) -> float:
        return sum(self.values.values())

    def scale(self, factor: float) -> DamageTable:
        return DamageTable({dt: v * factor for dt, v in self.values.items()})

    def add(self, other: DamageTable) -> DamageTable:
        merged: dict[DamageType, float] = dict(self.values)
        for dt, v in other.values.items():
            merged[dt] = merged.get(dt, 0.0) + v
        return DamageTable(merged)

    def with_type(self, dt: DamageType, value: float) -> DamageTable:
        merged = dict(self.values)
        merged[dt] = merged.get(dt, 0.0) + value
        return DamageTable(merged)

    def set_type(self, dt: DamageType, value: float) -> DamageTable:
        merged = dict(self.values)
        merged[dt] = value
        return DamageTable(merged)


@dataclass(frozen=True)
class Weapon:
    name: str
    weapon_type: WeaponType
    base_damage: DamageTable
    fire_rate: float              # rounds per second
    reload_time: float            # seconds
    magazine_size: int
    crit_chance: float            # 0.0–1.0+ (can exceed 1.0 for orange/red crits)
    crit_multiplier: float        # e.g. 2.0 for 2×
    status_chance: float          # 0.0–1.0
    aoe_radius: float = 0.0      # metres; 0 = no AoE
    is_incarnon: bool = False
    multishot: float = 1.0        # base multishot (most weapons = 1.0)


@dataclass(frozen=True)
class ModEffect:
    """A single effect on a mod (some mods have multiple effects)."""
    effect_type: ModEffectType
    value: float                  # percentage expressed as a decimal (0.65 = +65%)
    damage_type: Optional[DamageType] = None  # for elemental mods


@dataclass(frozen=True)
class Mod:
    name: str
    rank: int
    max_rank: int
    effects: list[ModEffect]
    polarity: str = ""
    tradeable: bool = True
    exclusion_group: Optional[str] = None  # mods sharing a group cannot coexist in a loadout


@dataclass(frozen=True)
class EnemyHealthLayer:
    """A single health/shield/armour layer on an enemy."""
    health_type: HealthType
    base_value: float             # base HP/shield/armour at base level


@dataclass(frozen=True)
class Enemy:
    name: str
    faction: Faction
    base_level: int
    health_layers: list[EnemyHealthLayer]  # ordered: shields first, then armour, then health


@dataclass(frozen=True)
class EnemyConfig:
    """Runtime enemy configuration passed to the formula engine."""
    enemy: Enemy
    level: int
    steel_path: bool = False


# ---------------------------------------------------------------------------
# DPS mode enum
# ---------------------------------------------------------------------------

class DPSMode(Enum):
    SINGLE_SHOT_MAX = "single_shot_max"
    AOE_CLEAR = "aoe_clear"
    AVERAGE_TTK = "average_ttk"


# ---------------------------------------------------------------------------
# Formula breakdown — for transparency
# ---------------------------------------------------------------------------

@dataclass
class FormulaBreakdown:
    """
    Records the output of each pipeline step for display to the user.
    Every optimiser result includes one of these so users can see *why*
    a build scores the way it does.

    Direct-hit pipeline (Steps 1-8):
        final_dps = DPS from bullets hitting the target (after all modifiers + resistances)

    Status proc pipeline (Step 9):
        slash_proc_dps = sustained DPS from Slash procs (true damage, bypasses armour)
        heat_proc_dps  = sustained DPS from Heat procs (goes through resistance chain)
        viral_multiplier = 3.25 if Viral is active against a health target, else 1.0
        proc_dps = sum of all proc DPS contributions

    Total:
        total_dps = (final_dps + proc_dps) × viral_multiplier
        This is the comprehensive score used for build ranking.
    """
    base_damage: DamageTable = field(default_factory=DamageTable)
    after_additive_mods: DamageTable = field(default_factory=DamageTable)
    additive_multiplier: float = 1.0
    after_multishot: DamageTable = field(default_factory=DamageTable)
    multishot_multiplier: float = 1.0
    after_elementals: DamageTable = field(default_factory=DamageTable)
    after_faction: DamageTable = field(default_factory=DamageTable)
    faction_multiplier: float = 1.0
    after_crits: DamageTable = field(default_factory=DamageTable)
    avg_crit_multiplier: float = 1.0
    after_resistances: DamageTable = field(default_factory=DamageTable)
    final_dps: float = 0.0

    # Condition Overload (Step 5 — melee only)
    condition_overload_multiplier: float = 1.0

    # Status proc fields (Step 9)
    effective_status_chance: float = 0.0
    slash_proc_dps: float = 0.0
    heat_proc_dps: float = 0.0
    viral_multiplier: float = 1.0
    proc_dps: float = 0.0
    total_dps: float = 0.0  # (final_dps + proc_dps) × viral_multiplier
