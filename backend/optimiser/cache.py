"""
Redis caching layer for optimiser results.

Results are keyed by a hash of the input parameters.
TTL of 24 hours. Cache entries are invalidated when game data changes.
"""

from __future__ import annotations

import hashlib
import json
import os
from typing import Optional

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

from backend.formula.types import DPSMode, Mod

from .types import OptimiserRequest

CACHE_TTL = 60 * 60 * 24  # 24 hours

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")


def _get_redis() -> Optional[redis.Redis]:
    """Get a Redis connection, or None if unavailable."""
    if not REDIS_AVAILABLE:
        return None
    try:
        r = redis.from_url(REDIS_URL, decode_responses=True)
        r.ping()
        return r
    except (redis.ConnectionError, redis.TimeoutError, OSError):
        return None


def _build_cache_key(request: OptimiserRequest) -> str:
    """
    Build a deterministic cache key from the optimiser request.

    The key is a hash of all input parameters that affect the result.
    """
    key_data = {
        "weapon_name": request.weapon.name,
        "weapon_base_damage": {
            dt.value: v for dt, v in request.weapon.base_damage.values.items()
        },
        "weapon_crit": [request.weapon.crit_chance, request.weapon.crit_multiplier],
        "weapon_fire_rate": request.weapon.fire_rate,
        "weapon_reload": request.weapon.reload_time,
        "weapon_mag": request.weapon.magazine_size,
        "weapon_multishot": request.weapon.multishot,
        "weapon_aoe": request.weapon.aoe_radius,
        "mod_names": sorted(m.name for m in request.available_mods),
        "enemy_name": request.enemy_config.enemy.name,
        "enemy_level": request.enemy_config.level,
        "steel_path": request.enemy_config.steel_path,
        "dps_mode": request.dps_mode.value,
        "max_slots": request.max_mod_slots,
        "beam_width": request.beam_width,
        "top_n": request.top_n,
        "target_faction": request.target_faction.value if request.target_faction else None,
    }
    key_json = json.dumps(key_data, sort_keys=True)
    key_hash = hashlib.sha256(key_json.encode()).hexdigest()[:32]
    return f"wf_opt:{key_hash}"


def get_cached_result(request: OptimiserRequest) -> Optional[str]:
    """
    Look up a cached optimiser result.

    Returns the raw JSON string if found, None if cache miss.
    """
    r = _get_redis()
    if r is None:
        return None

    key = _build_cache_key(request)
    try:
        return r.get(key)
    except (redis.ConnectionError, redis.TimeoutError):
        return None


def set_cached_result(request: OptimiserRequest, result_json: str) -> None:
    """
    Store an optimiser result in the cache.

    TTL: 24 hours.
    """
    r = _get_redis()
    if r is None:
        return

    key = _build_cache_key(request)
    try:
        r.setex(key, CACHE_TTL, result_json)
    except (redis.ConnectionError, redis.TimeoutError):
        pass  # Cache write failures are non-fatal.


def invalidate_cache() -> int:
    """
    Invalidate all optimiser cache entries.

    Called when game data changes (e.g. after a seed update).
    Returns the number of keys deleted.
    """
    r = _get_redis()
    if r is None:
        return 0

    try:
        keys = r.keys("wf_opt:*")
        if keys:
            return r.delete(*keys)
        return 0
    except (redis.ConnectionError, redis.TimeoutError):
        return 0
