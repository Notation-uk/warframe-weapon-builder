"""Tests for the data freshness checker."""

from __future__ import annotations

import json

import pytest
from sqlalchemy.orm import Session

from backend.data.models import PendingChangeModel
from backend.maintenance.freshness import (
    EntityDiff,
    FreshnessReport,
    MOD_DIFF_FIELDS,
    WEAPON_DIFF_FIELDS,
    check_npm_version,
    create_pending_changes_from_report,
    diff_entity_lists,
)


# ---------------------------------------------------------------------------
# Sample data
# ---------------------------------------------------------------------------

def _braton(crit_chance: float = 0.12, fire_rate: float = 9.17) -> dict:
    return {
        "name": "Braton Prime",
        "weapon_type": "Primary",
        "base_damage": {"Impact": 7.5, "Puncture": 7.5, "Slash": 10.0},
        "fire_rate": fire_rate,
        "reload_time": 2.15,
        "magazine_size": 75,
        "crit_chance": crit_chance,
        "crit_multiplier": 2.0,
        "status_chance": 0.26,
        "multishot": 1.0,
    }


def _ignis() -> dict:
    return {
        "name": "Ignis Wraith",
        "weapon_type": "Primary",
        "base_damage": {"Heat": 35.0},
        "fire_rate": 8.0,
        "reload_time": 1.7,
        "magazine_size": 200,
        "crit_chance": 0.17,
        "crit_multiplier": 2.5,
        "status_chance": 0.29,
        "multishot": 1.0,
    }


def _rubico() -> dict:
    return {
        "name": "Rubico Prime",
        "weapon_type": "Primary",
        "base_damage": {"Impact": 53.4, "Puncture": 186.9, "Slash": 26.7},
        "fire_rate": 3.67,
        "reload_time": 2.0,
        "magazine_size": 5,
        "crit_chance": 0.38,
        "crit_multiplier": 3.0,
        "status_chance": 0.16,
        "multishot": 1.0,
    }


def _to_dict(items: list[dict]) -> dict[str, dict]:
    return {item["name"]: item for item in items}


# ---------------------------------------------------------------------------
# diff_entity_lists
# ---------------------------------------------------------------------------

class TestDiffEntityLists:
    def test_no_changes(self):
        old = _to_dict([_braton(), _ignis()])
        new = _to_dict([_braton(), _ignis()])
        added, removed, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert added == []
        assert removed == []
        assert changed == []

    def test_added_weapon(self):
        old = _to_dict([_braton()])
        new = _to_dict([_braton(), _ignis()])
        added, removed, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert added == ["Ignis Wraith"]
        assert removed == []
        assert changed == []

    def test_removed_weapon(self):
        old = _to_dict([_braton(), _ignis()])
        new = _to_dict([_braton()])
        added, removed, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert added == []
        assert removed == ["Ignis Wraith"]
        assert changed == []

    def test_stat_change(self):
        old = _to_dict([_braton(crit_chance=0.12)])
        new = _to_dict([_braton(crit_chance=0.16)])
        added, removed, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert added == []
        assert removed == []
        assert len(changed) == 1
        assert changed[0].name == "Braton Prime"
        assert changed[0].field == "crit_chance"
        assert changed[0].old_value == "0.12"
        assert changed[0].new_value == "0.16"

    def test_damage_table_change(self):
        old = _to_dict([_braton()])
        new_braton = _braton()
        new_braton["base_damage"] = {"Impact": 10.0, "Puncture": 7.5, "Slash": 10.0}
        new = _to_dict([new_braton])
        _, _, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert len(changed) == 1
        assert changed[0].field == "base_damage"

    def test_multiple_field_changes(self):
        old = _to_dict([_braton(crit_chance=0.12, fire_rate=9.17)])
        new = _to_dict([_braton(crit_chance=0.16, fire_rate=10.0)])
        _, _, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert len(changed) == 2
        fields = {c.field for c in changed}
        assert fields == {"crit_chance", "fire_rate"}

    def test_empty_old_data(self):
        new = _to_dict([_braton(), _ignis()])
        added, removed, changed = diff_entity_lists({}, new, "weapon", WEAPON_DIFF_FIELDS)
        assert len(added) == 2
        assert removed == []
        assert changed == []

    def test_empty_new_data(self):
        old = _to_dict([_braton(), _ignis()])
        added, removed, changed = diff_entity_lists(old, {}, "weapon", WEAPON_DIFF_FIELDS)
        assert added == []
        assert len(removed) == 2
        assert changed == []

    def test_mod_diff(self):
        old_mod = {"name": "Serration", "effects": [{"effect_type": "additive_damage", "value": 1.65}], "max_rank": 10, "compatible_weapon_types": ["Primary"]}
        new_mod = {"name": "Serration", "effects": [{"effect_type": "additive_damage", "value": 1.80}], "max_rank": 10, "compatible_weapon_types": ["Primary"]}
        old = {"Serration": old_mod}
        new = {"Serration": new_mod}
        _, _, changed = diff_entity_lists(old, new, "mod", MOD_DIFF_FIELDS)
        assert len(changed) == 1
        assert changed[0].field == "effects"

    def test_added_and_removed_same_diff(self):
        old = _to_dict([_braton(), _ignis()])
        new = _to_dict([_braton(), _rubico()])
        added, removed, changed = diff_entity_lists(old, new, "weapon", WEAPON_DIFF_FIELDS)
        assert added == ["Rubico Prime"]
        assert removed == ["Ignis Wraith"]
        assert changed == []


# ---------------------------------------------------------------------------
# create_pending_changes_from_report
# ---------------------------------------------------------------------------

class TestCreatePendingChanges:
    def test_creates_for_added(self, db_session: Session):
        report = FreshnessReport(
            package_version_current="1.0.0",
            package_version_latest="1.1.0",
            has_update=True,
            added=["weapon:New Gun"],
        )
        count = create_pending_changes_from_report(db_session, report)
        assert count == 1
        pending = db_session.query(PendingChangeModel).all()
        assert len(pending) == 1
        assert pending[0].change_type == "added"
        assert pending[0].affected_entity == "weapon:New Gun"
        assert pending[0].source == "freshness_check"

    def test_creates_for_changed(self, db_session: Session):
        report = FreshnessReport(
            package_version_current="1.0.0",
            package_version_latest="1.1.0",
            has_update=True,
            changed=[EntityDiff("weapon", "Braton", "crit_chance", "0.12", "0.16")],
        )
        count = create_pending_changes_from_report(db_session, report)
        assert count == 1
        pending = db_session.query(PendingChangeModel).first()
        assert pending.change_type == "stat_change:crit_chance"
        assert pending.old_value == "0.12"
        assert pending.new_value == "0.16"

    def test_creates_for_removed(self, db_session: Session):
        report = FreshnessReport(
            package_version_current="1.0.0",
            package_version_latest="1.0.0",
            has_update=False,
            removed=["weapon:Old Gun"],
        )
        count = create_pending_changes_from_report(db_session, report)
        assert count == 1

    def test_empty_report_creates_nothing(self, db_session: Session):
        report = FreshnessReport(
            package_version_current="1.0.0",
            package_version_latest="1.0.0",
            has_update=False,
        )
        count = create_pending_changes_from_report(db_session, report)
        assert count == 0


# ---------------------------------------------------------------------------
# check_npm_version (mocked)
# ---------------------------------------------------------------------------

class TestCheckNpmVersion:
    def test_parse_versions(self, monkeypatch):
        import subprocess as sp

        def mock_run(cmd, **kwargs):
            if "view" in cmd:
                result = type("R", (), {"returncode": 0, "stdout": "1.2.3\n", "stderr": ""})()
                return result
            elif "ls" in cmd:
                data = {"dependencies": {"warframe-items": {"version": "1.2.0"}}}
                result = type("R", (), {"returncode": 0, "stdout": json.dumps(data), "stderr": ""})()
                return result
            return type("R", (), {"returncode": 1, "stdout": "", "stderr": ""})()

        monkeypatch.setattr(sp, "run", mock_run)
        from backend.maintenance.freshness import check_npm_version as cnv
        installed, latest = cnv()
        assert installed == "1.2.0"
        assert latest == "1.2.3"

    def test_handles_failure(self, monkeypatch):
        import subprocess as sp

        def mock_run(cmd, **kwargs):
            return type("R", (), {"returncode": 1, "stdout": "", "stderr": "error"})()

        monkeypatch.setattr(sp, "run", mock_run)
        from backend.maintenance.freshness import check_npm_version as cnv
        installed, latest = cnv()
        assert installed == "unknown"
        assert latest == "unknown"
