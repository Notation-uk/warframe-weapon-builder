"""
FastAPI routes for the Warframe Build Optimiser API.

Endpoints:
    GET  /weapons         — list weapons (search, filter by type)
    GET  /weapons/{id}    — full weapon detail
    GET  /mods            — list mods (filter by effect type)
    GET  /enemies         — list enemies (filter by faction)
    POST /optimise        — run the optimiser
    POST /preview         — evaluate a user-specified loadout
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.data.database import get_db
from backend.data.models import EnemyModel, ModModel, WeaponModel
from backend.optimiser.search import optimise
from backend.optimiser.scorer import score_build, compute_step_contributions
from backend.optimiser.types import OptimiserRequest

from .converters import (
    breakdown_to_schema,
    build_enemy_config,
    contributions_to_schema,
    damage_table_to_schema,
    dps_mode_from_enum,
    enemy_model_to_formula,
    enemy_model_to_summary,
    faction_from_enum,
    mod_formula_to_build_schema,
    mod_model_to_formula,
    mod_model_to_summary,
    weapon_model_to_detail,
    weapon_model_to_formula,
    weapon_model_to_summary,
)
from .schemas import (
    DPSModeEnum,
    EnemySummary,
    FactionEnum,
    ModEffectTypeEnum,
    ModSummary,
    OptimiseRequest,
    OptimiseResponse,
    PreviewRequest,
    PreviewResponse,
    ScoredBuildSchema,
    WeaponDetail,
    WeaponSummary,
    WeaponTypeEnum,
)

router = APIRouter()


# ===========================================================================
# GET /weapons
# ===========================================================================

@router.get("/weapons", response_model=list[WeaponSummary])
def list_weapons(
    search: Optional[str] = Query(None, description="Search by weapon name"),
    weapon_type: Optional[WeaponTypeEnum] = Query(None, description="Filter by type"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[WeaponSummary]:
    """List all weapons with basic stats. Supports search and filter by type."""
    query = db.query(WeaponModel)

    if search:
        query = query.filter(WeaponModel.name.ilike(f"%{search}%"))
    if weapon_type:
        query = query.filter(WeaponModel.weapon_type == weapon_type.value)

    query = query.order_by(WeaponModel.name)
    weapons = query.offset(offset).limit(limit).all()

    return [weapon_model_to_summary(w) for w in weapons]


# ===========================================================================
# GET /weapons/{id}
# ===========================================================================

@router.get("/weapons/{weapon_id}", response_model=WeaponDetail)
def get_weapon(
    weapon_id: int,
    db: Session = Depends(get_db),
) -> WeaponDetail:
    """Full weapon detail including all fields."""
    weapon = db.get(WeaponModel, weapon_id)
    if not weapon:
        raise HTTPException(status_code=404, detail="Weapon not found")
    return weapon_model_to_detail(weapon)


# ===========================================================================
# GET /mods
# ===========================================================================

@router.get("/mods", response_model=list[ModSummary])
def list_mods(
    search: Optional[str] = Query(None, description="Search by mod name"),
    effect_type: Optional[ModEffectTypeEnum] = Query(None, description="Filter by effect type"),
    weapon_type: Optional[WeaponTypeEnum] = Query(None, description="Filter by compatible weapon type"),
    has_effects: Optional[bool] = Query(None, description="Only mods with parsed effects"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[ModSummary]:
    """List all mods, filterable by effect type and weapon compatibility."""
    query = db.query(ModModel)

    if search:
        query = query.filter(ModModel.name.ilike(f"%{search}%"))

    # Fetch all matching mods first, then apply JSON-field filters in Python.
    # Limit must come after post-query filtering or pagination will be wrong
    # (e.g. limit=50 applied before has_effects filter would drop most results).
    mods = query.order_by(ModModel.name).all()

    results = []
    for m in mods:
        summary = mod_model_to_summary(m)

        # Post-query filtering for JSON fields (not indexed in most DBs).
        if effect_type and summary.effects:
            if not any(e.effect_type == effect_type for e in summary.effects):
                continue
        if effect_type and not summary.effects:
            continue

        if weapon_type:
            if summary.compatible_weapon_types and weapon_type.value not in summary.compatible_weapon_types:
                continue

        if has_effects is True and not summary.effects:
            continue

        results.append(summary)

    return results[offset:offset + limit]


# ===========================================================================
# GET /enemies
# ===========================================================================

@router.get("/enemies", response_model=list[EnemySummary])
def list_enemies(
    search: Optional[str] = Query(None, description="Search by enemy name"),
    faction: Optional[FactionEnum] = Query(None, description="Filter by faction"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[EnemySummary]:
    """List enemies, filterable by faction."""
    query = db.query(EnemyModel)

    if search:
        query = query.filter(EnemyModel.name.ilike(f"%{search}%"))
    if faction:
        query = query.filter(EnemyModel.faction == faction.value)

    query = query.order_by(EnemyModel.name)
    enemies = query.offset(offset).limit(limit).all()

    return [enemy_model_to_summary(e) for e in enemies]


# ===========================================================================
# POST /optimise
# ===========================================================================

@router.post("/optimise", response_model=OptimiseResponse)
def optimise_build(
    request: OptimiseRequest,
    db: Session = Depends(get_db),
) -> OptimiseResponse:
    """
    Run the optimiser: find the top N mod loadouts for a weapon + enemy + mode.

    Accepts weapon id, mod pool, enemy config, and DPS mode.
    Returns top N builds with full formula breakdown per build.
    """
    # Resolve weapon.
    weapon_model = db.get(WeaponModel, request.weapon_id)
    if not weapon_model:
        raise HTTPException(status_code=404, detail="Weapon not found")
    weapon = weapon_model_to_formula(weapon_model)

    # Resolve mods.
    if request.mod_ids:
        mod_models = db.query(ModModel).filter(ModModel.id.in_(request.mod_ids)).all()
    else:
        weapon_type = weapon_model.weapon_type  # e.g., "Primary"
        weapon_subtype = weapon_model.weapon_subtype  # e.g., "Rifle" or None
        mod_models = db.query(ModModel).all()
        mod_models = [
            m for m in mod_models
            if m.effects
            and not m.is_weapon_specific
            and m.compatible_weapon_types
            and weapon_type in m.compatible_weapon_types
            and (m.weapon_subtype is None or m.weapon_subtype == weapon_subtype)
        ]

    mods = [mod_model_to_formula(m) for m in mod_models]
    # Build a name→id lookup for the response.
    mod_id_lookup: dict[str, int] = {m.name: m.id for m in mod_models}

    # Resolve enemy.
    enemy_model = db.get(EnemyModel, request.enemy_config.enemy_id)
    if not enemy_model:
        raise HTTPException(status_code=404, detail="Enemy not found")
    enemy = enemy_model_to_formula(enemy_model)
    enemy_config = build_enemy_config(
        enemy, request.enemy_config.level, request.enemy_config.steel_path,
    )

    dps_mode = dps_mode_from_enum(request.dps_mode)
    target_faction = faction_from_enum(request.target_faction)

    # Run the optimiser.
    opt_request = OptimiserRequest(
        weapon=weapon,
        available_mods=mods,
        enemy_config=enemy_config,
        dps_mode=dps_mode,
        beam_width=request.beam_width,
        top_n=request.top_n,
        target_faction=target_faction,
    )
    result = optimise(opt_request)

    # Convert to API response.
    builds_out = []
    for rank, build in enumerate(result.builds, start=1):
        mod_schemas = [
            mod_formula_to_build_schema(m, mod_id_lookup.get(m.name, 0))
            for m in build.mods
        ]
        builds_out.append(ScoredBuildSchema(
            rank=rank,
            mods=mod_schemas,
            score=build.score,
            breakdown=breakdown_to_schema(build.breakdown),
            step_contributions=contributions_to_schema(build.step_contributions),
        ))

    return OptimiseResponse(
        weapon_name=weapon.name,
        enemy_name=enemy.name,
        dps_mode=request.dps_mode,
        builds=builds_out,
        pruned_mod_count=result.pruned_mod_count,
        total_candidates_evaluated=result.total_candidates_evaluated,
    )


# ===========================================================================
# POST /preview
# ===========================================================================

@router.post("/preview", response_model=PreviewResponse)
def preview_build(
    request: PreviewRequest,
    db: Session = Depends(get_db),
) -> PreviewResponse:
    """
    Evaluate a user-specified loadout (not optimised, just evaluated).
    Used for the manual builder view — live DPS preview on change.
    """
    # Resolve weapon.
    weapon_model = db.get(WeaponModel, request.weapon_id)
    if not weapon_model:
        raise HTTPException(status_code=404, detail="Weapon not found")
    weapon = weapon_model_to_formula(weapon_model)

    # Resolve mods.
    mod_models = db.query(ModModel).filter(ModModel.id.in_(request.mod_ids)).all()
    mods = [mod_model_to_formula(m) for m in mod_models]
    mod_id_lookup: dict[str, int] = {m.name: m.id for m in mod_models}

    # Resolve enemy.
    enemy_model = db.get(EnemyModel, request.enemy_config.enemy_id)
    if not enemy_model:
        raise HTTPException(status_code=404, detail="Enemy not found")
    enemy = enemy_model_to_formula(enemy_model)
    enemy_config = build_enemy_config(
        enemy, request.enemy_config.level, request.enemy_config.steel_path,
    )

    dps_mode = dps_mode_from_enum(request.dps_mode)

    # Score the user's build.
    score, breakdown = score_build(weapon, mods, enemy_config, dps_mode)
    contributions = compute_step_contributions(weapon, mods, breakdown)

    mod_schemas = [
        mod_formula_to_build_schema(m, mod_id_lookup.get(m.name, 0))
        for m in mods
    ]

    return PreviewResponse(
        weapon_name=weapon.name,
        enemy_name=enemy.name,
        dps_mode=request.dps_mode,
        mods=mod_schemas,
        score=score,
        breakdown=breakdown_to_schema(breakdown),
        step_contributions=contributions_to_schema(contributions),
    )
