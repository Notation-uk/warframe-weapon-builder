"""
FastAPI routes for maintenance operations.

Endpoints:
    GET    /maintenance/overrides               — list all overrides
    POST   /maintenance/overrides               — set/update an override
    DELETE /maintenance/overrides/{type}/{name}  — remove an override
    GET    /maintenance/pending-changes          — list pending changes
    POST   /maintenance/pending-changes/{id}/review — approve or reject
    GET    /maintenance/flagged-content          — list flagged content
    POST   /maintenance/flagged-content/{id}/review — review or dismiss
    GET    /maintenance/freshness                — check npm version
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.data.database import get_db
from backend.data.models import FlaggedContentModel, ModModel, PendingChangeModel
from backend.maintenance.overrides import (
    load_overrides,
    reject_pending_change,
    remove_override,
    set_override,
    apply_pending_change,
)

from .maintenance_schemas import (
    EntityDiffSchema,
    FlaggedContentResponse,
    FreshnessResponse,
    ModEffectSchema,
    ModReviewSummary,
    OverridesResponse,
    PendingChangeResponse,
    ReviewAction,
    ReviewFlaggedRequest,
    SetOverrideRequest,
    UpdateModEffectsRequest,
)

maintenance_router = APIRouter(prefix="/maintenance", tags=["maintenance"])

# Default overrides path — can be overridden in tests via dependency
_OVERRIDES_PATH = Path(__file__).parent.parent / "data" / "overrides.json"


def get_overrides_path() -> Path:
    return _OVERRIDES_PATH


# ===========================================================================
# Overrides
# ===========================================================================

@maintenance_router.get("/overrides", response_model=OverridesResponse)
def list_overrides(
    overrides_path: Path = Depends(get_overrides_path),
) -> OverridesResponse:
    data = load_overrides(overrides_path)
    return OverridesResponse(**data)


@maintenance_router.post("/overrides", response_model=OverridesResponse)
def create_override(
    request: SetOverrideRequest,
    overrides_path: Path = Depends(get_overrides_path),
) -> OverridesResponse:
    try:
        data = set_override(overrides_path, request.entity_type, request.entity_name, request.fields)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return OverridesResponse(**data)


@maintenance_router.delete("/overrides/{entity_type}/{entity_name}", response_model=OverridesResponse)
def delete_override(
    entity_type: str,
    entity_name: str,
    overrides_path: Path = Depends(get_overrides_path),
) -> OverridesResponse:
    try:
        data = remove_override(overrides_path, entity_type, entity_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return OverridesResponse(**data)


# ===========================================================================
# Pending Changes
# ===========================================================================

@maintenance_router.get("/pending-changes", response_model=list[PendingChangeResponse])
def list_pending_changes(
    status: Optional[str] = Query(None, description="Filter by status: pending, approved, rejected"),
    db: Session = Depends(get_db),
) -> list[PendingChangeResponse]:
    query = db.query(PendingChangeModel)
    if status:
        query = query.filter(PendingChangeModel.status == status)
    query = query.order_by(PendingChangeModel.id.desc())
    changes = query.all()
    return [
        PendingChangeResponse(
            id=c.id,
            source=c.source,
            affected_entity=c.affected_entity,
            change_type=c.change_type,
            old_value=c.old_value,
            new_value=c.new_value,
            confidence=c.confidence,
            raw_text=c.raw_text,
            status=c.status,
            created_at=c.created_at,
            reviewed_at=c.reviewed_at,
        )
        for c in changes
    ]


@maintenance_router.post("/pending-changes/{change_id}/review", response_model=PendingChangeResponse)
def review_pending_change(
    change_id: int,
    request: ReviewAction,
    db: Session = Depends(get_db),
    overrides_path: Path = Depends(get_overrides_path),
) -> PendingChangeResponse:
    if request.action not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="action must be 'approve' or 'reject'")

    try:
        if request.action == "approve":
            apply_pending_change(db, change_id, overrides_path)
        else:
            reject_pending_change(db, change_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    change = db.get(PendingChangeModel, change_id)
    return PendingChangeResponse(
        id=change.id,
        source=change.source,
        affected_entity=change.affected_entity,
        change_type=change.change_type,
        old_value=change.old_value,
        new_value=change.new_value,
        confidence=change.confidence,
        raw_text=change.raw_text,
        status=change.status,
        created_at=change.created_at,
        reviewed_at=change.reviewed_at,
    )


# ===========================================================================
# Flagged Content
# ===========================================================================

@maintenance_router.get("/flagged-content", response_model=list[FlaggedContentResponse])
def list_flagged_content(
    status: Optional[str] = Query(None, description="Filter by status: new, reviewed, dismissed"),
    db: Session = Depends(get_db),
) -> list[FlaggedContentResponse]:
    query = db.query(FlaggedContentModel)
    if status:
        query = query.filter(FlaggedContentModel.status == status)
    query = query.order_by(FlaggedContentModel.id.desc())
    items = query.all()
    return [
        FlaggedContentResponse(
            id=item.id,
            source_type=item.source_type,
            url=item.url,
            title=item.title,
            matched_keywords=item.matched_keywords or [],
            status=item.status,
            created_at=item.created_at,
            notes=item.notes,
        )
        for item in items
    ]


@maintenance_router.post("/flagged-content/{item_id}/review", response_model=FlaggedContentResponse)
def review_flagged_content(
    item_id: int,
    request: ReviewFlaggedRequest,
    db: Session = Depends(get_db),
) -> FlaggedContentResponse:
    if request.status not in ("reviewed", "dismissed"):
        raise HTTPException(status_code=400, detail="status must be 'reviewed' or 'dismissed'")

    item = db.get(FlaggedContentModel, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Flagged content not found")

    item.status = request.status
    item.notes = request.notes
    db.flush()

    return FlaggedContentResponse(
        id=item.id,
        source_type=item.source_type,
        url=item.url,
        title=item.title,
        matched_keywords=item.matched_keywords or [],
        status=item.status,
        created_at=item.created_at,
        notes=item.notes,
    )


# ===========================================================================
# Freshness
# ===========================================================================

@maintenance_router.get("/freshness", response_model=FreshnessResponse)
def check_freshness() -> FreshnessResponse:
    """Non-destructive freshness check — just reports npm version info."""
    from backend.maintenance.freshness import check_npm_version

    installed, latest = check_npm_version()
    has_update = installed != latest and latest != "unknown" and installed != "unknown"

    return FreshnessResponse(
        package_version_current=installed,
        package_version_latest=latest,
        has_update=has_update,
    )


# ===========================================================================
# Mod Review
# ===========================================================================

@maintenance_router.get("/mods", response_model=list[ModReviewSummary])
def list_mods_for_review(
    search: Optional[str] = Query(None),
    weapon_type: Optional[str] = Query(None),
    filter_by: Optional[str] = Query(None, description="no_effects | has_skipped | curated | extracted"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> list[ModReviewSummary]:
    """List all mods for the review UI, with raw stat strings and source."""
    query = db.query(ModModel)
    if search:
        query = query.filter(ModModel.name.ilike(f"%{search}%"))

    all_mods = query.order_by(ModModel.name).all()

    results = []
    for m in all_mods:
        effects = m.effects or []
        raw_stats = m.raw_stats or []
        compat = m.compatible_weapon_types or []

        # Weapon type filter
        if weapon_type and weapon_type not in compat:
            continue

        # filter_by
        if filter_by == "no_effects" and effects:
            continue
        if filter_by == "has_skipped":
            parsed_count = len(effects)
            total_stats = len(raw_stats)
            if total_stats == 0 or parsed_count >= total_stats:
                continue
        if filter_by == "curated" and (m.source or "extracted") != "curated":
            continue
        if filter_by == "extracted" and (m.source or "extracted") != "extracted":
            continue

        results.append(ModReviewSummary(
            id=m.id,
            name=m.name,
            max_rank=m.max_rank,
            polarity=m.polarity,
            compatible_weapon_types=compat,
            effects=[ModEffectSchema(**e) for e in effects],
            raw_stats=raw_stats,
            source=m.source or "extracted",
            wiki_url=m.wiki_url,
            weapon_subtype=m.weapon_subtype,
            is_weapon_specific=m.is_weapon_specific or False,
        ))

    return results[offset:offset + limit]


@maintenance_router.patch("/mods/{mod_id}", response_model=ModReviewSummary)
def update_mod_effects(
    mod_id: int,
    request: UpdateModEffectsRequest,
    db: Session = Depends(get_db),
    overrides_path: Path = Depends(get_overrides_path),
) -> ModReviewSummary:
    """Update a mod's effects immediately in the DB and persist to overrides.json."""
    mod = db.get(ModModel, mod_id)
    if not mod:
        raise HTTPException(status_code=404, detail="Mod not found")

    new_effects = [e.model_dump() for e in request.effects]
    mod.effects = new_effects

    # Persist to overrides.json so the change survives future seed runs.
    set_override(overrides_path, "mods", mod.name, {"effects": new_effects})

    db.flush()

    return ModReviewSummary(
        id=mod.id,
        name=mod.name,
        max_rank=mod.max_rank,
        polarity=mod.polarity,
        compatible_weapon_types=mod.compatible_weapon_types or [],
        effects=[ModEffectSchema(**e) for e in new_effects],
        raw_stats=mod.raw_stats or [],
        source=mod.source or "extracted",
        wiki_url=mod.wiki_url,
        weapon_subtype=mod.weapon_subtype,
        is_weapon_specific=mod.is_weapon_specific or False,
    )
