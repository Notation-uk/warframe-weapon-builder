"""
Test fixtures for the formula engine.

Uses real Warframe weapon/mod/enemy data for community-verified test cases.
All values sourced from the Warframe Wiki and community tools.
"""

import pytest

from backend.formula.types import (
    DamageTable,
    DamageType,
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


# ===========================================================================
# Weapons (community-verified base stats)
# ===========================================================================

@pytest.fixture
def braton_prime() -> Weapon:
    """
    Braton Prime — a classic mid-tier primary rifle.
    Source: https://warframe.fandom.com/wiki/Braton_Prime

    Base damage: 7.5 Impact, 7.5 Puncture, 10 Slash = 25 total
    Fire rate: 9.17
    Crit chance: 12%
    Crit multiplier: 2.0x
    Status chance: 26%
    Magazine: 75
    Reload: 2.15s
    """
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
def rubico_prime() -> Weapon:
    """
    Rubico Prime — the Eidolon hunting meta sniper rifle.
    Source: https://warframe.fandom.com/wiki/Rubico_Prime

    Base damage: 20.4 Impact, 170 Puncture, 13.6 Slash = 204 total
    Fire rate: 3.67 (semi-auto, but this is the fire rate stat)
    Crit chance: 38%
    Crit multiplier: 3.0x
    Status chance: 16%
    Magazine: 5
    Reload: 2.0s
    """
    return Weapon(
        name="Rubico Prime",
        weapon_type=WeaponType.PRIMARY,
        base_damage=DamageTable({
            DamageType.IMPACT: 20.4,
            DamageType.PUNCTURE: 170.0,
            DamageType.SLASH: 13.6,
        }),
        fire_rate=3.67,
        reload_time=2.0,
        magazine_size=5,
        crit_chance=0.38,
        crit_multiplier=3.0,
        status_chance=0.16,
    )


@pytest.fixture
def ignis_wraith() -> Weapon:
    """
    Ignis Wraith — AoE flamethrower, meta for map clearing.
    Source: https://warframe.fandom.com/wiki/Ignis_Wraith

    Base damage: 35 Heat (pure elemental weapon — no IPS)
    Fire rate: 8.0
    Crit chance: 17%
    Crit multiplier: 2.5x
    Status chance: 29%
    Magazine: 200
    Reload: 1.7s
    AoE radius: 5m (beam chaining / explosion radius)
    """
    return Weapon(
        name="Ignis Wraith",
        weapon_type=WeaponType.PRIMARY,
        base_damage=DamageTable({
            DamageType.HEAT: 35.0,
        }),
        fire_rate=8.0,
        reload_time=1.7,
        magazine_size=200,
        crit_chance=0.17,
        crit_multiplier=2.5,
        status_chance=0.29,
        aoe_radius=5.0,
    )


# ===========================================================================
# Mods (community-verified values at max rank)
# ===========================================================================

@pytest.fixture
def serration() -> Mod:
    """Serration — +165% base damage (max rank 10)."""
    return Mod(
        name="Serration",
        rank=10,
        max_rank=10,
        effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)],
        polarity="V",
    )


@pytest.fixture
def split_chamber() -> Mod:
    """Split Chamber — +90% multishot."""
    return Mod(
        name="Split Chamber",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.MULTISHOT, 0.90)],
        polarity="V",
    )


@pytest.fixture
def vigilante_armaments() -> Mod:
    """Vigilante Armaments — +60% multishot."""
    return Mod(
        name="Vigilante Armaments",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.MULTISHOT, 0.60)],
    )


@pytest.fixture
def point_strike() -> Mod:
    """Point Strike — +150% crit chance."""
    return Mod(
        name="Point Strike",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.CRIT_CHANCE, 1.50)],
        polarity="V",
    )


@pytest.fixture
def vital_sense() -> Mod:
    """Vital Sense — +120% crit multiplier."""
    return Mod(
        name="Vital Sense",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.CRIT_MULTIPLIER, 1.20)],
    )


@pytest.fixture
def stormbringer() -> Mod:
    """Stormbringer — +90% Electricity."""
    return Mod(
        name="Stormbringer",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.ELECTRICITY)],
    )


@pytest.fixture
def infected_clip() -> Mod:
    """Infected Clip — +90% Toxin."""
    return Mod(
        name="Infected Clip",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.TOXIN)],
    )


@pytest.fixture
def hellfire() -> Mod:
    """Hellfire — +90% Heat."""
    return Mod(
        name="Hellfire",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.HEAT)],
    )


@pytest.fixture
def cryo_rounds() -> Mod:
    """Cryo Rounds — +90% Cold."""
    return Mod(
        name="Cryo Rounds",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.COLD)],
    )


@pytest.fixture
def bane_of_grineer() -> Mod:
    """Bane of Grineer — +30% faction damage (max rank)."""
    return Mod(
        name="Bane of Grineer",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.FACTION, 0.30)],
    )


@pytest.fixture
def primed_bane_of_grineer() -> Mod:
    """Primed Bane of Grineer — +55% faction damage."""
    return Mod(
        name="Primed Bane of Grineer",
        rank=10,
        max_rank=10,
        effects=[ModEffect(ModEffectType.FACTION, 0.55)],
    )


@pytest.fixture
def speed_trigger() -> Mod:
    """Speed Trigger — +60% fire rate."""
    return Mod(
        name="Speed Trigger",
        rank=5,
        max_rank=5,
        effects=[ModEffect(ModEffectType.FIRE_RATE, 0.60)],
    )


@pytest.fixture
def heavy_caliber() -> Mod:
    """Heavy Caliber — +165% damage (additive with Serration)."""
    return Mod(
        name="Heavy Caliber",
        rank=10,
        max_rank=10,
        effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)],
        polarity="V",
    )


# ===========================================================================
# Enemies
# ===========================================================================

@pytest.fixture
def grineer_lancer() -> Enemy:
    """
    Grineer Lancer — basic Grineer infantry.
    Source: https://warframe.fandom.com/wiki/Lancer

    Health: 100 Cloned Flesh
    Armour: 100 Ferrite
    Base level: 1
    """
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
def corpus_crewman() -> Enemy:
    """
    Corpus Crewman — basic Corpus infantry.
    Source: https://warframe.fandom.com/wiki/Crewman

    Shields: 150 Shield
    Health: 100 Flesh
    Base level: 1
    """
    return Enemy(
        name="Corpus Crewman",
        faction=Faction.CORPUS,
        base_level=1,
        health_layers=[
            EnemyHealthLayer(HealthType.SHIELD, 150.0),
            EnemyHealthLayer(HealthType.FLESH, 100.0),
        ],
    )


@pytest.fixture
def corrupted_heavy_gunner() -> Enemy:
    """
    Corrupted Heavy Gunner — tanky armoured enemy used for endurance testing.
    Source: https://warframe.fandom.com/wiki/Corrupted_Heavy_Gunner

    Health: 300 Cloned Flesh
    Armour: 500 Ferrite
    Base level: 8
    """
    return Enemy(
        name="Corrupted Heavy Gunner",
        faction=Faction.CORRUPTED,
        base_level=8,
        health_layers=[
            EnemyHealthLayer(HealthType.FERRITE_ARMOUR, 500.0),
            EnemyHealthLayer(HealthType.CLONED_FLESH, 300.0),
        ],
    )


# ===========================================================================
# Enemy Configs
# ===========================================================================

@pytest.fixture
def lancer_config(grineer_lancer: Enemy) -> EnemyConfig:
    return EnemyConfig(enemy=grineer_lancer, level=30)


@pytest.fixture
def lancer_sp_config(grineer_lancer: Enemy) -> EnemyConfig:
    return EnemyConfig(enemy=grineer_lancer, level=130, steel_path=True)


@pytest.fixture
def crewman_config(corpus_crewman: Enemy) -> EnemyConfig:
    return EnemyConfig(enemy=corpus_crewman, level=30)


@pytest.fixture
def heavy_gunner_config(corrupted_heavy_gunner: Enemy) -> EnemyConfig:
    return EnemyConfig(enemy=corrupted_heavy_gunner, level=100)
