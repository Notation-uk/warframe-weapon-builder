"""
Database seed script.

Populates the database with game data from multiple sources:
1. Weapons from warframe-items npm package (extracted JSON)
2. Mods from hand-curated JSON (with structured effects)
3. Enemies from hand-curated JSON
4. Health layer damage modifiers from the formula engine's resistance tables
5. Overrides from overrides.json applied last

Usage:
    python -m backend.data.seed          # full seed
    python -m backend.data.seed --drop   # drop all tables first, then seed
    python -m backend.data.seed --extract  # re-extract warframe-items first

The script is idempotent: running it again will upsert (update-or-insert) records.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from .database import Base, engine, SessionLocal
from .models import (
    ArcaneModel,
    EnemyModel,
    FlaggedContentModel,
    HealthLayerModifierModel,
    ModModel,
    PendingChangeModel,
    WeaponModel,
)

DATA_DIR = Path(__file__).parent

# Variant prefixes that, when stripped, reveal the base mod name.
_STRIP_PREFIXES = (
    "Primed ", "Amalgam ", "Galvanized ", "Kuva ", "Tenet ",
    "Wraith ", "Vandal ", "Rakta ", "Prisma ", "Vaykor ",
    "Sancti ", "Synoid ", "Secura ",
)


def _derive_exclusion_group(name: str) -> str:
    """Strip known variant prefixes and normalise to a stable group key.

    Examples:
        "Serration"         → "serration"
        "Primed Serration"  → "serration"
        "Amalgam Serration" → "serration"
        "Hell's Chamber"    → "hells_chamber"
    """
    for prefix in _STRIP_PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    return re.sub(r"[\s\-]+", "_", name.lower().replace("'", "")).strip("_")
EXTRACTED_WEAPONS = DATA_DIR / "extracted_weapons.json"
EXTRACTED_MODS = DATA_DIR / "extracted_mods.json"
CURATED_MODS = DATA_DIR / "curated_mods.json"
CURATED_ENEMIES = DATA_DIR / "curated_enemies.json"
OVERRIDES_FILE = DATA_DIR / "overrides.json"


def extract_warframe_items() -> None:
    """Run the Node.js extraction script to produce JSON files."""
    script = DATA_DIR / "extract_warframe_items.mjs"
    print("Extracting data from warframe-items...")
    result = subprocess.run(
        ["node", str(script)],
        cwd=str(DATA_DIR.parent.parent),
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"Extraction failed:\n{result.stderr}")
        sys.exit(1)
    print(result.stdout.strip())


def load_json(path: Path) -> list | dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_overrides() -> dict:
    if OVERRIDES_FILE.exists():
        data = load_json(OVERRIDES_FILE)
        return data if isinstance(data, dict) else {}
    return {}


# ---------------------------------------------------------------------------
# Seed functions
# ---------------------------------------------------------------------------

def seed_weapons(session, overrides: dict) -> int:
    """Seed weapons from extracted JSON, then apply overrides."""
    if not EXTRACTED_WEAPONS.exists():
        print(f"WARNING: {EXTRACTED_WEAPONS} not found. Run with --extract first.")
        return 0

    weapons = load_json(EXTRACTED_WEAPONS)
    weapon_overrides = overrides.get("weapons", {})
    count = 0

    for w in weapons:
        name = w["name"]

        # Apply overrides if present
        if name in weapon_overrides:
            w.update(weapon_overrides[name])

        existing = session.query(WeaponModel).filter_by(name=name).first()
        if existing:
            # Update
            existing.weapon_type = w["weapon_type"]
            existing.base_damage = w["base_damage"]
            existing.fire_rate = w["fire_rate"]
            existing.reload_time = w["reload_time"]
            existing.magazine_size = w["magazine_size"]
            existing.crit_chance = w["crit_chance"]
            existing.crit_multiplier = w["crit_multiplier"]
            existing.status_chance = w["status_chance"]
            existing.aoe_radius = w.get("aoe_radius", 0)
            existing.is_incarnon = w.get("is_incarnon", False)
            existing.multishot = w.get("multishot", 1.0)
            existing.weapon_subtype = w.get("weapon_subtype")
            existing.description = w.get("description")
            existing.wiki_url = w.get("wiki_url")
        else:
            session.add(WeaponModel(
                name=name,
                weapon_type=w["weapon_type"],
                base_damage=w["base_damage"],
                fire_rate=w["fire_rate"],
                reload_time=w["reload_time"],
                magazine_size=w["magazine_size"],
                crit_chance=w["crit_chance"],
                crit_multiplier=w["crit_multiplier"],
                status_chance=w["status_chance"],
                aoe_radius=w.get("aoe_radius", 0),
                is_incarnon=w.get("is_incarnon", False),
                multishot=w.get("multishot", 1.0),
                weapon_subtype=w.get("weapon_subtype"),
                description=w.get("description"),
                wiki_url=w.get("wiki_url"),
            ))
        count += 1

    session.flush()
    return count


def seed_mods(session, overrides: dict) -> int:
    """
    Seed mods from curated JSON (structured effects).
    Also import names from extracted mods that aren't in curated set.
    Apply overrides last.
    """
    curated = load_json(CURATED_MODS) if CURATED_MODS.exists() else []
    mod_overrides = overrides.get("mods", {})
    count = 0

    # First: seed curated mods with full effect data.
    curated_names = set()
    for m in curated:
        name = m["name"]
        curated_names.add(name)

        if name in mod_overrides:
            m.update(mod_overrides[name])

        exclusion_group = m.get("exclusion_group") or _derive_exclusion_group(name)

        existing = session.query(ModModel).filter_by(name=name).first()
        if existing:
            existing.max_rank = m["max_rank"]
            existing.polarity = m.get("polarity", "")
            existing.tradeable = m.get("tradeable", True)
            existing.compatible_weapon_types = m.get("compatible_weapon_types", [])
            existing.effects = m["effects"]
            existing.description = m.get("description")
            existing.wiki_url = m.get("wiki_url")
            existing.source = "curated"
            existing.exclusion_group = exclusion_group
        else:
            session.add(ModModel(
                name=name,
                max_rank=m["max_rank"],
                polarity=m.get("polarity", ""),
                tradeable=m.get("tradeable", True),
                compatible_weapon_types=m.get("compatible_weapon_types", []),
                effects=m["effects"],
                description=m.get("description"),
                wiki_url=m.get("wiki_url"),
                source="curated",
                exclusion_group=exclusion_group,
            ))
        count += 1

    # Second: upsert remaining mods from extracted data (auto-parsed effects).
    if EXTRACTED_MODS.exists():
        extracted = load_json(EXTRACTED_MODS)
        for m in extracted:
            name = m["name"]
            if name in curated_names:
                continue  # curated data takes priority

            if name in mod_overrides:
                m.update(mod_overrides[name])

            exclusion_group = m.get("exclusion_group") or _derive_exclusion_group(name)

            existing = session.query(ModModel).filter_by(name=name).first()
            if existing:
                # Update in case the extraction now has parsed effects it didn't before.
                existing.max_rank = m.get("max_rank", 5)
                existing.polarity = m.get("polarity", "")
                existing.tradeable = m.get("tradeable", True)
                existing.compatible_weapon_types = m.get("compatible_weapon_types", [])
                existing.effects = m.get("effects", [])
                existing.description = m.get("description")
                existing.wiki_url = m.get("wiki_url")
                existing.raw_stats = m.get("raw_stats", [])
                existing.source = m.get("source", "extracted")
                existing.weapon_subtype = m.get("weapon_subtype")
                existing.is_weapon_specific = m.get("is_weapon_specific", False)
                existing.exclusion_group = exclusion_group
            else:
                session.add(ModModel(
                    name=name,
                    max_rank=m.get("max_rank", 5),
                    polarity=m.get("polarity", ""),
                    tradeable=m.get("tradeable", True),
                    compatible_weapon_types=m.get("compatible_weapon_types", []),
                    effects=m.get("effects", []),
                    description=m.get("description"),
                    wiki_url=m.get("wiki_url"),
                    raw_stats=m.get("raw_stats", []),
                    source=m.get("source", "extracted"),
                    weapon_subtype=m.get("weapon_subtype"),
                    is_weapon_specific=m.get("is_weapon_specific", False),
                    exclusion_group=exclusion_group,
                ))
                count += 1

    session.flush()
    return count


def seed_enemies(session, overrides: dict) -> int:
    """Seed enemies from curated JSON."""
    enemies = load_json(CURATED_ENEMIES) if CURATED_ENEMIES.exists() else []
    enemy_overrides = overrides.get("enemies", {})
    count = 0

    for e in enemies:
        name = e["name"]

        if name in enemy_overrides:
            e.update(enemy_overrides[name])

        existing = session.query(EnemyModel).filter_by(name=name).first()
        if existing:
            existing.faction = e["faction"]
            existing.base_level = e["base_level"]
            existing.health_layers = e["health_layers"]
        else:
            session.add(EnemyModel(
                name=name,
                faction=e["faction"],
                base_level=e["base_level"],
                health_layers=e["health_layers"],
            ))
        count += 1

    session.flush()
    return count


def seed_health_layer_modifiers(session) -> int:
    """
    Seed the health layer modifier lookup table from the formula engine's
    resistance_tables.py — this is the single source of truth.
    """
    from backend.formula.resistance_tables import DAMAGE_MODIFIERS

    count = 0
    for health_type, modifiers in DAMAGE_MODIFIERS.items():
        for damage_type, modifier_value in modifiers.items():
            existing = (
                session.query(HealthLayerModifierModel)
                .filter_by(
                    health_type=health_type.value,
                    damage_type=damage_type.value,
                )
                .first()
            )
            if existing:
                existing.modifier = modifier_value
            else:
                session.add(HealthLayerModifierModel(
                    health_type=health_type.value,
                    damage_type=damage_type.value,
                    modifier=modifier_value,
                ))
            count += 1

    session.flush()
    return count


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def create_tables(drop_first: bool = False) -> None:
    """Create all tables. Optionally drop them first."""
    if drop_first:
        print("Dropping all tables...")
        Base.metadata.drop_all(engine)
    print("Creating tables...")
    Base.metadata.create_all(engine)


def run_seed(do_extract: bool = False, drop_first: bool = False) -> None:
    """Run the full seed process."""
    if do_extract:
        extract_warframe_items()

    create_tables(drop_first=drop_first)
    overrides = load_overrides()

    session = SessionLocal()
    try:
        weapon_count = seed_weapons(session, overrides)
        print(f"Seeded {weapon_count} weapons")

        mod_count = seed_mods(session, overrides)
        print(f"Seeded {mod_count} mods")

        enemy_count = seed_enemies(session, overrides)
        print(f"Seeded {enemy_count} enemies")

        modifier_count = seed_health_layer_modifiers(session)
        print(f"Seeded {modifier_count} health layer modifiers")

        session.commit()
        print("Seed complete!")
    except Exception as e:
        session.rollback()
        print(f"Seed failed: {e}")
        raise
    finally:
        session.close()


if __name__ == "__main__":
    do_extract = "--extract" in sys.argv
    drop_first = "--drop" in sys.argv
    run_seed(do_extract=do_extract, drop_first=drop_first)
