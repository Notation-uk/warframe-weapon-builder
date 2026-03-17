"""
Pydantic models for all API request and response types.

These are the typed contracts the frontend will use (via generated OpenAPI types).
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enums (mirror formula types for the API layer)
# ---------------------------------------------------------------------------

class WeaponTypeEnum(str, Enum):
    PRIMARY = "Primary"
    SECONDARY = "Secondary"
    MELEE = "Melee"


class DPSModeEnum(str, Enum):
    SINGLE_SHOT_MAX = "single_shot_max"
    AOE_CLEAR = "aoe_clear"
    AVERAGE_TTK = "average_ttk"


class FactionEnum(str, Enum):
    GRINEER = "Grineer"
    CORPUS = "Corpus"
    INFESTED = "Infested"
    CORRUPTED = "Corrupted"
    NARMER = "Narmer"
    MURMUR = "Murmur"
    SENTIENT = "Sentient"


class ModEffectTypeEnum(str, Enum):
    ADDITIVE_DAMAGE = "additive_damage"
    MULTISHOT = "multishot"
    ELEMENTAL = "elemental"
    FACTION = "faction"
    CRIT_CHANCE = "crit_chance"
    CRIT_MULTIPLIER = "crit_multiplier"
    STATUS_CHANCE = "status_chance"
    FIRE_RATE = "fire_rate"
    OTHER = "other"


# ---------------------------------------------------------------------------
# Weapon schemas
# ---------------------------------------------------------------------------

class WeaponSummary(BaseModel):
    """Weapon in list views — basic stats only."""
    id: int
    name: str
    weapon_type: WeaponTypeEnum
    base_damage: dict[str, float]
    total_damage: float
    fire_rate: float
    crit_chance: float
    crit_multiplier: float
    status_chance: float
    aoe_radius: float = 0.0
    is_incarnon: bool = False

    model_config = {"from_attributes": True}


class WeaponDetail(WeaponSummary):
    """Full weapon detail — includes all fields and applicable mods."""
    reload_time: float
    magazine_size: int
    multishot: float = 1.0
    description: Optional[str] = None
    wiki_url: Optional[str] = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Mod schemas
# ---------------------------------------------------------------------------

class ModEffectSchema(BaseModel):
    effect_type: ModEffectTypeEnum
    value: float
    damage_type: Optional[str] = None


class ModSummary(BaseModel):
    id: int
    name: str
    max_rank: int
    polarity: str = ""
    tradeable: bool = True
    compatible_weapon_types: list[str] = []
    effects: list[ModEffectSchema] = []

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Enemy schemas
# ---------------------------------------------------------------------------

class HealthLayerSchema(BaseModel):
    health_type: str
    base_value: float


class EnemySummary(BaseModel):
    id: int
    name: str
    faction: FactionEnum
    base_level: int
    health_layers: list[HealthLayerSchema] = []

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Formula breakdown schema
# ---------------------------------------------------------------------------

class DamageTableSchema(BaseModel):
    """Damage distribution by type."""
    values: dict[str, float] = {}
    total: float = 0.0


class FormulaBreakdownSchema(BaseModel):
    """Per-step pipeline breakdown for transparency."""
    base_damage: DamageTableSchema
    after_additive_mods: DamageTableSchema
    additive_multiplier: float
    after_multishot: DamageTableSchema
    multishot_multiplier: float
    after_elementals: DamageTableSchema
    after_faction: DamageTableSchema
    faction_multiplier: float
    after_crits: DamageTableSchema
    avg_crit_multiplier: float
    after_resistances: DamageTableSchema
    final_dps: float


class StepContributionsSchema(BaseModel):
    base_damage: float = 0.0
    additive_mods_multiplier: float = 1.0
    multishot_multiplier: float = 1.0
    elemental_damage_added: float = 0.0
    faction_multiplier: float = 1.0
    avg_crit_multiplier: float = 1.0
    final_dps: float = 0.0


# ---------------------------------------------------------------------------
# Optimise / Preview requests
# ---------------------------------------------------------------------------

class EnemyConfigRequest(BaseModel):
    """Enemy configuration for formula evaluation."""
    enemy_id: int
    level: int = Field(ge=1, le=9999, default=30)
    steel_path: bool = False


class OptimiseRequest(BaseModel):
    """POST /optimise request body."""
    weapon_id: int
    mod_ids: list[int] = Field(
        default=[],
        description="IDs of available mods. If empty, uses all curated mods.",
    )
    enemy_config: EnemyConfigRequest
    dps_mode: DPSModeEnum = DPSModeEnum.AVERAGE_TTK
    level_range: Optional[list[int]] = Field(
        default=None,
        description="[min_level, max_level] — if provided, overrides enemy_config.level",
    )
    target_faction: Optional[FactionEnum] = None
    beam_width: int = Field(ge=1, le=200, default=50)
    top_n: int = Field(ge=1, le=20, default=5)


class PreviewRequest(BaseModel):
    """POST /preview request body — evaluate a user-specified loadout."""
    weapon_id: int
    mod_ids: list[int] = Field(
        description="Ordered list of mod IDs in the user's loadout.",
    )
    enemy_config: EnemyConfigRequest
    dps_mode: DPSModeEnum = DPSModeEnum.AVERAGE_TTK


# ---------------------------------------------------------------------------
# Optimise / Preview responses
# ---------------------------------------------------------------------------

class BuildModSchema(BaseModel):
    """A mod within a build result."""
    id: int
    name: str
    effects: list[ModEffectSchema] = []


class ScoredBuildSchema(BaseModel):
    """A single ranked build from the optimiser."""
    rank: int
    mods: list[BuildModSchema]
    score: float
    breakdown: FormulaBreakdownSchema
    step_contributions: StepContributionsSchema


class OptimiseResponse(BaseModel):
    """POST /optimise response."""
    weapon_name: str
    enemy_name: str
    dps_mode: DPSModeEnum
    builds: list[ScoredBuildSchema]
    pruned_mod_count: int
    total_candidates_evaluated: int


class PreviewResponse(BaseModel):
    """POST /preview response."""
    weapon_name: str
    enemy_name: str
    dps_mode: DPSModeEnum
    mods: list[BuildModSchema]
    score: float
    breakdown: FormulaBreakdownSchema
    step_contributions: StepContributionsSchema
