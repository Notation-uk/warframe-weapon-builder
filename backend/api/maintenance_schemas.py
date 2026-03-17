"""Pydantic models for maintenance API endpoints."""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Overrides
# ---------------------------------------------------------------------------

class OverridesResponse(BaseModel):
    weapons: dict[str, dict] = {}
    mods: dict[str, dict] = {}
    enemies: dict[str, dict] = {}


class SetOverrideRequest(BaseModel):
    entity_type: str = Field(..., description="weapons | mods | enemies")
    entity_name: str
    fields: dict


# ---------------------------------------------------------------------------
# Pending Changes
# ---------------------------------------------------------------------------

class PendingChangeResponse(BaseModel):
    id: int
    source: str
    affected_entity: str
    change_type: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    confidence: Optional[float] = None
    raw_text: Optional[str] = None
    status: str
    created_at: str
    reviewed_at: Optional[str] = None


class ReviewAction(BaseModel):
    action: str = Field(..., description="approve | reject")


# ---------------------------------------------------------------------------
# Flagged Content
# ---------------------------------------------------------------------------

class FlaggedContentResponse(BaseModel):
    id: int
    source_type: str
    url: str
    title: Optional[str] = None
    matched_keywords: list[str] = []
    status: str
    created_at: str
    notes: Optional[str] = None


class ReviewFlaggedRequest(BaseModel):
    status: str = Field(..., description="reviewed | dismissed")
    notes: Optional[str] = None


# ---------------------------------------------------------------------------
# Freshness
# ---------------------------------------------------------------------------

class EntityDiffSchema(BaseModel):
    entity_type: str
    name: str
    field: str
    old_value: str
    new_value: str


class FreshnessResponse(BaseModel):
    package_version_current: str
    package_version_latest: str
    has_update: bool
    added_count: int = 0
    removed_count: int = 0
    changed_count: int = 0
    changes: list[EntityDiffSchema] = []


# ---------------------------------------------------------------------------
# Mod Review
# ---------------------------------------------------------------------------

class ModEffectSchema(BaseModel):
    effect_type: str
    value: float
    damage_type: Optional[str] = None


class ModReviewSummary(BaseModel):
    id: int
    name: str
    max_rank: int
    polarity: str
    compatible_weapon_types: list[str]
    effects: list[ModEffectSchema]
    raw_stats: list[str]
    source: str  # "curated" or "extracted"
    wiki_url: Optional[str] = None
    weapon_subtype: Optional[str] = None
    is_weapon_specific: bool = False


class UpdateModEffectsRequest(BaseModel):
    effects: list[ModEffectSchema]
