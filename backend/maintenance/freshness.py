"""
Data freshness checker.

Diffs current extracted JSON against a fresh extraction to detect
added, removed, and changed weapons/mods. Creates PendingChange
records for human review.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from backend.data.models import PendingChangeModel

# Fields compared when diffing weapons
WEAPON_DIFF_FIELDS = [
    "base_damage",
    "fire_rate",
    "reload_time",
    "magazine_size",
    "crit_chance",
    "crit_multiplier",
    "status_chance",
    "multishot",
]

# Fields compared when diffing mods
MOD_DIFF_FIELDS = [
    "effects",
    "max_rank",
    "compatible_weapon_types",
]


@dataclass(frozen=True)
class EntityDiff:
    """A single field-level change for a named entity."""

    entity_type: str  # "weapon" or "mod"
    name: str
    field: str
    old_value: str  # JSON-serialised
    new_value: str  # JSON-serialised


@dataclass(frozen=True)
class FreshnessReport:
    """Result of comparing old vs new extracted data."""

    package_version_current: str
    package_version_latest: str
    has_update: bool
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    changed: list[EntityDiff] = field(default_factory=list)
    unchanged_count: int = 0


# ---------------------------------------------------------------------------
# npm version helpers
# ---------------------------------------------------------------------------

def check_npm_version(package_name: str = "warframe-items") -> tuple[str, str]:
    """Return (installed_version, latest_version) for an npm package."""
    # Get latest from registry
    try:
        result = subprocess.run(
            ["npm", "view", package_name, "version"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        latest = result.stdout.strip() if result.returncode == 0 else "unknown"
    except (subprocess.TimeoutExpired, FileNotFoundError):
        latest = "unknown"

    # Get installed version
    try:
        result = subprocess.run(
            ["npm", "ls", package_name, "--json"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode == 0:
            data = json.loads(result.stdout)
            deps = data.get("dependencies", {})
            installed = deps.get(package_name, {}).get("version", "unknown")
        else:
            installed = "unknown"
    except (subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError):
        installed = "unknown"

    return installed, latest


# ---------------------------------------------------------------------------
# Diff logic (pure functions)
# ---------------------------------------------------------------------------

def _load_entity_dict(path: Path) -> dict[str, dict]:
    """Load a JSON file into a name-keyed dict."""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        items = json.load(f)
    return {item["name"]: item for item in items}


def diff_entity_lists(
    old: dict[str, dict],
    new: dict[str, dict],
    entity_type: str,
    fields_to_compare: list[str],
) -> tuple[list[str], list[str], list[EntityDiff]]:
    """
    Compare old vs new entity dicts.

    Returns (added_names, removed_names, field_changes).
    """
    old_names = set(old.keys())
    new_names = set(new.keys())

    added = sorted(new_names - old_names)
    removed = sorted(old_names - new_names)
    changed: list[EntityDiff] = []

    for name in sorted(old_names & new_names):
        old_entity = old[name]
        new_entity = new[name]

        for fld in fields_to_compare:
            old_val = old_entity.get(fld)
            new_val = new_entity.get(fld)
            if old_val != new_val:
                changed.append(EntityDiff(
                    entity_type=entity_type,
                    name=name,
                    field=fld,
                    old_value=json.dumps(old_val),
                    new_value=json.dumps(new_val),
                ))

    return added, removed, changed


# ---------------------------------------------------------------------------
# Full workflow
# ---------------------------------------------------------------------------

def run_freshness_check(
    data_dir: Path,
    do_extract: bool = False,
) -> FreshnessReport:
    """
    Full freshness check workflow.

    1. Check npm versions
    2. Optionally re-extract (stash old files first)
    3. Diff old vs new for weapons and mods
    4. Return FreshnessReport
    """
    installed, latest = check_npm_version()
    has_update = installed != latest and latest != "unknown" and installed != "unknown"

    weapons_path = data_dir / "extracted_weapons.json"
    mods_path = data_dir / "extracted_mods.json"

    if do_extract:
        # Stash old files
        old_weapons_path = data_dir / "extracted_weapons.old.json"
        old_mods_path = data_dir / "extracted_mods.old.json"

        if weapons_path.exists():
            shutil.copy2(weapons_path, old_weapons_path)
        if mods_path.exists():
            shutil.copy2(mods_path, old_mods_path)

        # Run extraction
        script = data_dir / "extract_warframe_items.mjs"
        subprocess.run(
            ["node", str(script)],
            cwd=str(data_dir.parent.parent),
            capture_output=True,
            text=True,
        )

        # Load old and new
        old_weapons = _load_entity_dict(old_weapons_path)
        new_weapons = _load_entity_dict(weapons_path)
        old_mods = _load_entity_dict(old_mods_path)
        new_mods = _load_entity_dict(mods_path)

        # Clean up stashed files
        old_weapons_path.unlink(missing_ok=True)
        old_mods_path.unlink(missing_ok=True)
    else:
        # Non-destructive: just report version info, no diff
        return FreshnessReport(
            package_version_current=installed,
            package_version_latest=latest,
            has_update=has_update,
        )

    w_added, w_removed, w_changed = diff_entity_lists(
        old_weapons, new_weapons, "weapon", WEAPON_DIFF_FIELDS,
    )
    m_added, m_removed, m_changed = diff_entity_lists(
        old_mods, new_mods, "mod", MOD_DIFF_FIELDS,
    )

    all_added = [f"weapon:{n}" for n in w_added] + [f"mod:{n}" for n in m_added]
    all_removed = [f"weapon:{n}" for n in w_removed] + [f"mod:{n}" for n in m_removed]
    all_changed = w_changed + m_changed

    total_old = len(old_weapons) + len(old_mods)
    unchanged = total_old - len(w_removed) - len(m_removed) - len({c.name for c in all_changed})

    return FreshnessReport(
        package_version_current=installed,
        package_version_latest=latest,
        has_update=has_update,
        added=all_added,
        removed=all_removed,
        changed=all_changed,
        unchanged_count=max(0, unchanged),
    )


# ---------------------------------------------------------------------------
# Persist diffs as PendingChange rows
# ---------------------------------------------------------------------------

def create_pending_changes_from_report(
    session: Session,
    report: FreshnessReport,
) -> int:
    """Insert PendingChangeModel rows for each diff. Returns count created."""
    now = datetime.now(timezone.utc).isoformat()
    count = 0

    for name in report.added:
        session.add(PendingChangeModel(
            source="freshness_check",
            affected_entity=name,
            change_type="added",
            old_value=None,
            new_value=None,
            confidence=1.0,
            raw_text=f"New entity detected: {name}",
            status="pending",
            created_at=now,
        ))
        count += 1

    for name in report.removed:
        session.add(PendingChangeModel(
            source="freshness_check",
            affected_entity=name,
            change_type="removed",
            old_value=None,
            new_value=None,
            confidence=1.0,
            raw_text=f"Entity removed: {name}",
            status="pending",
            created_at=now,
        ))
        count += 1

    for diff in report.changed:
        session.add(PendingChangeModel(
            source="freshness_check",
            affected_entity=f"{diff.entity_type}:{diff.name}",
            change_type=f"stat_change:{diff.field}",
            old_value=diff.old_value,
            new_value=diff.new_value,
            confidence=1.0,
            raw_text=f"{diff.name}.{diff.field}: {diff.old_value} → {diff.new_value}",
            status="pending",
            created_at=now,
        ))
        count += 1

    session.flush()
    return count
