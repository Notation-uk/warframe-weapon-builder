"""
Override file management.

Manages overrides.json — the single source of manual corrections.
Approved PendingChanges are written here; the next seed.py run applies them.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.data.models import PendingChangeModel

DEFAULT_OVERRIDES = {"weapons": {}, "mods": {}, "enemies": {}}


def load_overrides(path: Path) -> dict:
    """Load overrides.json. Returns default structure if missing."""
    if not path.exists():
        return {**DEFAULT_OVERRIDES}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Ensure all keys exist
    for key in DEFAULT_OVERRIDES:
        data.setdefault(key, {})
    return data


def save_overrides(path: Path, data: dict) -> None:
    """Write overrides.json atomically (write to .tmp then rename)."""
    tmp_path = path.with_suffix(".tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp_path, path)


def set_override(
    path: Path,
    entity_type: str,
    entity_name: str,
    fields: dict,
) -> dict:
    """
    Add or update an override for a specific entity.

    entity_type: "weapons" | "mods" | "enemies"
    Returns the updated overrides dict.
    """
    if entity_type not in DEFAULT_OVERRIDES:
        raise ValueError(f"Invalid entity_type: {entity_type!r}. Must be one of {list(DEFAULT_OVERRIDES)}")
    data = load_overrides(path)
    existing = data[entity_type].get(entity_name, {})
    existing.update(fields)
    data[entity_type][entity_name] = existing
    save_overrides(path, data)
    return data


def remove_override(
    path: Path,
    entity_type: str,
    entity_name: str,
) -> dict:
    """Remove an override. Returns updated overrides dict. No error if missing."""
    if entity_type not in DEFAULT_OVERRIDES:
        raise ValueError(f"Invalid entity_type: {entity_type!r}. Must be one of {list(DEFAULT_OVERRIDES)}")
    data = load_overrides(path)
    data[entity_type].pop(entity_name, None)
    save_overrides(path, data)
    return data


def apply_pending_change(
    session: Session,
    change_id: int,
    overrides_path: Path,
) -> dict:
    """
    Approve a PendingChangeModel:
    1. Set status='approved', reviewed_at=now
    2. Parse the change and write into overrides.json
    3. Return updated overrides
    """
    change = session.get(PendingChangeModel, change_id)
    if not change:
        raise ValueError(f"PendingChange {change_id} not found")

    change.status = "approved"
    change.reviewed_at = datetime.now(timezone.utc).isoformat()
    session.flush()

    # Try to apply the change to overrides.json
    # The affected_entity format is "type:Name" (e.g., "weapon:Braton Prime")
    # or just a name. The change_type tells us what changed.
    entity = change.affected_entity
    if ":" in entity:
        entity_kind, entity_name = entity.split(":", 1)
    else:
        entity_kind = "weapons"  # default
        entity_name = entity

    # Map entity kind to overrides key
    type_map = {"weapon": "weapons", "mod": "mods", "enemy": "enemies"}
    override_key = type_map.get(entity_kind, entity_kind)

    if override_key in DEFAULT_OVERRIDES and change.new_value:
        # Parse the field from change_type (e.g., "stat_change:crit_chance")
        field_name = None
        if change.change_type and ":" in change.change_type:
            _, field_name = change.change_type.split(":", 1)

        if field_name:
            try:
                new_val = json.loads(change.new_value)
                return set_override(overrides_path, override_key, entity_name, {field_name: new_val})
            except (json.JSONDecodeError, ValueError):
                pass

    # If we can't auto-apply, still mark as approved but don't modify overrides
    return load_overrides(overrides_path)


def reject_pending_change(session: Session, change_id: int) -> None:
    """Set status='rejected', reviewed_at=now."""
    change = session.get(PendingChangeModel, change_id)
    if not change:
        raise ValueError(f"PendingChange {change_id} not found")
    change.status = "rejected"
    change.reviewed_at = datetime.now(timezone.utc).isoformat()
    session.flush()
