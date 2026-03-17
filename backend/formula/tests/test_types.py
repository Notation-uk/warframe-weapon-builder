"""Tests for the data types and DamageTable operations."""

from backend.formula.types import DamageTable, DamageType


class TestDamageTable:
    def test_total(self):
        dt = DamageTable({DamageType.IMPACT: 10.0, DamageType.SLASH: 15.0})
        assert dt.total == 25.0

    def test_total_empty(self):
        dt = DamageTable()
        assert dt.total == 0.0

    def test_scale(self):
        dt = DamageTable({DamageType.IMPACT: 10.0, DamageType.SLASH: 20.0})
        scaled = dt.scale(2.0)
        assert scaled.values[DamageType.IMPACT] == 20.0
        assert scaled.values[DamageType.SLASH] == 40.0

    def test_scale_zero(self):
        dt = DamageTable({DamageType.IMPACT: 10.0})
        scaled = dt.scale(0.0)
        assert scaled.total == 0.0

    def test_add(self):
        a = DamageTable({DamageType.IMPACT: 10.0, DamageType.SLASH: 5.0})
        b = DamageTable({DamageType.IMPACT: 3.0, DamageType.HEAT: 7.0})
        result = a.add(b)
        assert result.values[DamageType.IMPACT] == 13.0
        assert result.values[DamageType.SLASH] == 5.0
        assert result.values[DamageType.HEAT] == 7.0

    def test_with_type_new(self):
        dt = DamageTable({DamageType.IMPACT: 10.0})
        result = dt.with_type(DamageType.HEAT, 5.0)
        assert result.values[DamageType.HEAT] == 5.0
        assert result.values[DamageType.IMPACT] == 10.0

    def test_with_type_existing_adds(self):
        dt = DamageTable({DamageType.HEAT: 10.0})
        result = dt.with_type(DamageType.HEAT, 5.0)
        assert result.values[DamageType.HEAT] == 15.0

    def test_set_type_replaces(self):
        dt = DamageTable({DamageType.HEAT: 10.0})
        result = dt.set_type(DamageType.HEAT, 5.0)
        assert result.values[DamageType.HEAT] == 5.0

    def test_immutability(self):
        dt = DamageTable({DamageType.IMPACT: 10.0})
        _ = dt.scale(2.0)
        assert dt.values[DamageType.IMPACT] == 10.0  # original unchanged
