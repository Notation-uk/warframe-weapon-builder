"""
Tests for each pipeline step function.

Uses community-verified weapon data and manually computed expected outputs.
"""

import math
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
from backend.formula.pipeline import (
    apply_base_damage,
    apply_additive_damage_mods,
    apply_multishot,
    apply_elemental_mods,
    apply_faction_mod,
    apply_critical_path,
    compute_avg_crit_multiplier,
    apply_enemy_resistances,
    compute_dps,
    run_full_pipeline,
    _scale_enemy_value,
    _scale_armour,
)


# ===========================================================================
# Step 1: Base damage
# ===========================================================================

class TestApplyBaseDamage:
    def test_returns_weapon_base_damage(self, braton_prime):
        result = apply_base_damage(braton_prime)
        assert result.values[DamageType.IMPACT] == 7.5
        assert result.values[DamageType.PUNCTURE] == 7.5
        assert result.values[DamageType.SLASH] == 10.0
        assert result.total == 25.0

    def test_pure_elemental_weapon(self, ignis_wraith):
        result = apply_base_damage(ignis_wraith)
        assert result.values[DamageType.HEAT] == 35.0
        assert result.total == 35.0

    def test_high_damage_weapon(self, rubico_prime):
        result = apply_base_damage(rubico_prime)
        assert result.total == pytest.approx(204.0)


# ===========================================================================
# Step 2: Additive damage mods
# ===========================================================================

class TestApplyAdditiveDamageMods:
    def test_serration_on_braton(self, braton_prime, serration):
        base = apply_base_damage(braton_prime)
        result, mult = apply_additive_damage_mods(base, [serration])

        # Serration = +165%, so multiplier = 1 + 1.65 = 2.65
        assert mult == pytest.approx(2.65)
        assert result.total == pytest.approx(25.0 * 2.65)
        assert result.values[DamageType.IMPACT] == pytest.approx(7.5 * 2.65)

    def test_serration_plus_heavy_caliber_are_additive(
        self, braton_prime, serration, heavy_caliber
    ):
        """Serration + Heavy Caliber should add within the same bucket."""
        base = apply_base_damage(braton_prime)
        result, mult = apply_additive_damage_mods(base, [serration, heavy_caliber])

        # 1.65 + 1.65 = 3.30, multiplier = 1 + 3.30 = 4.30
        assert mult == pytest.approx(4.30)
        assert result.total == pytest.approx(25.0 * 4.30)

    def test_no_additive_mods(self, braton_prime, split_chamber):
        base = apply_base_damage(braton_prime)
        result, mult = apply_additive_damage_mods(base, [split_chamber])
        assert mult == pytest.approx(1.0)
        assert result.total == pytest.approx(25.0)

    def test_empty_mod_list(self, braton_prime):
        base = apply_base_damage(braton_prime)
        result, mult = apply_additive_damage_mods(base, [])
        assert mult == 1.0
        assert result.total == base.total


# ===========================================================================
# Step 3: Multishot
# ===========================================================================

class TestApplyMultishot:
    def test_split_chamber(self, braton_prime, split_chamber):
        base = apply_base_damage(braton_prime)
        result, ms = apply_multishot(base, braton_prime, [split_chamber])

        # Base multishot = 1.0, Split Chamber = +0.90 → effective = 1.0 × 1.90 = 1.90
        assert ms == pytest.approx(1.90)
        assert result.total == pytest.approx(25.0 * 1.90)

    def test_stacked_multishot(self, braton_prime, split_chamber, vigilante_armaments):
        base = apply_base_damage(braton_prime)
        result, ms = apply_multishot(base, braton_prime, [split_chamber, vigilante_armaments])

        # 0.90 + 0.60 = 1.50 → effective = 1.0 × 2.50 = 2.50
        assert ms == pytest.approx(2.50)

    def test_no_multishot_mods(self, braton_prime, serration):
        base = apply_base_damage(braton_prime)
        result, ms = apply_multishot(base, braton_prime, [serration])
        assert ms == pytest.approx(1.0)


# ===========================================================================
# Step 4: Elemental mods
# ===========================================================================

class TestApplyElementalMods:
    def test_single_elemental_adds_to_table(self, braton_prime, stormbringer):
        """90% Electricity mod on Braton: adds 25 × 0.90 = 22.5 Electricity."""
        base = apply_base_damage(braton_prime)
        result = apply_elemental_mods(base, braton_prime, [stormbringer])

        assert DamageType.ELECTRICITY in result.values
        assert result.values[DamageType.ELECTRICITY] == pytest.approx(25.0 * 0.90)
        # IPS damage unchanged
        assert result.values[DamageType.IMPACT] == pytest.approx(7.5)

    def test_two_elementals_combine(self, braton_prime, stormbringer, infected_clip):
        """Electricity + Toxin = Corrosive."""
        base = apply_base_damage(braton_prime)
        result = apply_elemental_mods(base, braton_prime, [stormbringer, infected_clip])

        assert DamageType.CORROSIVE in result.values
        # Both 90% of 25 = 22.5 each → Corrosive = 45.0
        assert result.values[DamageType.CORROSIVE] == pytest.approx(45.0)
        assert DamageType.ELECTRICITY not in result.values
        assert DamageType.TOXIN not in result.values

    def test_elemental_on_modded_base(self, braton_prime, serration, stormbringer):
        """Elemental damage is calculated off the modded base (after Serration)."""
        base = apply_base_damage(braton_prime)
        after_serration, _ = apply_additive_damage_mods(base, [serration])
        result = apply_elemental_mods(after_serration, braton_prime, [stormbringer])

        modded_total = 25.0 * 2.65  # = 66.25
        expected_elec = modded_total * 0.90  # = 59.625
        assert result.values[DamageType.ELECTRICITY] == pytest.approx(expected_elec)

    def test_no_elemental_mods_unchanged(self, braton_prime, serration):
        base = apply_base_damage(braton_prime)
        result = apply_elemental_mods(base, braton_prime, [serration])
        assert result.total == base.total

    def test_innate_heat_weapon_heat_mod(self, ignis_wraith, hellfire):
        """
        Ignis Wraith has innate Heat. Adding Hellfire (+90% Heat):
        The Heat mod adds 35 × 0.90 = 31.5 Heat to existing 35 Heat.
        """
        base = apply_base_damage(ignis_wraith)
        result = apply_elemental_mods(base, ignis_wraith, [hellfire])

        # Ignis has innate Heat (primary element). Adding a Heat mod:
        # The combination engine treats this as feeding into existing Heat.
        # Since Heat is a primary element (not combined), it just adds damage.
        assert DamageType.HEAT in result.values
        expected = 35.0 + 35.0 * 0.90  # 35 innate + 31.5 from mod
        assert result.values[DamageType.HEAT] == pytest.approx(expected)

    def test_physical_damage_mod_scales_off_existing_type(self, braton_prime):
        """
        +90% Impact mod on Braton Prime (7.5 Impact): adds 7.5 × 0.90 = 6.75 Impact.
        Does NOT add 22.5 × 0.90 based on total damage.
        """
        impact_mod = Mod(
            name="Rupture",
            rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.IMPACT)],
        )
        base = apply_base_damage(braton_prime)
        result = apply_elemental_mods(base, braton_prime, [impact_mod])

        # Only scales off the existing 7.5 Impact, not total 25 damage
        expected_impact = 7.5 + 7.5 * 0.90  # 7.5 + 6.75 = 14.25
        assert result.values[DamageType.IMPACT] == pytest.approx(expected_impact)
        # Total should only increase by 6.75 (not 22.5)
        assert result.total == pytest.approx(base.total + 6.75)

    def test_physical_damage_mod_zero_on_missing_type(self):
        """
        +165% Impact mod on a weapon with 0 Impact (e.g. Arca Plasmor / pure Radiation):
        adds 0 damage. The mod is useless on this weapon.
        """
        radiation_weapon = Weapon(
            name="Arca Plasmor",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({DamageType.RADIATION: 200.0}),
            fire_rate=1.0,
            reload_time=2.0,
            magazine_size=10,
            crit_chance=0.20,
            crit_multiplier=1.5,
            status_chance=0.28,
        )
        impact_mod = Mod(
            name="Disruptor",
            rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ELEMENTAL, 1.65, DamageType.IMPACT)],
        )
        base = apply_base_damage(radiation_weapon)
        result = apply_elemental_mods(base, radiation_weapon, [impact_mod])

        # No Impact on weapon → mod contributes 0
        assert DamageType.IMPACT not in result.values
        assert result.total == pytest.approx(base.total)


# ===========================================================================
# Step 5: Faction mod
# ===========================================================================

class TestApplyFactionMod:
    def test_bane_of_grineer(self, bane_of_grineer):
        damage = DamageTable({DamageType.IMPACT: 100.0, DamageType.SLASH: 50.0})
        result, mult = apply_faction_mod(damage, [bane_of_grineer])

        assert mult == pytest.approx(1.30)
        assert result.total == pytest.approx(150.0 * 1.30)

    def test_primed_bane(self, primed_bane_of_grineer):
        damage = DamageTable({DamageType.IMPACT: 100.0})
        result, mult = apply_faction_mod(damage, [primed_bane_of_grineer])

        assert mult == pytest.approx(1.55)
        assert result.total == pytest.approx(155.0)

    def test_no_faction_mod(self, serration):
        damage = DamageTable({DamageType.IMPACT: 100.0})
        result, mult = apply_faction_mod(damage, [serration])

        assert mult == 1.0
        assert result.total == 100.0

    def test_faction_mod_double_dip_position(
        self, braton_prime, serration, split_chamber, bane_of_grineer
    ):
        """
        Faction mod multiplies the already-combined total from all prior buckets.
        This is the "double dip" — it benefits from every prior multiplier.

        Braton Prime:
            base = 25
            × Serration (2.65) = 66.25
            × multishot (1.90) = 125.875
            × Bane (1.30) = 163.6375

        Without Bane: 125.875
        With Bane: 163.6375 (30% more of the ALREADY-MULTIPLIED total)
        """
        base = apply_base_damage(braton_prime)
        after_serr, _ = apply_additive_damage_mods(base, [serration])
        after_ms, _ = apply_multishot(after_serr, braton_prime, [split_chamber])
        after_faction, fac_mult = apply_faction_mod(after_ms, [bane_of_grineer])

        expected_pre_faction = 25.0 * 2.65 * 1.90
        assert after_ms.total == pytest.approx(expected_pre_faction)
        assert after_faction.total == pytest.approx(expected_pre_faction * 1.30)


# ===========================================================================
# Step 6: Critical path
# ===========================================================================

class TestCriticalPath:
    def test_basic_crit_below_100(self, braton_prime):
        """
        Braton Prime: 12% crit chance, 2.0× multiplier.
        No crit mods: avg = (1 - 0.12) × 1.0 + 0.12 × 2.0 = 0.88 + 0.24 = 1.12
        """
        avg = compute_avg_crit_multiplier(0.12, 2.0, [])
        assert avg == pytest.approx(1.12)

    def test_with_point_strike(self, rubico_prime, point_strike):
        """
        Rubico Prime: 38% base CC, 3.0× CM.
        Point Strike: +150% CC → total CC = 0.38 × 2.50 = 0.95 (still < 100%)
        avg = (1 - 0.95) × 1.0 + 0.95 × 3.0 = 0.05 + 2.85 = 2.90
        """
        avg = compute_avg_crit_multiplier(0.38, 3.0, [point_strike])
        assert avg == pytest.approx(2.90)

    def test_orange_crit_tier(self):
        """
        Test with crit chance > 100% (orange crits).
        CC = 1.50, CM = 3.0
        tier = 1, fractional = 0.50
        lower = 1 + 1 × (3.0 - 1) = 3.0 (guaranteed yellow)
        upper = 1 + 2 × (3.0 - 1) = 5.0 (orange)
        avg = 0.50 × 3.0 + 0.50 × 5.0 = 4.0
        """
        avg = compute_avg_crit_multiplier(1.50, 3.0, [])
        # Wait — the function takes BASE cc and mods, so need to construct
        # a scenario where modded CC exceeds 100%.
        # Use base CC = 0.60, +150% from mod = 0.60 × 2.50 = 1.50
        point_strike = Mod(
            name="Point Strike", rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.CRIT_CHANCE, 1.50)],
        )
        avg = compute_avg_crit_multiplier(0.60, 3.0, [point_strike])
        # total_cc = 0.60 × 2.50 = 1.50
        # tier=1, frac=0.50, lower=3.0, upper=5.0, avg=4.0
        assert avg == pytest.approx(4.0)

    def test_red_crit_tier(self):
        """
        Test red crits (CC > 200%).
        base CC = 0.50, mod = +350% → total CC = 0.50 × 4.50 = 2.25
        CM = 2.0
        tier=2, frac=0.25
        lower = 1 + 2 × (2.0 - 1) = 3.0
        upper = 1 + 3 × (2.0 - 1) = 4.0
        avg = 0.75 × 3.0 + 0.25 × 4.0 = 2.25 + 1.0 = 3.25
        """
        big_cc_mod = Mod(
            name="Big CC Mod", rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.CRIT_CHANCE, 3.50)],
        )
        avg = compute_avg_crit_multiplier(0.50, 2.0, [big_cc_mod])
        assert avg == pytest.approx(3.25)

    def test_zero_crit_chance(self):
        avg = compute_avg_crit_multiplier(0.0, 2.0, [])
        assert avg == 1.0

    def test_vital_sense_multiplier(self, rubico_prime, point_strike, vital_sense):
        """
        Rubico: 38% CC, 3.0× CM.
        Point Strike: +150% CC → total CC = 0.38 × 2.50 = 0.95
        Vital Sense: +120% CM → total CM = 3.0 × 2.20 = 6.60
        avg = (1 - 0.95) × 1.0 + 0.95 × 6.60 = 0.05 + 6.27 = 6.32
        """
        avg = compute_avg_crit_multiplier(0.38, 3.0, [point_strike, vital_sense])
        assert avg == pytest.approx(6.32)

    def test_apply_critical_path_scales_damage(self, braton_prime):
        damage = DamageTable({DamageType.IMPACT: 100.0})
        result, avg = apply_critical_path(damage, braton_prime, [])

        # Braton: 12% CC, 2.0× CM → avg = 1.12
        assert avg == pytest.approx(1.12)
        assert result.total == pytest.approx(112.0)


# ===========================================================================
# Step 7: Enemy resistances
# ===========================================================================

class TestEnemyResistances:
    def test_grineer_lancer_slash_bonus(self, lancer_config):
        """
        Grineer Lancer: Cloned Flesh health, Ferrite Armour.
        Slash has +25% bonus vs Cloned Flesh.
        """
        damage = DamageTable({DamageType.SLASH: 100.0})
        result = apply_enemy_resistances(damage, lancer_config)

        # Cloned Flesh: Slash +25% → damage × 1.25
        # Then Ferrite Armour DR with Slash -15% vs Ferrite:
        #   effective_armour = scaled_armour × (1 - (-0.15)) = armour × 1.15
        #   DR = 300 / (300 + effective_armour)
        # So result should be 100 × 1.25 × DR
        assert result.total > 0
        assert result.values[DamageType.SLASH] > 0

    def test_corpus_shields_impact_bonus(self, crewman_config):
        """
        Corpus Crewman has shields. Impact has +50% bonus vs Shields.
        """
        damage = DamageTable({DamageType.IMPACT: 100.0})
        result = apply_enemy_resistances(damage, crewman_config)

        # Shield: Impact +50% → 100 × 1.50 = 150
        # No armour DR because shields are the target layer.
        assert result.values[DamageType.IMPACT] == pytest.approx(150.0)

    def test_corpus_shield_magnetic_bonus(self, crewman_config):
        """Magnetic has +75% bonus vs Shields."""
        damage = DamageTable({DamageType.MAGNETIC: 100.0})
        result = apply_enemy_resistances(damage, crewman_config)
        assert result.values[DamageType.MAGNETIC] == pytest.approx(175.0)

    def test_ferrite_armour_dr(self, lancer_config):
        """
        Test armour damage reduction on a Grineer Lancer at level 30.
        Base armour: 100, base level: 1, current level: 30.
        scaled_armour = 100 × (1 + (29)² × 0.015) = 100 × (1 + 12.615) = 1361.5

        Using neutral damage type (Heat, which has 0 mod vs both Cloned Flesh
        and Ferrite Armour):
        Health mod: Heat has +25% vs Cloned Flesh → damage × 1.25
        Armour mod: Heat has 0% vs Ferrite → effective_armour = 1361.5
        DR = 300 / (300 + 1361.5) = 300 / 1661.5 ≈ 0.18055
        Final: 100 × 1.25 × 0.18055 ≈ 22.57
        """
        damage = DamageTable({DamageType.HEAT: 100.0})
        result = apply_enemy_resistances(damage, lancer_config)

        scaled_armour = 100.0 * (1.0 + (29 ** 2) * 0.015)
        dr = 300.0 / (300.0 + scaled_armour)
        expected = 100.0 * 1.25 * dr  # +25% vs Cloned Flesh, 0% vs Ferrite
        assert result.values[DamageType.HEAT] == pytest.approx(expected, rel=1e-3)

    def test_corrosive_vs_ferrite(self, lancer_config):
        """
        Corrosive has +75% vs Ferrite Armour.
        This REDUCES effective armour: eff_armour = armour × (1 - 0.75) = armour × 0.25
        """
        damage = DamageTable({DamageType.CORROSIVE: 100.0})
        result = apply_enemy_resistances(damage, lancer_config)

        scaled_armour = 100.0 * (1.0 + (29 ** 2) * 0.015)
        eff_armour = scaled_armour * (1.0 - 0.75)  # Corrosive +75% vs Ferrite
        dr = 300.0 / (300.0 + eff_armour)
        # Corrosive vs Cloned Flesh: 0% modifier
        expected = 100.0 * 1.0 * dr
        assert result.values[DamageType.CORROSIVE] == pytest.approx(expected, rel=1e-3)

    def test_steel_path_armour_multiplier(self, grineer_lancer):
        """Steel Path multiplies base armour by 2.5 before level scaling."""
        sp_config = EnemyConfig(enemy=grineer_lancer, level=30, steel_path=True)
        normal_config = EnemyConfig(enemy=grineer_lancer, level=30, steel_path=False)

        damage = DamageTable({DamageType.IMPACT: 100.0})
        result_sp = apply_enemy_resistances(damage, sp_config)
        result_normal = apply_enemy_resistances(damage, normal_config)

        # SP should do less damage (more armour DR).
        assert result_sp.total < result_normal.total


class TestEnemyScaling:
    def test_no_scaling_at_base_level(self):
        result = _scale_enemy_value(100.0, base_level=1, current_level=1)
        assert result == 100.0

    def test_scaling_at_higher_level(self):
        # level 31, base 1 → diff = 30
        # 100 × (1 + 900 × 0.015) = 100 × 14.5 = 1450
        result = _scale_enemy_value(100.0, base_level=1, current_level=31)
        assert result == pytest.approx(1450.0)

    def test_steel_path_armour_scaling(self):
        # SP: base × 2.5, then level scale
        result = _scale_armour(100.0, base_level=1, current_level=1, steel_path=True)
        assert result == pytest.approx(250.0)

        result = _scale_armour(100.0, base_level=1, current_level=1, steel_path=False)
        assert result == pytest.approx(100.0)


# ===========================================================================
# Step 8: DPS
# ===========================================================================

class TestComputeDPS:
    def test_braton_prime_base_dps(self, braton_prime):
        """
        Braton Prime with no mods:
        damage per shot = 25
        fire rate = 9.17
        magazine = 75
        reload = 2.15

        total_dmg_per_mag = 25 × 75 = 1875
        time_to_empty = 75 / 9.17 ≈ 8.178
        time_per_mag = 8.178 + 2.15 = 10.328
        sustained_dps = 1875 / 10.328 ≈ 181.56
        """
        damage = DamageTable({DamageType.IMPACT: 7.5, DamageType.PUNCTURE: 7.5, DamageType.SLASH: 10.0})
        dps = compute_dps(damage, braton_prime, [])

        expected = 1875.0 / (75.0 / 9.17 + 2.15)
        assert dps == pytest.approx(expected, rel=1e-3)

    def test_fire_rate_mod(self, braton_prime, speed_trigger):
        damage = apply_base_damage(braton_prime)
        dps_no_mod = compute_dps(damage, braton_prime, [])
        dps_with_mod = compute_dps(damage, braton_prime, [speed_trigger])

        # Speed Trigger +60% fire rate should increase DPS.
        assert dps_with_mod > dps_no_mod

    def test_rubico_prime_dps(self, rubico_prime):
        """
        Rubico Prime: 204 base, 3.67 fire rate, mag 5, reload 2.0
        total_dmg_per_mag = 204 × 5 = 1020
        time_to_empty = 5 / 3.67 ≈ 1.362
        time_per_mag = 1.362 + 2.0 = 3.362
        dps = 1020 / 3.362 ≈ 303.39
        """
        damage = apply_base_damage(rubico_prime)
        dps = compute_dps(damage, rubico_prime, [])

        expected = 1020.0 / (5.0 / 3.67 + 2.0)
        assert dps == pytest.approx(expected, rel=1e-3)


# ===========================================================================
# Full pipeline integration
# ===========================================================================

class TestFullPipeline:
    def test_braton_with_serration_and_split_chamber(
        self, braton_prime, serration, split_chamber
    ):
        """
        Full pipeline with Serration + Split Chamber on Braton Prime.
        No enemy, no faction mod.

        base = 25
        × Serration (2.65) = 66.25
        × Split Chamber (1.90) = 125.875
        × crit avg (1.12) = 140.98
        """
        mods = [serration, split_chamber]
        final, breakdown = run_full_pipeline(braton_prime, mods)

        assert breakdown.additive_multiplier == pytest.approx(2.65)
        assert breakdown.multishot_multiplier == pytest.approx(1.90)
        assert breakdown.avg_crit_multiplier == pytest.approx(1.12)
        assert final.total == pytest.approx(25.0 * 2.65 * 1.90 * 1.12, rel=1e-3)

    def test_rubico_eidolon_build(
        self, rubico_prime, serration, split_chamber, point_strike, vital_sense
    ):
        """
        Rubico Prime Eidolon build: Serration + Split Chamber + Point Strike + Vital Sense.

        base = 204
        × Serration (2.65) = 540.6
        × Split Chamber (1.90) = 1027.14
        × crit: CC = 0.38 × 2.50 = 0.95, CM = 3.0 × 2.20 = 6.60
                 avg = 0.05 × 1.0 + 0.95 × 6.60 = 6.32
        total = 1027.14 × 6.32 = 6491.52
        """
        mods = [serration, split_chamber, point_strike, vital_sense]
        final, breakdown = run_full_pipeline(rubico_prime, mods)

        expected = 204.0 * 2.65 * 1.90 * 6.32
        assert final.total == pytest.approx(expected, rel=1e-3)

    def test_pipeline_with_enemy(
        self, braton_prime, serration, lancer_config
    ):
        """Pipeline with enemy should produce lower damage due to armour DR."""
        mods = [serration]
        final_no_enemy, _ = run_full_pipeline(braton_prime, mods)
        final_with_enemy, _ = run_full_pipeline(braton_prime, mods, lancer_config)

        assert final_with_enemy.total < final_no_enemy.total
        assert final_with_enemy.total > 0

    def test_pipeline_breakdown_populated(
        self, braton_prime, serration, split_chamber
    ):
        """All breakdown fields should be populated."""
        mods = [serration, split_chamber]
        _, breakdown = run_full_pipeline(braton_prime, mods)

        assert breakdown.base_damage.total > 0
        assert breakdown.after_additive_mods.total > 0
        assert breakdown.after_multishot.total > 0
        assert breakdown.after_elementals.total > 0
        assert breakdown.after_faction.total > 0
        assert breakdown.after_crits.total > 0
        assert breakdown.final_dps > 0
