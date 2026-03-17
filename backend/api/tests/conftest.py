"""
Shared fixtures for API tests.

Uses an in-memory SQLite database so tests run fast and don't need PostgreSQL.
Seeds a small set of weapons, mods, and enemies that mirror the formula-engine
fixtures so we can verify end-to-end correctness.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.app import create_app
from backend.data.database import Base, get_db
from backend.data.models import EnemyModel, ModModel, WeaponModel


# ---------------------------------------------------------------------------
# SQLite in-memory engine (with JSON workaround)
# ---------------------------------------------------------------------------

SQLALCHEMY_TEST_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# SQLite doesn't enforce FKs by default — enable them.
@event.listens_for(engine, "connect")
def _set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(bind=engine, class_=Session, expire_on_commit=False)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def db_session():
    """Create all tables, yield a session, then drop everything."""
    # Create tables using SQLite-compatible DDL.
    # We need to handle the PostgreSQL-specific JSON type → SQLite TEXT fallback.
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def client(db_session: Session):
    """TestClient wired to the in-memory DB."""
    app = create_app()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Seed helpers — small data set for testing
# ---------------------------------------------------------------------------

@pytest.fixture
def seed_weapons(db_session: Session) -> list[WeaponModel]:
    """Seed 3 weapons matching the formula-engine test fixtures."""
    weapons = [
        WeaponModel(
            name="Braton Prime",
            weapon_type="Primary",
            base_damage={"Impact": 7.5, "Puncture": 7.5, "Slash": 10.0},
            fire_rate=9.17,
            reload_time=2.15,
            magazine_size=75,
            crit_chance=0.12,
            crit_multiplier=2.0,
            status_chance=0.26,
            multishot=1.0,
        ),
        WeaponModel(
            name="Ignis Wraith",
            weapon_type="Primary",
            base_damage={"Heat": 35.0},
            fire_rate=8.0,
            reload_time=1.7,
            magazine_size=200,
            crit_chance=0.17,
            crit_multiplier=2.5,
            status_chance=0.29,
            aoe_radius=5.0,
            multishot=1.0,
        ),
        WeaponModel(
            name="Rubico Prime",
            weapon_type="Primary",
            base_damage={"Impact": 53.4, "Puncture": 186.9, "Slash": 26.7},
            fire_rate=3.67,
            reload_time=2.0,
            magazine_size=5,
            crit_chance=0.38,
            crit_multiplier=3.0,
            status_chance=0.16,
            multishot=1.0,
        ),
    ]
    db_session.add_all(weapons)
    db_session.commit()
    for w in weapons:
        db_session.refresh(w)
    return weapons


@pytest.fixture
def seed_mods(db_session: Session) -> list[ModModel]:
    """Seed core mods with structured effects."""
    mods = [
        ModModel(
            name="Serration",
            max_rank=10,
            polarity="V",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "additive_damage", "value": 1.65}],
        ),
        ModModel(
            name="Split Chamber",
            max_rank=5,
            polarity="V",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "multishot", "value": 0.90}],
        ),
        ModModel(
            name="Point Strike",
            max_rank=5,
            polarity="V",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "crit_chance", "value": 1.50}],
        ),
        ModModel(
            name="Vital Sense",
            max_rank=5,
            polarity="",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "crit_multiplier", "value": 1.20}],
        ),
        ModModel(
            name="Stormbringer",
            max_rank=5,
            polarity="",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "elemental", "value": 0.90, "damage_type": "Electricity"}],
        ),
        ModModel(
            name="Infected Clip",
            max_rank=5,
            polarity="",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "elemental", "value": 0.90, "damage_type": "Toxin"}],
        ),
        ModModel(
            name="Bane of Grineer",
            max_rank=5,
            polarity="",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[{"effect_type": "faction", "value": 0.30}],
        ),
        ModModel(
            name="Empty Mod",
            max_rank=5,
            polarity="",
            tradeable=True,
            compatible_weapon_types=["Primary"],
            effects=[],
        ),
    ]
    db_session.add_all(mods)
    db_session.commit()
    for m in mods:
        db_session.refresh(m)
    return mods


@pytest.fixture
def seed_enemies(db_session: Session) -> list[EnemyModel]:
    """Seed 3 enemies."""
    enemies = [
        EnemyModel(
            name="Grineer Lancer",
            faction="Grineer",
            base_level=1,
            health_layers=[
                {"health_type": "Ferrite Armour", "base_value": 100.0},
                {"health_type": "Cloned Flesh", "base_value": 100.0},
            ],
        ),
        EnemyModel(
            name="Corpus Crewman",
            faction="Corpus",
            base_level=1,
            health_layers=[
                {"health_type": "Shield", "base_value": 50.0},
                {"health_type": "Flesh", "base_value": 60.0},
            ],
        ),
        EnemyModel(
            name="Corrupted Heavy Gunner",
            faction="Corrupted",
            base_level=8,
            health_layers=[
                {"health_type": "Ferrite Armour", "base_value": 500.0},
                {"health_type": "Cloned Flesh", "base_value": 700.0},
            ],
        ),
    ]
    db_session.add_all(enemies)
    db_session.commit()
    for e in enemies:
        db_session.refresh(e)
    return enemies


@pytest.fixture
def seed_all(seed_weapons, seed_mods, seed_enemies):
    """Convenience fixture that seeds everything."""
    return {
        "weapons": seed_weapons,
        "mods": seed_mods,
        "enemies": seed_enemies,
    }
