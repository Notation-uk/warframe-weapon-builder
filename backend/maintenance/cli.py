"""
Maintenance CLI.

Usage:
    python -m backend.maintenance check           — check npm version
    python -m backend.maintenance diff             — re-extract and show diff
    python -m backend.maintenance diff --apply     — re-extract, diff, create PendingChanges
    python -m backend.maintenance scan             — scan latest patch notes
    python -m backend.maintenance overrides        — print current overrides
    python -m backend.maintenance review           — list pending changes

Exit codes: 0 = no updates, 1 = updates found, 2 = error
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
OVERRIDES_PATH = DATA_DIR / "overrides.json"


def cmd_check(args: argparse.Namespace) -> int:
    """Check npm package version."""
    from .freshness import check_npm_version

    installed, latest = check_npm_version()
    print(f"warframe-items  installed: {installed}  latest: {latest}")

    if installed == latest:
        print("Up to date.")
        return 0
    elif latest == "unknown" or installed == "unknown":
        print("Could not determine version status.")
        return 2
    else:
        print("Update available!")
        return 1


def cmd_diff(args: argparse.Namespace) -> int:
    """Re-extract and show diff."""
    from .freshness import create_pending_changes_from_report, run_freshness_check

    report = run_freshness_check(DATA_DIR, do_extract=True)

    print(f"warframe-items  installed: {report.package_version_current}  latest: {report.package_version_latest}")
    print(f"Added:     {len(report.added)}")
    print(f"Removed:   {len(report.removed)}")
    print(f"Changed:   {len(report.changed)}")
    print(f"Unchanged: {report.unchanged_count}")

    if report.added:
        print("\n--- Added ---")
        for name in report.added:
            print(f"  + {name}")

    if report.removed:
        print("\n--- Removed ---")
        for name in report.removed:
            print(f"  - {name}")

    if report.changed:
        print("\n--- Changed ---")
        for diff in report.changed:
            print(f"  ~ {diff.name}.{diff.field}: {diff.old_value} → {diff.new_value}")

    has_changes = bool(report.added or report.removed or report.changed)

    if has_changes and args.apply:
        from backend.data.database import SessionLocal
        session = SessionLocal()
        try:
            count = create_pending_changes_from_report(session, report)
            session.commit()
            print(f"\nCreated {count} pending changes.")
        except Exception as e:
            session.rollback()
            print(f"\nFailed to create pending changes: {e}", file=sys.stderr)
            return 2
        finally:
            session.close()

    return 1 if has_changes else 0


def cmd_scan(args: argparse.Namespace) -> int:
    """Scan latest patch notes."""
    from .changelog_scanner import scan_latest_patches
    from backend.data.database import SessionLocal

    session = SessionLocal()
    try:
        changes = scan_latest_patches(session, DATA_DIR, limit=args.limit)
        session.commit()
        print(f"Created {len(changes)} pending changes from patch notes.")
        for c in changes:
            print(f"  [{c.confidence:.0%}] {c.affected_entity}: {c.change_type}")
        return 1 if changes else 0
    except Exception as e:
        session.rollback()
        print(f"Scan failed: {e}", file=sys.stderr)
        return 2
    finally:
        session.close()


def cmd_overrides(args: argparse.Namespace) -> int:
    """Print current overrides."""
    from .overrides import load_overrides

    data = load_overrides(OVERRIDES_PATH)
    print(json.dumps(data, indent=2))
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    """List pending changes."""
    from backend.data.database import SessionLocal
    from backend.data.models import PendingChangeModel

    session = SessionLocal()
    try:
        changes = (
            session.query(PendingChangeModel)
            .filter(PendingChangeModel.status == "pending")
            .order_by(PendingChangeModel.id)
            .all()
        )
        if not changes:
            print("No pending changes.")
            return 0

        print(f"Found {len(changes)} pending change(s):\n")
        for c in changes:
            print(f"  #{c.id}  {c.affected_entity}")
            print(f"        type: {c.change_type}  source: {c.source}")
            if c.old_value and c.new_value:
                print(f"        {c.old_value} → {c.new_value}")
            if c.confidence is not None:
                print(f"        confidence: {c.confidence:.0%}")
            print()
        return 0
    finally:
        session.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="backend.maintenance",
        description="Warframe Build Optimiser — Maintenance Tools",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("check", help="Check npm package version")

    diff_parser = subparsers.add_parser("diff", help="Re-extract and show diff")
    diff_parser.add_argument("--apply", action="store_true", help="Create PendingChange records")

    scan_parser = subparsers.add_parser("scan", help="Scan latest patch notes")
    scan_parser.add_argument("--limit", type=int, default=3, help="Number of patch note pages to scan")

    subparsers.add_parser("overrides", help="Print current overrides")
    subparsers.add_parser("review", help="List pending changes")

    args = parser.parse_args()

    handlers = {
        "check": cmd_check,
        "diff": cmd_diff,
        "scan": cmd_scan,
        "overrides": cmd_overrides,
        "review": cmd_review,
    }

    sys.exit(handlers[args.command](args))
