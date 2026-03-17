"""Tests for the mod pruning engine."""

import pytest

from backend.formula.types import (
    DPSMode,
    Faction,
    Mod,
    ModEffect,
    ModEffectType,
)
from backend.optimiser.pruner import prune_mods, _get_primary_bucket, _limit_per_bucket


class TestPruneMods:
    def test_deduplicates_same_name(self, braton_prime, serration):
        """Can't equip two of the same mod."""
        result = prune_mods(
            [serration, serration],
            braton_prime,
            DPSMode.AVERAGE_TTK,
        )
        names = [m.name for m in result]
        assert names.count("Serration") == 1

    def test_removes_faction_mod_without_target(
        self, braton_prime, serration, bane_of_grineer,
    ):
        """Faction mods pruned when no target faction specified."""
        result = prune_mods(
            [serration, bane_of_grineer],
            braton_prime,
            DPSMode.AVERAGE_TTK,
            target_faction=None,
        )
        names = [m.name for m in result]
        assert "Bane of Grineer" not in names
        assert "Serration" in names

    def test_keeps_faction_mod_with_target(
        self, braton_prime, serration, bane_of_grineer,
    ):
        """Faction mods kept when target faction is specified."""
        result = prune_mods(
            [serration, bane_of_grineer],
            braton_prime,
            DPSMode.AVERAGE_TTK,
            target_faction=Faction.GRINEER,
        )
        names = [m.name for m in result]
        assert "Bane of Grineer" in names

    def test_removes_fire_rate_for_single_shot(
        self, braton_prime, serration, speed_trigger,
    ):
        """Pure fire rate mods are useless in single_shot_max mode."""
        result = prune_mods(
            [serration, speed_trigger],
            braton_prime,
            DPSMode.SINGLE_SHOT_MAX,
        )
        names = [m.name for m in result]
        assert "Speed Trigger" not in names
        assert "Serration" in names

    def test_keeps_fire_rate_for_dps_modes(
        self, braton_prime, serration, speed_trigger,
    ):
        """Fire rate mods are useful for sustained DPS and TTK."""
        for mode in (DPSMode.AOE_CLEAR, DPSMode.AVERAGE_TTK):
            result = prune_mods(
                [serration, speed_trigger],
                braton_prime,
                mode,
            )
            names = [m.name for m in result]
            assert "Speed Trigger" in names

    def test_keeps_multi_effect_fire_rate_mod_for_single_shot(
        self, braton_prime, vile_acceleration,
    ):
        """Vile Acceleration has both fire_rate and damage effects — keep it."""
        result = prune_mods(
            [vile_acceleration],
            braton_prime,
            DPSMode.SINGLE_SHOT_MAX,
        )
        names = [m.name for m in result]
        assert "Vile Acceleration" in names

    def test_passes_through_all_relevant_mods(self, braton_prime, standard_mod_pool):
        """Most mods in a standard pool should survive pruning."""
        result = prune_mods(
            standard_mod_pool,
            braton_prime,
            DPSMode.AVERAGE_TTK,
            target_faction=Faction.GRINEER,
        )
        assert len(result) >= 8  # enough to fill all slots


class TestBucketLimiting:
    def test_limits_per_bucket(self):
        """Should cap mods per effect-type bucket."""
        many_elementals = [
            Mod(
                name=f"Elemental Mod {i}", rank=5, max_rank=5,
                effects=[ModEffect(ModEffectType.ELEMENTAL, 0.60 + i * 0.05)],
            )
            for i in range(12)
        ]
        result = _limit_per_bucket(many_elementals)
        assert len(result) <= 6  # MAX_PER_BUCKET

    def test_keeps_highest_value_per_bucket(self):
        low = Mod(
            name="Low Damage", rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 0.30)],
        )
        high = Mod(
            name="High Damage", rank=5, max_rank=5,
            effects=[ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)],
        )
        result = _limit_per_bucket([low, high])
        assert result[0].name == "High Damage"


class TestGetPrimaryBucket:
    def test_single_effect(self, serration):
        assert _get_primary_bucket(serration) == ModEffectType.ADDITIVE_DAMAGE

    def test_multi_effect_uses_highest_value(self, vile_acceleration):
        # Vile Acc: fire_rate=0.90, additive_damage=-0.15 → fire_rate is higher
        assert _get_primary_bucket(vile_acceleration) == ModEffectType.FIRE_RATE

    def test_empty_effects(self):
        mod = Mod(name="Empty", rank=0, max_rank=0, effects=[])
        assert _get_primary_bucket(mod) == ModEffectType.OTHER
