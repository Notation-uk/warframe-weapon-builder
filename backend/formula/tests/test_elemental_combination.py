"""Tests for elemental combination rules."""

import pytest

from backend.formula.types import DamageType
from backend.formula.elemental_combination import (
    combine_elements,
    COMBINATION_TABLE,
    COMBINED_COMPONENTS,
)


class TestCombinationTableCompleteness:
    def test_all_six_combinations_exist(self):
        assert len(COMBINATION_TABLE) == 6

    def test_reverse_lookup_completeness(self):
        assert len(COMBINED_COMPONENTS) == 6

    def test_specific_combinations(self):
        assert COMBINATION_TABLE[frozenset({DamageType.HEAT, DamageType.COLD})] == DamageType.BLAST
        assert COMBINATION_TABLE[frozenset({DamageType.HEAT, DamageType.ELECTRICITY})] == DamageType.RADIATION
        assert COMBINATION_TABLE[frozenset({DamageType.HEAT, DamageType.TOXIN})] == DamageType.GAS
        assert COMBINATION_TABLE[frozenset({DamageType.COLD, DamageType.ELECTRICITY})] == DamageType.MAGNETIC
        assert COMBINATION_TABLE[frozenset({DamageType.COLD, DamageType.TOXIN})] == DamageType.VIRAL
        assert COMBINATION_TABLE[frozenset({DamageType.ELECTRICITY, DamageType.TOXIN})] == DamageType.CORROSIVE


class TestCombineElements:
    def test_single_element_no_combination(self):
        """A single elemental mod should remain as-is."""
        result = combine_elements(
            innate_elements=[DamageType.IMPACT, DamageType.SLASH],
            mod_elements=[(DamageType.HEAT, 0.90)],
            base_total_damage=100.0,
        )
        assert len(result) == 1
        assert result[0][0] == DamageType.HEAT
        assert result[0][1] == pytest.approx(90.0)

    def test_two_primary_elements_combine(self):
        """Toxin + Electricity = Corrosive."""
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.TOXIN, 0.90),
                (DamageType.ELECTRICITY, 0.90),
            ],
            base_total_damage=100.0,
        )
        assert len(result) == 1
        assert result[0][0] == DamageType.CORROSIVE
        assert result[0][1] == pytest.approx(180.0)

    def test_four_elements_form_two_combined(self):
        """Heat + Cold = Blast, Electricity + Toxin = Corrosive (in slot order)."""
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.HEAT, 0.90),
                (DamageType.COLD, 0.60),
                (DamageType.ELECTRICITY, 0.90),
                (DamageType.TOXIN, 0.60),
            ],
            base_total_damage=100.0,
        )
        types = {r[0] for r in result}
        assert DamageType.BLAST in types
        assert DamageType.CORROSIVE in types
        assert len(result) == 2

    def test_three_elements_partial_combination(self):
        """Heat + Toxin = Gas, leftover Cold stays standalone."""
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.HEAT, 0.90),
                (DamageType.TOXIN, 0.60),
                (DamageType.COLD, 0.90),
            ],
            base_total_damage=100.0,
        )
        types = {r[0] for r in result}
        assert DamageType.GAS in types
        assert DamageType.COLD in types
        assert len(result) == 2

    def test_innate_combined_element_absorbs_component_mods(self):
        """
        If weapon innately has Blast (Heat+Cold), adding a Heat mod
        should feed into the Blast, not create standalone Heat.
        """
        result = combine_elements(
            innate_elements=[DamageType.BLAST],
            mod_elements=[(DamageType.HEAT, 0.90)],
            base_total_damage=100.0,
        )
        types = {r[0] for r in result}
        assert DamageType.BLAST in types
        assert DamageType.HEAT not in types

    def test_innate_primary_stays_separate_from_innate_combined(self):
        """
        Weapon with innate Heat AND innate Blast: Heat mod should stay as Heat,
        not feed into Blast, because the weapon has innate Heat standalone.
        """
        result = combine_elements(
            innate_elements=[DamageType.HEAT, DamageType.BLAST],
            mod_elements=[(DamageType.HEAT, 0.90)],
            base_total_damage=100.0,
        )
        types = {r[0] for r in result}
        assert DamageType.HEAT in types

    def test_empty_mods_returns_empty(self):
        result = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[],
            base_total_damage=100.0,
        )
        assert result == []

    def test_slot_order_matters(self):
        """
        Cold + Toxin first → Viral; then Heat stays alone.
        vs. Heat + Cold first → Blast; then Toxin stays alone.
        """
        # Cold then Toxin then Heat → Viral + Heat
        result1 = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.COLD, 0.90),
                (DamageType.TOXIN, 0.90),
                (DamageType.HEAT, 0.90),
            ],
            base_total_damage=100.0,
        )
        types1 = {r[0] for r in result1}
        assert DamageType.VIRAL in types1
        assert DamageType.HEAT in types1

        # Heat then Cold then Toxin → Blast + Toxin
        result2 = combine_elements(
            innate_elements=[DamageType.IMPACT],
            mod_elements=[
                (DamageType.HEAT, 0.90),
                (DamageType.COLD, 0.90),
                (DamageType.TOXIN, 0.90),
            ],
            base_total_damage=100.0,
        )
        types2 = {r[0] for r in result2}
        assert DamageType.BLAST in types2
        assert DamageType.TOXIN in types2
