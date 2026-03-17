"""
Converters between DB models, formula engine dataclasses, and API schemas.

Three layers:
    DB Model (SQLAlchemy) ↔ Formula Type (dataclass) ↔ API Schema (Pydantic)

These are the only place where cross-layer translation happens.
"""

from __future__ import annotations

from typing import Optional

from backend.formula.types import (
    DamageTable,
    DamageType,
    DPSMode,
    Enemy,
    EnemyConfig,
    EnemyHealthLayer,
    Faction,
    FormulaBreakdown,
    HealthType,
    Mod,
    ModEffect,
    ModEffectType,
    Weapon,
    WeaponType,
)
from backend.data.models import (
    EnemyModel,
    ModModel,
    WeaponModel,
)
from .schemas import (
    BuildModSchema,
    DamageTableSchema,
    DPSModeEnum,
    EnemySummary,
    FactionEnum,
    FormulaBreakdownSchema,
    HealthLayerSchema,
    ModEffectSchema,
    ModSummary,
    StepContributionsSchema,
    WeaponDetail,
    WeaponSummary,
)


# ---------------------------------------------------------------------------
# DB Model → Formula Dataclass
# ---------------------------------------------------------------------------

def weapon_model_to_formula(model: WeaponModel) -> Weapon:
    """Convert a WeaponModel (DB) to a Weapon (formula engine dataclass)."""
    damage_dict: dict[DamageType, float] = {}
    if model.base_damage:
        for dt_name, value in model.base_damage.items():
            try:
                damage_dict[DamageType(dt_name)] = float(value)
            except (ValueError, KeyError):
                pass  # skip unknown damage types

    return Weapon(
        name=model.name,
        weapon_type=WeaponType(model.weapon_type),
        base_damage=DamageTable(damage_dict),
        fire_rate=model.fire_rate,
        reload_time=model.reload_time,
        magazine_size=model.magazine_size,
        crit_chance=model.crit_chance,
        crit_multiplier=model.crit_multiplier,
        status_chance=model.status_chance,
        aoe_radius=model.aoe_radius or 0.0,
        is_incarnon=model.is_incarnon or False,
        multishot=model.multishot or 1.0,
    )


def mod_model_to_formula(model: ModModel) -> Mod:
    """Convert a ModModel (DB) to a Mod (formula engine dataclass)."""
    effects: list[ModEffect] = []
    for eff in (model.effects or []):
        try:
            effect_type = ModEffectType(eff["effect_type"])
        except (ValueError, KeyError):
            continue

        damage_type = None
        if eff.get("damage_type"):
            try:
                damage_type = DamageType(eff["damage_type"])
            except ValueError:
                pass

        effects.append(ModEffect(
            effect_type=effect_type,
            value=float(eff.get("value", 0)),
            damage_type=damage_type,
        ))

    return Mod(
        name=model.name,
        rank=model.max_rank,  # DB stores max rank; formula uses current rank = max
        max_rank=model.max_rank,
        effects=effects,
        polarity=model.polarity or "",
        tradeable=model.tradeable if model.tradeable is not None else True,
        exclusion_group=model.exclusion_group,
    )


def enemy_model_to_formula(model: EnemyModel) -> Enemy:
    """Convert an EnemyModel (DB) to an Enemy (formula engine dataclass)."""
    health_layers: list[EnemyHealthLayer] = []
    for layer in (model.health_layers or []):
        try:
            ht = HealthType(layer["health_type"])
            health_layers.append(EnemyHealthLayer(
                health_type=ht,
                base_value=float(layer["base_value"]),
            ))
        except (ValueError, KeyError):
            pass

    return Enemy(
        name=model.name,
        faction=Faction(model.faction),
        base_level=model.base_level,
        health_layers=health_layers,
    )


def build_enemy_config(
    enemy: Enemy, level: int, steel_path: bool = False
) -> EnemyConfig:
    """Build an EnemyConfig from an Enemy + level + steel_path."""
    return EnemyConfig(enemy=enemy, level=level, steel_path=steel_path)


def dps_mode_from_enum(mode: DPSModeEnum) -> DPSMode:
    """Convert API enum to formula enum."""
    return DPSMode(mode.value)


def faction_from_enum(faction: Optional[FactionEnum]) -> Optional[Faction]:
    """Convert API enum to formula enum."""
    if faction is None:
        return None
    return Faction(faction.value)


# ---------------------------------------------------------------------------
# DB Model → API Schema
# ---------------------------------------------------------------------------

def weapon_model_to_summary(model: WeaponModel) -> WeaponSummary:
    """Convert a WeaponModel to a WeaponSummary API response."""
    base_damage = model.base_damage or {}
    total_damage = sum(base_damage.values())
    return WeaponSummary(
        id=model.id,
        name=model.name,
        weapon_type=model.weapon_type,
        base_damage=base_damage,
        total_damage=total_damage,
        fire_rate=model.fire_rate,
        crit_chance=model.crit_chance,
        crit_multiplier=model.crit_multiplier,
        status_chance=model.status_chance,
        aoe_radius=model.aoe_radius or 0.0,
        is_incarnon=model.is_incarnon or False,
    )


def weapon_model_to_detail(model: WeaponModel) -> WeaponDetail:
    """Convert a WeaponModel to a WeaponDetail API response."""
    base_damage = model.base_damage or {}
    total_damage = sum(base_damage.values())
    return WeaponDetail(
        id=model.id,
        name=model.name,
        weapon_type=model.weapon_type,
        base_damage=base_damage,
        total_damage=total_damage,
        fire_rate=model.fire_rate,
        crit_chance=model.crit_chance,
        crit_multiplier=model.crit_multiplier,
        status_chance=model.status_chance,
        aoe_radius=model.aoe_radius or 0.0,
        is_incarnon=model.is_incarnon or False,
        reload_time=model.reload_time,
        magazine_size=model.magazine_size,
        multishot=model.multishot or 1.0,
        description=model.description,
        wiki_url=model.wiki_url,
    )


def mod_model_to_summary(model: ModModel) -> ModSummary:
    """Convert a ModModel to a ModSummary API response."""
    effects = []
    for eff in (model.effects or []):
        effects.append(ModEffectSchema(
            effect_type=eff.get("effect_type", "other"),
            value=eff.get("value", 0),
            damage_type=eff.get("damage_type"),
        ))

    return ModSummary(
        id=model.id,
        name=model.name,
        max_rank=model.max_rank,
        polarity=model.polarity or "",
        tradeable=model.tradeable if model.tradeable is not None else True,
        compatible_weapon_types=model.compatible_weapon_types or [],
        effects=effects,
    )


def enemy_model_to_summary(model: EnemyModel) -> EnemySummary:
    """Convert an EnemyModel to an EnemySummary API response."""
    layers = []
    for layer in (model.health_layers or []):
        layers.append(HealthLayerSchema(
            health_type=layer.get("health_type", ""),
            base_value=layer.get("base_value", 0),
        ))

    return EnemySummary(
        id=model.id,
        name=model.name,
        faction=model.faction,
        base_level=model.base_level,
        health_layers=layers,
    )


# ---------------------------------------------------------------------------
# Formula types → API Schema
# ---------------------------------------------------------------------------

def damage_table_to_schema(dt: DamageTable) -> DamageTableSchema:
    """Convert a DamageTable to its API schema."""
    return DamageTableSchema(
        values={k.value: v for k, v in dt.values.items()},
        total=dt.total,
    )


def breakdown_to_schema(b: FormulaBreakdown) -> FormulaBreakdownSchema:
    """Convert a FormulaBreakdown to its API schema."""
    return FormulaBreakdownSchema(
        base_damage=damage_table_to_schema(b.base_damage),
        after_additive_mods=damage_table_to_schema(b.after_additive_mods),
        additive_multiplier=b.additive_multiplier,
        after_multishot=damage_table_to_schema(b.after_multishot),
        multishot_multiplier=b.multishot_multiplier,
        after_elementals=damage_table_to_schema(b.after_elementals),
        after_faction=damage_table_to_schema(b.after_faction),
        faction_multiplier=b.faction_multiplier,
        after_crits=damage_table_to_schema(b.after_crits),
        avg_crit_multiplier=b.avg_crit_multiplier,
        after_resistances=damage_table_to_schema(b.after_resistances),
        final_dps=b.final_dps,
    )


def contributions_to_schema(c: dict[str, float]) -> StepContributionsSchema:
    """Convert step contributions dict to its API schema."""
    return StepContributionsSchema(**c) if c else StepContributionsSchema()


def mod_formula_to_build_schema(mod: Mod, mod_id: int) -> BuildModSchema:
    """Convert a formula Mod to a BuildModSchema (for optimiser output)."""
    effects = []
    for eff in mod.effects:
        effects.append(ModEffectSchema(
            effect_type=eff.effect_type.value,
            value=eff.value,
            damage_type=eff.damage_type.value if eff.damage_type else None,
        ))
    return BuildModSchema(id=mod_id, name=mod.name, effects=effects)
