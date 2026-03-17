"""
Tests for status proc DPS (Step 9 of the pipeline).

Covers:
- compute_status_proc_dps() directly
- run_full_pipeline() breakdown fields
- Viral multiplier logic
- Slash proc DPS math
"""

import pytest

from backend.formula.pipeline import compute_status_proc_dps, run_full_pipeline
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
# compute_status_proc_dps — unit tests
# ===========================================================================

class TestSlashProcDps:
    def test_no_slash_damage_gives_zero_proc_dps(self, ignis_wraith, lancer_config):
        """Pure Heat weapon has no Slash → proc DPS is 0."""
        heat_table = DamageTable({DamageType.HEAT: 100.0})
        slash_proc_dps, _, _, _ = compute_status_proc_dps(
            ignis_wraith, [], heat_table, heat_table, lancer_config,
        )
        assert slash_proc_dps == 0.0

    def test_zero_status_chance_gives_zero_proc_dps(self, braton_prime, lancer_config):
        """Weapon with zero status chance cannot trigger procs."""
        no_status_weapon = Weapon(
            name="No Status",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({DamageType.SLASH: 100.0}),
            fire_rate=5.0,
            reload_time=2.0,
            magazine_size=30,
            crit_chance=0.0,
            crit_multiplier=1.5,
            status_chance=0.0,
        )
        slash_table = DamageTable({DamageType.SLASH: 100.0})
        slash_proc_dps, _, _, _ = compute_status_proc_dps(
            no_status_weapon, [], slash_table, slash_table, None,
        )
        assert slash_proc_dps == 0.0

    def test_slash_proc_dps_positive_for_slash_weapon(self, braton_prime, lancer_config):
        """Braton Prime has Slash and 26% status — should produce proc DPS."""
        slash_table = DamageTable({DamageType.SLASH: 100.0})
        slash_proc_dps, _, _, _ = compute_status_proc_dps(
            braton_prime, [], slash_table, slash_table, lancer_config,
        )
        assert slash_proc_dps > 0.0

    def test_slash_proc_dps_formula(self, braton_prime, lancer_config):
        """
        Verify the proc DPS formula directly.

        proc_dmg_per_trigger = status × slash_fraction × slash_per_trigger × 2.1
        sustained_rate = mag / (mag / fire_rate + reload)
        slash_proc_dps = proc_dmg_per_trigger × sustained_rate
        """
        # 100% Slash damage table so slash_fraction = 1.0
        slash_table = DamageTable({DamageType.SLASH: 200.0})

        slash_proc_dps, _, _, effective_status = compute_status_proc_dps(
            braton_prime, [], slash_table, slash_table, None,
        )

        # Manually compute expected value
        status = braton_prime.status_chance  # 0.26
        slash_fraction = 1.0  # all damage is Slash
        slash_per_trigger = 200.0
        proc_dmg = status * slash_fraction * slash_per_trigger * 2.1  # 0.26 × 1.0 × 200 × 2.1

        mag = braton_prime.magazine_size   # 75
        fire_rate = braton_prime.fire_rate  # 9.17
        reload = braton_prime.reload_time   # 2.15
        sustained_rate = mag / (mag / fire_rate + reload)
        expected = proc_dmg * sustained_rate

        assert slash_proc_dps == pytest.approx(expected, rel=1e-6)

    def test_status_mod_increases_proc_dps(self, braton_prime, lancer_config):
        """Adding a status chance mod should increase proc DPS."""
        slash_table = DamageTable({DamageType.SLASH: 100.0})

        status_mod = Mod(
            name="Thermite Rounds",
            rank=5,
            max_rank=5,
            effects=[ModEffect(ModEffectType.STATUS_CHANCE, 0.60)],
        )

        base_dps, _, _, base_status = compute_status_proc_dps(
            braton_prime, [], slash_table, slash_table, None,
        )
        modded_dps, _, _, modded_status = compute_status_proc_dps(
            braton_prime, [status_mod], slash_table, slash_table, None,
        )

        assert modded_status > base_status
        assert modded_dps > base_dps

    def test_slash_fraction_based_on_after_elementals(self, braton_prime, lancer_config):
        """
        Slash fraction uses the damage table after elementals (not after crits).
        Mixed damage table: 50 Slash + 50 Toxin → slash_fraction = 0.5.
        """
        after_elem = DamageTable({DamageType.SLASH: 50.0, DamageType.TOXIN: 50.0})
        # after_crits scaled up by crit multiplier, but still only Slash part triggers procs
        after_crits = DamageTable({DamageType.SLASH: 100.0, DamageType.TOXIN: 100.0})

        slash_proc_dps, _, _, _ = compute_status_proc_dps(
            braton_prime, [], after_elem, after_crits, None,
        )

        # Ranged weapon: proc_base = after_elementals (not after_crits).
        # Expected: status × (slash_elem / total_elem) × slash_elem × 2.1 × sustained_rate
        status = braton_prime.status_chance  # 0.26
        slash_after_elem = 50.0
        total_after_elem = 100.0
        slash_fraction = slash_after_elem / total_after_elem  # 0.5
        proc_dmg = status * slash_fraction * slash_after_elem * 2.1

        mag = braton_prime.magazine_size
        fire_rate = braton_prime.fire_rate
        reload = braton_prime.reload_time
        sustained_rate = mag / (mag / fire_rate + reload)
        expected = proc_dmg * sustained_rate

        assert slash_proc_dps == pytest.approx(expected, rel=1e-6)


# ===========================================================================
# Viral multiplier logic
# ===========================================================================

class TestViralMultiplier:
    def test_viral_multiplier_3_25_on_unshielded_enemy(self, braton_prime, lancer_config):
        """Viral damage against an unshielded enemy → ×3.25."""
        viral_table = DamageTable({DamageType.VIRAL: 100.0})
        _, _, viral_mult, _ = compute_status_proc_dps(
            braton_prime, [], viral_table, viral_table, lancer_config,
        )
        assert viral_mult == pytest.approx(3.25)

    def test_viral_multiplier_1_0_on_shielded_enemy(self, braton_prime, corpus_crewman):
        """Viral does NOT amplify damage against a shielded enemy."""
        crewman_config = EnemyConfig(enemy=corpus_crewman, level=30)
        viral_table = DamageTable({DamageType.VIRAL: 100.0})
        _, _, viral_mult, _ = compute_status_proc_dps(
            braton_prime, [], viral_table, viral_table, crewman_config,
        )
        assert viral_mult == pytest.approx(1.0)

    def test_no_viral_damage_gives_multiplier_1_0(self, braton_prime, lancer_config):
        """Without Viral damage in the table, viral_multiplier stays 1.0."""
        heat_table = DamageTable({DamageType.HEAT: 100.0})
        _, _, viral_mult, _ = compute_status_proc_dps(
            braton_prime, [], heat_table, heat_table, lancer_config,
        )
        assert viral_mult == pytest.approx(1.0)

    def test_viral_multiplier_1_0_when_no_enemy_config(self, braton_prime):
        """Without an enemy config, viral multiplier is always 1.0."""
        viral_table = DamageTable({DamageType.VIRAL: 100.0})
        _, _, viral_mult, _ = compute_status_proc_dps(
            braton_prime, [], viral_table, viral_table, None,
        )
        assert viral_mult == pytest.approx(1.0)


# ===========================================================================
# run_full_pipeline breakdown integration
# ===========================================================================

class TestPipelineBreakdownFields:
    def test_breakdown_total_dps_formula(self, braton_prime, lancer_config):
        """total_dps == (final_dps + proc_dps) × viral_multiplier."""
        _, breakdown = run_full_pipeline(braton_prime, [], lancer_config)
        expected = (breakdown.final_dps + breakdown.proc_dps) * breakdown.viral_multiplier
        assert breakdown.total_dps == pytest.approx(expected, rel=1e-6)

    def test_breakdown_effective_status_chance_populated(self, braton_prime, lancer_config):
        """effective_status_chance is set on the breakdown."""
        _, breakdown = run_full_pipeline(braton_prime, [], lancer_config)
        # Braton Prime has 26% base status, no mods → effective = 0.26
        assert breakdown.effective_status_chance == pytest.approx(0.26, rel=1e-6)

    def test_breakdown_slash_proc_dps_zero_for_no_slash_weapon(self, ignis_wraith, lancer_config):
        """Pure Heat weapon has no Slash → slash_proc_dps is 0 in breakdown."""
        _, breakdown = run_full_pipeline(ignis_wraith, [], lancer_config)
        assert breakdown.slash_proc_dps == pytest.approx(0.0)

    def test_breakdown_total_dps_exceeds_final_dps_with_slash(self, braton_prime, lancer_config):
        """
        For Braton Prime (which has Slash), total_dps should exceed final_dps
        because proc_dps is added.
        """
        _, breakdown = run_full_pipeline(braton_prime, [], lancer_config)
        assert breakdown.total_dps > breakdown.final_dps

    def test_breakdown_viral_plus_slash_synergy(self, braton_prime, grineer_lancer):
        """
        Viral + Slash combo: proc_dps > 0 AND viral_multiplier = 3.25 on health target.
        total_dps should be substantially higher than final_dps.
        """
        cryo_rounds = Mod(
            name="Cryo Rounds",
            rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.COLD)],
        )
        infected_clip = Mod(
            name="Infected Clip",
            rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ELEMENTAL, 0.90, DamageType.TOXIN)],
        )
        config = EnemyConfig(enemy=grineer_lancer, level=30)
        mods = [cryo_rounds, infected_clip]

        _, breakdown = run_full_pipeline(braton_prime, mods, config)

        # Viral should be in the damage table → multiplier 3.25
        assert breakdown.viral_multiplier == pytest.approx(3.25)
        # Braton Prime still has Slash → proc_dps should be positive
        assert breakdown.slash_proc_dps > 0.0
        # total_dps >> final_dps due to ×3.25 Viral
        assert breakdown.total_dps > breakdown.final_dps * 3.0


# ===========================================================================
# Heat proc DPS
# ===========================================================================

class TestHeatProcDps:
    def test_heat_proc_dps_positive_for_heat_weapon(self, ignis_wraith, lancer_config):
        """Ignis Wraith has pure Heat damage and 29% status — should produce heat proc DPS."""
        heat_table = DamageTable({DamageType.HEAT: 35.0})
        _, heat_proc_dps, _, _ = compute_status_proc_dps(
            ignis_wraith, [], heat_table, heat_table, lancer_config,
        )
        assert heat_proc_dps > 0.0

    def test_no_heat_damage_gives_zero_heat_proc(self, braton_prime, lancer_config):
        """Pure Slash weapon has no Heat → heat proc DPS is 0."""
        slash_table = DamageTable({DamageType.SLASH: 100.0})
        _, heat_proc_dps, _, _ = compute_status_proc_dps(
            braton_prime, [], slash_table, slash_table, lancer_config,
        )
        assert heat_proc_dps == 0.0

    def test_heat_proc_unresisted_without_enemy_config(self, ignis_wraith):
        """Without an enemy config, heat proc returns unresisted estimate."""
        heat_table = DamageTable({DamageType.HEAT: 35.0})
        _, heat_with_enemy, _, _ = compute_status_proc_dps(
            ignis_wraith, [], heat_table, heat_table,
            EnemyConfig(
                enemy=Enemy(
                    name="Lancer", faction=Faction.GRINEER, base_level=1,
                    health_layers=[
                        EnemyHealthLayer(HealthType.FERRITE_ARMOUR, 100.0),
                        EnemyHealthLayer(HealthType.CLONED_FLESH, 100.0),
                    ],
                ),
                level=1,
            ),
        )
        _, heat_no_enemy, _, _ = compute_status_proc_dps(
            ignis_wraith, [], heat_table, heat_table, None,
        )
        # Without enemy, unresisted value should be >= resisted value
        assert heat_no_enemy >= heat_with_enemy

    def test_heat_proc_ranged_uses_pre_crit_base(self, ignis_wraith, lancer_config):
        """
        For ranged weapons, heat proc uses damage_after_elementals (pre-crit), not after_crits.
        Passing different tables: heat after crits should not matter if weapon is ranged.
        """
        heat_elem = DamageTable({DamageType.HEAT: 35.0})
        heat_crit = DamageTable({DamageType.HEAT: 105.0})  # 3× scaled — should be ignored

        # When called with pre-crit table, result should match manual calculation
        _, heat_proc_dps, _, effective_status = compute_status_proc_dps(
            ignis_wraith, [], heat_elem, heat_crit, None,
        )

        # Manual: status × 1.0 fraction × heat_after_elem × 3.0 × sustained_rate
        status = ignis_wraith.status_chance  # 0.29
        heat_per_trigger = 35.0
        proc_dmg = status * 1.0 * heat_per_trigger * 3.0  # fraction = 1.0 (pure heat)
        mag = ignis_wraith.magazine_size    # 200
        fire_rate = ignis_wraith.fire_rate  # 8.0
        reload = ignis_wraith.reload_time   # 1.7
        sustained_rate = mag / (mag / fire_rate + reload)
        expected_unresisted = proc_dmg * sustained_rate

        assert heat_proc_dps == pytest.approx(expected_unresisted, rel=1e-4)

    def test_heat_proc_breakdown_field_populated(self, ignis_wraith, lancer_config):
        """run_full_pipeline populates breakdown.heat_proc_dps for a heat weapon."""
        _, breakdown = run_full_pipeline(ignis_wraith, [], lancer_config)
        assert breakdown.heat_proc_dps > 0.0

    def test_proc_dps_includes_both_slash_and_heat(self):
        """A weapon with both Slash and Heat contributes both proc types to proc_dps."""
        mixed_weapon = Weapon(
            name="Mixed Weapon",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({DamageType.SLASH: 50.0, DamageType.HEAT: 50.0}),
            fire_rate=5.0,
            reload_time=2.0,
            magazine_size=30,
            crit_chance=0.0,
            crit_multiplier=1.5,
            status_chance=0.5,
        )
        mixed_table = DamageTable({DamageType.SLASH: 50.0, DamageType.HEAT: 50.0})
        slash_dps, heat_dps, _, _ = compute_status_proc_dps(
            mixed_weapon, [], mixed_table, mixed_table, None,
        )
        assert slash_dps > 0.0
        assert heat_dps > 0.0
