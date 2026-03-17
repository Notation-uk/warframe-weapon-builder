"""
Shared fixtures for optimiser tests.

Reuses weapon/enemy fixtures and provides mod pools for testing.
"""

import pytest

from backend.formula.types import (
    DamageTable,
    DamageType,
    DPSMode,
    Enemy,
    EnemyConfig,
    EnemyHealthLayer,
    Faction,
    HealthType,
    Mod,
    ModEffect,
    ModEffectType,
    Weapon,
    WeaponType,
)


@pytest.fixture
def braton_prime() -> Weapon:
    return Weapon(
        name="Braton Prime",
        weapon_type=WeaponType.PRIMARY,
        base_damage=DamageTable({
            DamageType.IMPACT: 7.5,
            DamageType.PUNCTURE: 7.5,
            DamageType.SLASH: 10.0,
        }),
        fire_rate=9.17,
        reload_time=2.15,
        magazine_size=75,
        crit_chance=0.12,
        crit_multiplier=2.0,
        status_chance=0.26,
    )


@pytest.fixture
def ignis_wraith() -> Weapon:
    return Weapon(
        name="Ignis Wraith",
        weapon_type=WeaponType.PRIMARY,
        base_damage=DamageTable({DamageType.HEAT: 35.0}),
        fire_rate=8.0,
        reload_time=1.7,
        magazine_size=200,
        crit_chance=0.17,
        crit_multiplier=2.5,
        status_chance=0.29,
        aoe_radius=5.0,
    )


@pytest.fixture
def grineer_lancer() -> Enemy:
    return Enemy(
        name="Grineer Lancer",
        faction=Faction.GRINEER,
        base_level=1,
        health_layers=[
            EnemyHealthLayer(HealthType.FERRITE_ARMOUR, 100.0),
            EnemyHealthLayer(HealthType.CLONED_FLESH, 100.0),
        ],
    )


@pytest.fixture
def lancer_config(grineer_lancer: Enemy) -> EnemyConfig:
    return EnemyConfig(enemy=grineer_lancer, level=30)


# ---------------------------------------------------------------------------
# Mod pools
# ---------------------------------------------------------------------------

@pytest.fixture
def serration() -> Mod:
    return Mod(
        name="Serration", rank=10, max_rank=10,
        effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)], polarity="V",
    )


@pytest.fixture
def heavy_caliber() -> Mod:
    return Mod(
        name="Heavy Caliber", rank=10, max_rank=10,
        effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)], polarity="V",
    )


@pytest.fixture
def split_chamber() -> Mod:
    return Mod(
        name="Split Chamber", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.MULTISHOT, 0.90)], polarity="V",
    )


@pytest.fixture
def vigilante_armaments() -> Mod:
    return Mod(
        name="Vigilante Armaments", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.MULTISHOT, 0.60)],
    )


@pytest.fixture
def point_strike() -> Mod:
    return Mod(
        name="Point Strike", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.CRIT_CHANCE, 1.50)], polarity="V",
    )


@pytest.fixture
def vital_sense() -> Mod:
    return Mod(
        name="Vital Sense", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.CRIT_MULTIPLIER, 1.20)],
    )


@pytest.fixture
def stormbringer() -> Mod:
    return Mod(
        name="Stormbringer", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.ELECTRICITY)],
    )


@pytest.fixture
def infected_clip() -> Mod:
    return Mod(
        name="Infected Clip", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.TOXIN)],
    )


@pytest.fixture
def hellfire() -> Mod:
    return Mod(
        name="Hellfire", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.HEAT)],
    )


@pytest.fixture
def cryo_rounds() -> Mod:
    return Mod(
        name="Cryo Rounds", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.COLD)],
    )


@pytest.fixture
def bane_of_grineer() -> Mod:
    return Mod(
        name="Bane of Grineer", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.FACTION, 0.30)],
    )


@pytest.fixture
def speed_trigger() -> Mod:
    return Mod(
        name="Speed Trigger", rank=5, max_rank=5,
        effects=[ModEffect(ModEffectType.FIRE_RATE, 0.60)], polarity="V",
    )


@pytest.fixture
def vile_acceleration() -> Mod:
    """Multi-effect mod: +90% fire rate, -15% damage."""
    return Mod(
        name="Vile Acceleration", rank=5, max_rank=5,
        effects=[
            ModEffect(ModEffectType.FIRE_RATE, 0.90),
            ModEffect(ModEffectType.ADDITIVE_DAMAGE, -0.15),
        ],
    )


@pytest.fixture
def standard_mod_pool(
    serration, heavy_caliber, split_chamber, vigilante_armaments,
    point_strike, vital_sense, stormbringer, infected_clip,
    hellfire, cryo_rounds, bane_of_grineer, speed_trigger,
    vile_acceleration,
) -> list[Mod]:
    """A realistic mod pool for a primary weapon."""
    return [
        serration, heavy_caliber, split_chamber, vigilante_armaments,
        point_strike, vital_sense, stormbringer, infected_clip,
        hellfire, cryo_rounds, bane_of_grineer, speed_trigger,
        vile_acceleration,
    ]
