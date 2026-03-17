"""Tests for the damage type modifier tables."""

from backend.formula.types import DamageType, HealthType
from backend.formula.resistance_tables import get_damage_modifier, DAMAGE_MODIFIERS


class TestDamageModifiers:
    def test_all_health_types_have_tables(self):
        """Every HealthType should have a modifier table (even if empty)."""
        for ht in HealthType:
            assert ht in DAMAGE_MODIFIERS

    def test_known_strong_matchups(self):
        """Verify key damage type matchups from the wiki."""
        # Corrosive vs Ferrite Armour: +75%
        assert get_damage_modifier(HealthType.FERRITE_ARMOUR, DamageType.CORROSIVE) == 0.75
        # Radiation vs Alloy Armour: +75%
        assert get_damage_modifier(HealthType.ALLOY_ARMOUR, DamageType.RADIATION) == 0.75
        # Magnetic vs Shields: +75%
        assert get_damage_modifier(HealthType.SHIELD, DamageType.MAGNETIC) == 0.75
        # Viral vs Cloned Flesh: +75%
        assert get_damage_modifier(HealthType.CLONED_FLESH, DamageType.VIRAL) == 0.75
        # Gas vs Infested: +75%
        assert get_damage_modifier(HealthType.INFESTED, DamageType.GAS) == 0.75
        # Blast vs Fossilized: +50%
        assert get_damage_modifier(HealthType.FOSSILIZED, DamageType.BLAST) == 0.50

    def test_known_weak_matchups(self):
        """Verify key damage type weaknesses."""
        # Slash vs Alloy Armour: -50%
        assert get_damage_modifier(HealthType.ALLOY_ARMOUR, DamageType.SLASH) == -0.50
        # Radiation vs Infested: -50%
        assert get_damage_modifier(HealthType.INFESTED, DamageType.RADIATION) == -0.50

    def test_neutral_returns_zero(self):
        """Unspecified matchups return 0.0."""
        assert get_damage_modifier(HealthType.FLESH, DamageType.COLD) == 0.0
        assert get_damage_modifier(HealthType.OBJECT, DamageType.IMPACT) == 0.0

    def test_object_health_has_no_modifiers(self):
        """Object health type should have an empty table (no bonuses/penalties)."""
        assert len(DAMAGE_MODIFIERS[HealthType.OBJECT]) == 0
