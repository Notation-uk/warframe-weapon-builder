"""
Tests targeting edge cases for 100% coverage.

These cover rare but valid code paths: combined element mods, zero-DPS weapons,
enemies with no health layers, and status-chance-dependent AoE bonuses.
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
from backend.formula.elemental_combination import combine_elements
from backend.formula.pipeline import apply_enemy_resistances, compute_dps
from backend.formula.modes import mode_aoe_clear, mode_average_ttk


class TestCombinedElementMod:
    def test_mod_that_directly_adds_combined_element(self):
        """
        Some mods (e.g., certain augments) directly add a combined element
        like Viral, rather than adding component primaries.
        These should pass through without combining further.
        """
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[(DamageType.VIRAL, 0.60)],
            base_total_damage=100.0,
        )
        assert len(result) == 1
        assert result[0][0] == DamageType.VIRAL
        assert result[0][1] == pytest.approx(60.0)

    def test_combined_element_mod_alongside_primaries(self):
        """
        A combined element mod alongside primary mods: the combined element
        doesn't interfere with primary element combination.
        """
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.VIRAL, 0.60),     # directly adds Viral
                (DamageType.HEAT, 0.90),       # standalone Heat
                (DamageType.ELECTRICITY, 0.90),  # standalone Electricity
            ],
            base_total_damage=100.0,
        )
        types = {r[0] for r in result}
        assert DamageType.VIRAL in types
        # Heat + Electricity cannot combine since only Heat and Elec are unpaired primaries
        # Actually they CAN combine → Radiation
        assert DamageType.RADIATION in types
        assert len(result) == 2


class TestAoEStatusBonus:
    def test_aoe_status_mod_increases_effective_status_chance(self, ignis_wraith, serration, lancer_config):
        """
        A status chance mod raises effective_status_chance in the breakdown.
        Ignis Wraith: 29% base + 60% mod → 29% × 1.60 = 46.4%.
        """
        status_mod = Mod(
            name="Status Mod",
            rank=5,
            max_rank=5,
            effects=[ModEffect(ModEffectType.STATUS_CHANCE, 0.60)],
        )
        result = mode_aoe_clear(
            ignis_wraith, [serration, status_mod], lancer_config, enemy_density=5.0,
        )
        assert result.breakdown.effective_status_chance == pytest.approx(0.29 * 1.60, rel=1e-6)

    def test_aoe_effective_dps_uses_total_dps(self, ignis_wraith, serration, lancer_config):
        """
        AoE effective_dps = breakdown.total_dps × targets_per_shot.
        For Ignis Wraith (no Slash), total_dps == final_dps (no proc DPS).
        """
        result = mode_aoe_clear(
            ignis_wraith, [serration], lancer_config, enemy_density=5.0,
        )
        expected = result.breakdown.total_dps * result.targets_per_shot
        assert result.effective_dps == pytest.approx(expected, rel=1e-6)


class TestZeroDPSEdgeCase:
    def test_ttk_with_zero_dps_weapon(self, lancer_config):
        """
        A weapon with zero fire rate effectively produces zero DPS.
        TTK should be infinity.
        """
        # A weapon with fire_rate=0 would hit the floor of 0.05, but let's make
        # damage_per_shot = 0 by using a weapon with zero base damage.
        zero_weapon = Weapon(
            name="Broken Weapon",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({}),
            fire_rate=1.0,
            reload_time=1.0,
            magazine_size=10,
            crit_chance=0.0,
            crit_multiplier=1.0,
            status_chance=0.0,
        )
        pool = [(lancer_config, 1.0)]
        result = mode_average_ttk(zero_weapon, [], pool)
        assert result.average_ttk == float("inf")


class TestNoHealthLayerEnemy:
    def test_enemy_with_no_health_layers(self):
        """
        An enemy with no health layers (edge case) should return damage unmodified.
        """
        empty_enemy = Enemy(
            name="Void Entity",
            faction=Faction.SENTIENT,
            base_level=1,
            health_layers=[],
        )
        config = EnemyConfig(enemy=empty_enemy, level=1)
        damage = DamageTable({DamageType.IMPACT: 100.0})
        result = apply_enemy_resistances(damage, config)
        assert result.total == pytest.approx(100.0)


class TestZeroTimeDPS:
    def test_negative_reload_time(self):
        """
        Edge case: if time_per_mag somehow ends up <= 0, DPS should return 0.
        This can only happen with a patched/broken weapon with negative reload.
        """
        weird_weapon = Weapon(
            name="Glitched",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({DamageType.IMPACT: 10.0}),
            fire_rate=1000000.0,  # extremely high fire rate
            reload_time=-999999.0,  # absurd negative reload
            magazine_size=1,
            crit_chance=0.0,
            crit_multiplier=1.0,
            status_chance=0.0,
        )
        damage = DamageTable({DamageType.IMPACT: 10.0})
        dps = compute_dps(damage, weird_weapon, [])
        # time_to_empty = 1 / 1000000 ≈ 0.000001
        # time_per_mag = 0.000001 + (-999999) < 0
        # → should return 0.0
        assert dps == 0.0
