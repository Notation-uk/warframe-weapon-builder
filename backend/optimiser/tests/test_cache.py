"""
Tests for the cache layer.

These test the cache key generation and logic without requiring a live Redis instance.
"""

import pytest

from backend.formula.types import (
    DamageTable,
    DamageType,
    DPSMode,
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
from backend.optimiser.cache import _build_cache_key, get_cached_result, set_cached_result
from backend.optimiser.types import OptimiserRequest


@pytest.fixture
def sample_request() -> OptimiserRequest:
    weapon = Weapon(
        name="Test Weapon",
        weapon_type=WeaponType.PRIMARY,
        base_damage=DamageTable({DamageType.IMPACT: 10.0}),
        fire_rate=5.0,
        reload_time=2.0,
        magazine_size=30,
        crit_chance=0.25,
        crit_multiplier=2.0,
        status_chance=0.20,
    )
    enemy = Enemy(
        name="Test Enemy",
        faction=Faction.GRINEER,
        base_level=1,
        health_layers=[EnemyHealthLayer(HealthType.CLONED_FLESH, 100.0)],
    )
    return OptimiserRequest(
        weapon=weapon,
        available_mods=[
            Mod("Serration", 10, 10, [ModEffect(ModEffectType.ADDITIVE_DAMAGE, 1.65)]),
        ],
        enemy_config=EnemyConfig(enemy=enemy, level=30),
        dps_mode=DPSMode.SINGLE_SHOT_MAX,
    )


class TestCacheKey:
    def test_deterministic(self, sample_request):
        """Same request should produce same key."""
        key1 = _build_cache_key(sample_request)
        key2 = _build_cache_key(sample_request)
        assert key1 == key2

    def test_different_weapon_different_key(self, sample_request):
        """Changing the weapon should change the key."""
        key1 = _build_cache_key(sample_request)

        different_weapon = Weapon(
            name="Other Weapon",
            weapon_type=WeaponType.PRIMARY,
            base_damage=DamageTable({DamageType.SLASH: 20.0}),
            fire_rate=3.0,
            reload_time=1.5,
            magazine_size=20,
            crit_chance=0.30,
            crit_multiplier=2.5,
            status_chance=0.15,
        )
        other_request = OptimiserRequest(
            weapon=different_weapon,
            available_mods=sample_request.available_mods,
            enemy_config=sample_request.enemy_config,
            dps_mode=sample_request.dps_mode,
        )
        key2 = _build_cache_key(other_request)
        assert key1 != key2

    def test_different_mode_different_key(self, sample_request):
        """Changing the DPS mode should change the key."""
        key1 = _build_cache_key(sample_request)

        other_request = OptimiserRequest(
            weapon=sample_request.weapon,
            available_mods=sample_request.available_mods,
            enemy_config=sample_request.enemy_config,
            dps_mode=DPSMode.AVERAGE_TTK,
        )
        key2 = _build_cache_key(other_request)
        assert key1 != key2

    def test_key_format(self, sample_request):
        """Key should have the expected prefix and length."""
        key = _build_cache_key(sample_request)
        assert key.startswith("wf_opt:")
        assert len(key) == 7 + 32  # prefix + 32-char hex hash


class TestCacheOperations:
    def test_get_returns_none_without_redis(self, sample_request):
        """Without Redis, get should return None (graceful degradation)."""
        result = get_cached_result(sample_request)
        # Will be None because Redis is not running in tests.
        assert result is None

    def test_set_does_not_raise_without_redis(self, sample_request):
        """Without Redis, set should not raise."""
        set_cached_result(sample_request, '{"test": true}')
        # No exception = success.
