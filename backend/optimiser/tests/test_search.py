"""
Tests for the beam search optimiser.

These tests verify that:
1. The optimiser returns the correct number of builds.
2. Results are sorted by score descending.
3. Each build includes a full formula breakdown.
4. The optimiser selects sensible mods (Serration should appear in top builds).
5. Different DPS modes produce different optimal loadouts.
"""

import pytest

from backend.formula.types import DPSMode, Faction
from backend.optimiser.search import beam_search, optimise
from backend.optimiser.types import OptimiserRequest


class TestBeamSearch:
    def test_returns_top_n_results(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            max_slots=8,
            beam_width=20,
            top_n=5,
        )
        assert len(results) == 5

    def test_results_sorted_by_score_descending(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=20,
            top_n=5,
        )
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_each_build_has_breakdown(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=20,
            top_n=3,
        )
        for build in results:
            assert build.breakdown is not None
            assert build.breakdown.base_damage.total > 0
            assert build.step_contributions is not None

    def test_serration_appears_in_top_build(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Serration is the strongest single damage mod — should be in the best build."""
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=30,
            top_n=1,
        )
        top_mod_names = {m.name for m in results[0].mods}
        assert "Serration" in top_mod_names

    def test_no_duplicate_mods_in_build(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Each build should not contain duplicate mods."""
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=20,
            top_n=5,
        )
        for build in results:
            names = [m.name for m in build.mods]
            assert len(names) == len(set(names))

    def test_different_modes_different_scores(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Different DPS modes should produce different score magnitudes."""
        results_ss = beam_search(
            braton_prime, standard_mod_pool, lancer_config,
            DPSMode.SINGLE_SHOT_MAX, beam_width=10, top_n=1,
        )
        results_ttk = beam_search(
            braton_prime, standard_mod_pool, lancer_config,
            DPSMode.AVERAGE_TTK, beam_width=10, top_n=1,
        )
        # Single shot score is damage, TTK score is 1/seconds — very different scales.
        assert results_ss[0].score != pytest.approx(results_ttk[0].score)

    def test_empty_mod_pool(self, braton_prime, lancer_config):
        """With no mods, should return a single build with base weapon stats."""
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=[],
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            top_n=5,
        )
        assert len(results) >= 1
        assert len(results[0].mods) == 0
        assert results[0].score > 0

    def test_max_slots_respected(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Builds should not exceed max_slots."""
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            max_slots=4,
            beam_width=20,
            top_n=3,
        )
        for build in results:
            assert len(build.mods) <= 4

    def test_small_beam_width_still_works(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Even beam_width=1 should produce valid results."""
        results = beam_search(
            weapon=braton_prime,
            pruned_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=1,
            top_n=1,
        )
        assert len(results) >= 1
        assert results[0].score > 0


class TestOptimise:
    def test_full_optimise_flow(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """Test the full optimise() entry point."""
        request = OptimiserRequest(
            weapon=braton_prime,
            available_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.SINGLE_SHOT_MAX,
            beam_width=20,
            top_n=5,
            target_faction=Faction.GRINEER,
        )
        result = optimise(request)

        assert len(result.builds) == 5
        assert result.pruned_mod_count > 0
        assert result.total_candidates_evaluated > 0
        # All builds should have scores.
        for build in result.builds:
            assert build.score > 0

    def test_optimise_with_faction_prunes_correctly(
        self, braton_prime, standard_mod_pool, lancer_config,
    ):
        """With no target faction, faction mods should be pruned."""
        req_no_faction = OptimiserRequest(
            weapon=braton_prime,
            available_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.AVERAGE_TTK,
            beam_width=10,
            top_n=3,
        )
        result_no_faction = optimise(req_no_faction)

        req_with_faction = OptimiserRequest(
            weapon=braton_prime,
            available_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.AVERAGE_TTK,
            beam_width=10,
            top_n=3,
            target_faction=Faction.GRINEER,
        )
        result_with_faction = optimise(req_with_faction)

        # With faction mod available, the best build should score higher.
        assert result_with_faction.builds[0].score >= result_no_faction.builds[0].score

    def test_aoe_mode_optimise(
        self, ignis_wraith, standard_mod_pool, lancer_config,
    ):
        """AoE weapon should produce reasonable AoE clear results."""
        request = OptimiserRequest(
            weapon=ignis_wraith,
            available_mods=standard_mod_pool,
            enemy_config=lancer_config,
            dps_mode=DPSMode.AOE_CLEAR,
            beam_width=15,
            top_n=3,
        )
        result = optimise(request)
        assert len(result.builds) == 3
        assert result.builds[0].score > 0
