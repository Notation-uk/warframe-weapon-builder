"""Tests for override management."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from backend.data.models import PendingChangeModel
from backend.maintenance.overrides import (
    apply_pending_change,
    load_overrides,
    reject_pending_change,
    remove_override,
    save_overrides,
    set_override,
)


@pytest.fixture
def overrides_file(tmp_path: Path) -> Path:
    """Create a temporary overrides.json with default content."""
    path = tmp_path / "overrides.json"
    path.write_text(json.dumps({"weapons": {}, "mods": {}, "enemies": {}}))
    return path


# ---------------------------------------------------------------------------
# load / save
# ---------------------------------------------------------------------------

class TestLoadSave:
    def test_load_empty_overrides(self, overrides_file: Path):
        data = load_overrides(overrides_file)
        assert data == {"weapons": {}, "mods": {}, "enemies": {}}

    def test_load_missing_file(self, tmp_path: Path):
        data = load_overrides(tmp_path / "nonexistent.json")
        assert data == {"weapons": {}, "mods": {}, "enemies": {}}

    def test_save_and_reload(self, overrides_file: Path):
        data = {"weapons": {"Braton": {"fire_rate": 10.0}}, "mods": {}, "enemies": {}}
        save_overrides(overrides_file, data)
        reloaded = load_overrides(overrides_file)
        assert reloaded == data

    def test_atomic_save(self, overrides_file: Path):
        """Ensure no .tmp file remains after save."""
        save_overrides(overrides_file, {"weapons": {}, "mods": {}, "enemies": {}})
        tmp_file = overrides_file.with_suffix(".tmp")
        assert not tmp_file.exists()


# ---------------------------------------------------------------------------
# set / remove override
# ---------------------------------------------------------------------------

class TestSetRemoveOverride:
    def test_set_override_new(self, overrides_file: Path):
        result = set_override(overrides_file, "weapons", "Braton Prime", {"fire_rate": 10.0})
        assert result["weapons"]["Braton Prime"] == {"fire_rate": 10.0}
        # Verify persisted
        reloaded = load_overrides(overrides_file)
        assert reloaded["weapons"]["Braton Prime"] == {"fire_rate": 10.0}

    def test_set_override_update(self, overrides_file: Path):
        set_override(overrides_file, "weapons", "Braton Prime", {"fire_rate": 10.0})
        result = set_override(overrides_file, "weapons", "Braton Prime", {"crit_chance": 0.20})
        assert result["weapons"]["Braton Prime"] == {"fire_rate": 10.0, "crit_chance": 0.20}

    def test_remove_override(self, overrides_file: Path):
        set_override(overrides_file, "weapons", "Braton Prime", {"fire_rate": 10.0})
        result = remove_override(overrides_file, "weapons", "Braton Prime")
        assert "Braton Prime" not in result["weapons"]

    def test_remove_nonexistent(self, overrides_file: Path):
        result = remove_override(overrides_file, "weapons", "Nonexistent")
        assert result["weapons"] == {}

    def test_invalid_entity_type_set(self, overrides_file: Path):
        with pytest.raises(ValueError, match="Invalid entity_type"):
            set_override(overrides_file, "invalid", "Foo", {"x": 1})

    def test_invalid_entity_type_remove(self, overrides_file: Path):
        with pytest.raises(ValueError, match="Invalid entity_type"):
            remove_override(overrides_file, "invalid", "Foo")


# ---------------------------------------------------------------------------
# apply / reject pending changes
# ---------------------------------------------------------------------------

class TestPendingChangeReview:
    def test_apply_pending_change(self, db_session: Session, overrides_file: Path):
        change = PendingChangeModel(
            source="freshness_check",
            affected_entity="weapon:Braton Prime",
            change_type="stat_change:crit_chance",
            old_value="0.12",
            new_value="0.16",
            confidence=1.0,
            status="pending",
            created_at="2026-01-01T00:00:00Z",
        )
        db_session.add(change)
        db_session.flush()

        result = apply_pending_change(db_session, change.id, overrides_file)
        assert change.status == "approved"
        assert change.reviewed_at is not None
        assert result["weapons"]["Braton Prime"]["crit_chance"] == 0.16

    def test_reject_pending_change(self, db_session: Session):
        change = PendingChangeModel(
            source="freshness_check",
            affected_entity="weapon:Ignis Wraith",
            change_type="stat_change:fire_rate",
            old_value="8.0",
            new_value="9.0",
            confidence=1.0,
            status="pending",
            created_at="2026-01-01T00:00:00Z",
        )
        db_session.add(change)
        db_session.flush()

        reject_pending_change(db_session, change.id)
        assert change.status == "rejected"
        assert change.reviewed_at is not None

    def test_apply_nonexistent_raises(self, db_session: Session, overrides_file: Path):
        with pytest.raises(ValueError, match="not found"):
            apply_pending_change(db_session, 9999, overrides_file)

    def test_reject_nonexistent_raises(self, db_session: Session):
        with pytest.raises(ValueError, match="not found"):
            reject_pending_change(db_session, 9999)
