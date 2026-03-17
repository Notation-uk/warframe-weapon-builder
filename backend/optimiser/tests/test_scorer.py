"""Tests for the scoring functions."""

import pytest

from backend.formula.types import DPSMode, EnemyConfig, Faction
from backend.optimiser.scorer import score_build, compute_step_contributions


class TestScoreBuild:
    def test_single_shot_mode_scores_damage(
        self, braton_prime, serration, lancer_config,
    ):
        score, breakdown = score_build(
            braton_prime, [serration], lancer_config, DPSMode.SINGLE_SHOT_MAX,
        )
        assert score > 0
        assert breakdown.additive_multiplier == pytest.approx(2.65)

    def test_aoe_mode_scores_effective_dps(
        self, ignis_wraith, serration, lancer_config,
    ):
        score, breakdown = score_build(
            ignis_wraith, [serration], lancer_config, DPSMode.AOE_CLEAR,
        )
        assert score > 0

    def test_ttk_mode_scores_inverse_ttk(
        self, braton_prime, serration, lancer_config,
    ):
        score, breakdown = score_build(
            braton_prime, [serration], lancer_config, DPSMode.AVERAGE_TTK,
        )
        # Score is 1/TTK — should be positive.
        assert score > 0

    def test_more_mods_higher_score(
        self, braton_prime, serration, split_chamber, point_strike, lancer_config,
    ):
        """Adding good mods should increase the score."""
        score_1, _ = score_build(
            braton_prime, [serration], lancer_config, DPSMode.SINGLE_SHOT_MAX,
        )
        score_3, _ = score_build(
            braton_prime, [serration, split_chamber, point_strike],
            lancer_config, DPSMode.SINGLE_SHOT_MAX,
        )
        assert score_3 > score_1

    def test_empty_mods_still_scores(self, braton_prime, lancer_config):
        """Even with no mods, the weapon's base stats produce a score."""
        score, breakdown = score_build(
            braton_prime, [], lancer_config, DPSMode.SINGLE_SHOT_MAX,
        )
        assert score > 0

    def test_invalid_mode_raises(self, braton_prime, lancer_config):
        with pytest.raises(ValueError, match="Unknown DPS mode"):
            score_build(braton_prime, [], lancer_config, "not_a_mode")


class TestStepContributions:
    def test_contributions_populated(
        self, braton_prime, serration, split_chamber, lancer_config,
    ):
        _, breakdown = score_build(
            braton_prime, [serration, split_chamber],
            lancer_config, DPSMode.SINGLE_SHOT_MAX,
        )
        contributions = compute_step_contributions(
            braton_prime, [serration, split_chamber], breakdown,
        )
        assert "base_damage" in contributions
        assert "additive_mods_multiplier" in contributions
        assert "multishot_multiplier" in contributions
        assert "avg_crit_multiplier" in contributions
        assert contributions["additive_mods_multiplier"] == pytest.approx(2.65)
        assert contributions["multishot_multiplier"] == pytest.approx(1.90)
