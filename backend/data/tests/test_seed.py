"""
Tests for the seed script and data models.

Uses SQLite in-memory to avoid requiring a live Postgres instance.
Validates that:
1. All models can be created
2. Seed data loads correctly
3. Overrides are applied
4. Data integrity is maintained
"""

import json
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.data.database import Base
from backend.data.models import (
    ArcaneModel,
    EnemyModel,
    HealthLayerModifierModel,
    ModModel,
    WeaponModel,
)

DATA_DIR = Path(__file__).parent.parent


@pytest.fixture
def db_session():
    """Create an in-memory SQLite database for testing."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)
    session = TestSession()
    yield session
    session.close()


class TestModelsCreation:
    def test_weapon_model(self, db_session: Session):
        weapon = WeaponModel(
            name="Test Weapon",
            weapon_type="Primary",
            base_damage={"Impact": 10.0, "Slash": 15.0},
            fire_rate=5.0,
            reload_time=2.0,
            magazine_size=30,
            crit_chance=0.25,
            crit_multiplier=2.0,
            status_chance=0.20,
        )
        db_session.add(weapon)
        db_session.commit()

        result = db_session.query(WeaponModel).filter_by(name="Test Weapon").first()
        assert result is not None
        assert result.name == "Test Weapon"
        assert result.weapon_type == "Primary"
        assert result.base_damage["Impact"] == 10.0
        assert result.fire_rate == 5.0

    def test_mod_model(self, db_session: Session):
        mod = ModModel(
            name="Test Mod",
            max_rank=5,
            polarity="V",
            effects=[{"effect_type": "additive_damage", "value": 1.65}],
            compatible_weapon_types=["Primary"],
        )
        db_session.add(mod)
        db_session.commit()

        result = db_session.query(ModModel).filter_by(name="Test Mod").first()
        assert result is not None
        assert result.effects[0]["value"] == 1.65

    def test_enemy_model(self, db_session: Session):
        enemy = EnemyModel(
            name="Test Enemy",
            faction="Grineer",
            base_level=1,
            health_layers=[
                {"health_type": "Ferrite Armour", "base_value": 100},
                {"health_type": "Cloned Flesh", "base_value": 100},
            ],
        )
        db_session.add(enemy)
        db_session.commit()

        result = db_session.query(EnemyModel).filter_by(name="Test Enemy").first()
        assert result is not None
        assert len(result.health_layers) == 2

    def test_health_layer_modifier(self, db_session: Session):
        modifier = HealthLayerModifierModel(
            health_type="Ferrite Armour",
            damage_type="Corrosive",
            modifier=0.75,
        )
        db_session.add(modifier)
        db_session.commit()

        result = db_session.query(HealthLayerModifierModel).first()
        assert result.modifier == 0.75

    def test_arcane_model(self, db_session: Session):
        arcane = ArcaneModel(
            name="Arcane Avenger",
            description="On damaged: crit chance",
            max_rank=5,
            parsed_effects={"effect_type": "crit_chance", "value": 0.45},
        )
        db_session.add(arcane)
        db_session.commit()

        result = db_session.query(ArcaneModel).filter_by(name="Arcane Avenger").first()
        assert result is not None
        assert result.parsed_effects["value"] == 0.45


class TestExtractedDataIntegrity:
    def test_extracted_weapons_valid_json(self):
        path = DATA_DIR / "extracted_weapons.json"
        if not path.exists():
            pytest.skip("extracted_weapons.json not found")
        with open(path) as f:
            weapons = json.load(f)
        assert isinstance(weapons, list)
        assert len(weapons) > 100  # should have hundreds of weapons

        # Validate structure of each weapon
        for w in weapons:
            assert "name" in w
            assert "weapon_type" in w
            assert w["weapon_type"] in ("Primary", "Secondary", "Melee")
            assert "base_damage" in w
            assert isinstance(w["base_damage"], dict)
            assert "fire_rate" in w
            assert "crit_chance" in w

    def test_curated_mods_valid(self):
        path = DATA_DIR / "curated_mods.json"
        with open(path) as f:
            mods = json.load(f)
        assert isinstance(mods, list)
        assert len(mods) > 20

        valid_effects = {
            "additive_damage", "multishot", "elemental", "faction",
            "crit_chance", "crit_multiplier", "status_chance", "fire_rate", "other",
        }
        for m in mods:
            assert "name" in m
            assert "max_rank" in m
            assert "effects" in m
            for e in m["effects"]:
                assert e["effect_type"] in valid_effects

    def test_curated_enemies_valid(self):
        path = DATA_DIR / "curated_enemies.json"
        with open(path) as f:
            enemies = json.load(f)
        assert isinstance(enemies, list)
        assert len(enemies) > 10

        for e in enemies:
            assert "name" in e
            assert "faction" in e
            assert "base_level" in e
            assert "health_layers" in e
            assert len(e["health_layers"]) > 0

    def test_overrides_file_exists_and_valid(self):
        path = DATA_DIR / "overrides.json"
        assert path.exists(), "overrides.json must exist from day one"
        with open(path) as f:
            data = json.load(f)
        assert isinstance(data, dict)
        assert "weapons" in data
        assert "mods" in data
        assert "enemies" in data


class TestSeedFunctions:
    def test_seed_weapons_into_db(self, db_session: Session):
        """Seed extracted weapons into the test DB."""
        path = DATA_DIR / "extracted_weapons.json"
        if not path.exists():
            pytest.skip("extracted_weapons.json not found")

        with open(path) as f:
            weapons = json.load(f)

        for w in weapons[:10]:  # just seed 10 for speed
            db_session.add(WeaponModel(
                name=w["name"],
                weapon_type=w["weapon_type"],
                base_damage=w["base_damage"],
                fire_rate=w["fire_rate"],
                reload_time=w["reload_time"],
                magazine_size=w["magazine_size"],
                crit_chance=w["crit_chance"],
                crit_multiplier=w["crit_multiplier"],
                status_chance=w["status_chance"],
            ))
        db_session.commit()

        count = db_session.query(WeaponModel).count()
        assert count == 10

    def test_seed_curated_mods_into_db(self, db_session: Session):
        """Seed curated mods into the test DB."""
        path = DATA_DIR / "curated_mods.json"
        with open(path) as f:
            mods = json.load(f)

        for m in mods:
            db_session.add(ModModel(
                name=m["name"],
                max_rank=m["max_rank"],
                polarity=m.get("polarity", ""),
                effects=m["effects"],
                compatible_weapon_types=m.get("compatible_weapon_types", []),
            ))
        db_session.commit()

        count = db_session.query(ModModel).count()
        assert count == len(mods)

        # Verify Serration specifically
        serr = db_session.query(ModModel).filter_by(name="Serration").first()
        assert serr is not None
        assert serr.effects[0]["effect_type"] == "additive_damage"
        assert serr.effects[0]["value"] == 1.65

    def test_seed_enemies_into_db(self, db_session: Session):
        path = DATA_DIR / "curated_enemies.json"
        with open(path) as f:
            enemies = json.load(f)

        for e in enemies:
            db_session.add(EnemyModel(
                name=e["name"],
                faction=e["faction"],
                base_level=e["base_level"],
                health_layers=e["health_layers"],
            ))
        db_session.commit()

        count = db_session.query(EnemyModel).count()
        assert count == len(enemies)

    def test_seed_health_layer_modifiers(self, db_session: Session):
        """Seed from resistance_tables.py into DB."""
        from backend.formula.resistance_tables import DAMAGE_MODIFIERS

        for health_type, modifiers in DAMAGE_MODIFIERS.items():
            for damage_type, value in modifiers.items():
                db_session.add(HealthLayerModifierModel(
                    health_type=health_type.value,
                    damage_type=damage_type.value,
                    modifier=value,
                ))
        db_session.commit()

        count = db_session.query(HealthLayerModifierModel).count()
        assert count > 30  # should have many modifier entries

        # Verify a specific known value
        result = (
            db_session.query(HealthLayerModifierModel)
            .filter_by(health_type="Ferrite Armour", damage_type="Corrosive")
            .first()
        )
        assert result is not None
        assert result.modifier == 0.75

    def test_overrides_application(self, db_session: Session):
        """Test that overrides modify weapon data."""
        weapon = WeaponModel(
            name="Override Test",
            weapon_type="Primary",
            base_damage={"Impact": 10.0},
            fire_rate=5.0,
            reload_time=2.0,
            magazine_size=30,
            crit_chance=0.25,
            crit_multiplier=2.0,
            status_chance=0.20,
        )
        db_session.add(weapon)
        db_session.commit()

        # Simulate applying an override
        override = {"fire_rate": 8.0, "crit_chance": 0.30}
        w = db_session.query(WeaponModel).filter_by(name="Override Test").first()
        w.fire_rate = override["fire_rate"]
        w.crit_chance = override["crit_chance"]
        db_session.commit()

        updated = db_session.query(WeaponModel).filter_by(name="Override Test").first()
        assert updated.fire_rate == 8.0
        assert updated.crit_chance == 0.30

    def test_upsert_idempotency(self, db_session: Session):
        """Seeding the same weapon twice should update, not duplicate."""
        for _ in range(2):
            existing = db_session.query(WeaponModel).filter_by(name="Braton").first()
            if existing:
                existing.fire_rate = 9.0
            else:
                db_session.add(WeaponModel(
                    name="Braton",
                    weapon_type="Primary",
                    base_damage={"Impact": 5.0},
                    fire_rate=9.0,
                    reload_time=2.0,
                    magazine_size=45,
                    crit_chance=0.12,
                    crit_multiplier=1.6,
                    status_chance=0.06,
                ))
            db_session.commit()

        count = db_session.query(WeaponModel).filter_by(name="Braton").count()
        assert count == 1
