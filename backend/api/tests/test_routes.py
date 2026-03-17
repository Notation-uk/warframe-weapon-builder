"""
Tests for all API routes.

Covers:
- GET /weapons — list, search, filter, pagination
- GET /weapons/{id} — detail, not found
- GET /mods — list, search, filter by effect type / weapon type / has_effects
- GET /enemies — list, search, filter by faction
- POST /optimise — happy path, not found, defaults
- POST /preview — happy path, not found
- Health check
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


# ===========================================================================
# Health Check
# ===========================================================================

class TestHealthCheck:
    def test_health(self, client: TestClient):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}


# ===========================================================================
# GET /api/weapons
# ===========================================================================

class TestListWeapons:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/weapons")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_all(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 3
        names = {w["name"] for w in data}
        assert names == {"Braton Prime", "Ignis Wraith", "Rubico Prime"}

    def test_search_by_name(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"search": "braton"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Braton Prime"

    def test_search_case_insensitive(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"search": "IGNIS"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Ignis Wraith"

    def test_search_no_match(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"search": "nonexistent"})
        assert resp.json() == []

    def test_filter_by_type(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"weapon_type": "Primary"})
        data = resp.json()
        assert len(data) == 3  # All 3 are primary

    def test_pagination_limit(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"limit": 2})
        data = resp.json()
        assert len(data) == 2

    def test_pagination_offset(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"limit": 2, "offset": 2})
        data = resp.json()
        assert len(data) == 1  # 3 total, skip 2 → 1 left

    def test_weapon_summary_shape(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons")
        w = resp.json()[0]  # Sorted alphabetically → Braton Prime first
        assert w["name"] == "Braton Prime"
        assert "id" in w
        assert "weapon_type" in w
        assert "base_damage" in w
        assert "total_damage" in w
        assert "fire_rate" in w
        assert "crit_chance" in w
        assert "crit_multiplier" in w
        assert "status_chance" in w
        # Summary should NOT have detail-only fields.
        assert "reload_time" not in w
        assert "magazine_size" not in w

    def test_total_damage_computed(self, client: TestClient, seed_weapons):
        resp = client.get("/api/weapons", params={"search": "Braton"})
        w = resp.json()[0]
        # 7.5 + 7.5 + 10.0 = 25.0
        assert w["total_damage"] == pytest.approx(25.0)


# ===========================================================================
# GET /api/weapons/{id}
# ===========================================================================

class TestGetWeapon:
    def test_found(self, client: TestClient, seed_weapons):
        weapon_id = seed_weapons[0].id
        resp = client.get(f"/api/weapons/{weapon_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Braton Prime"
        # Detail should include additional fields.
        assert "reload_time" in data
        assert "magazine_size" in data
        assert "multishot" in data
        assert data["reload_time"] == pytest.approx(2.15)
        assert data["magazine_size"] == 75

    def test_not_found(self, client: TestClient):
        resp = client.get("/api/weapons/99999")
        assert resp.status_code == 404
        assert "not found" in resp.json()["detail"].lower()


# ===========================================================================
# GET /api/mods
# ===========================================================================

class TestListMods:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/mods")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_all(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"limit": 100})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 8

    def test_search_by_name(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"search": "serration"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Serration"

    def test_filter_by_effect_type(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"effect_type": "multishot"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Split Chamber"

    def test_filter_by_effect_type_elemental(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"effect_type": "elemental"})
        data = resp.json()
        names = {m["name"] for m in data}
        assert names == {"Stormbringer", "Infected Clip"}

    def test_filter_by_weapon_type(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"weapon_type": "Primary"})
        data = resp.json()
        assert len(data) == 8  # All seeded mods are Primary-compatible

    def test_filter_has_effects_true(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"has_effects": True})
        data = resp.json()
        # "Empty Mod" has no effects → should be excluded.
        names = {m["name"] for m in data}
        assert "Empty Mod" not in names
        assert len(data) == 7

    def test_filter_has_effects_false_returns_all(self, client: TestClient, seed_mods):
        """has_effects=false shouldn't filter anything out."""
        resp = client.get("/api/mods", params={"has_effects": False, "limit": 100})
        data = resp.json()
        assert len(data) == 8

    def test_mod_summary_shape(self, client: TestClient, seed_mods):
        resp = client.get("/api/mods", params={"search": "Serration"})
        m = resp.json()[0]
        assert "id" in m
        assert "name" in m
        assert "max_rank" in m
        assert "polarity" in m
        assert "effects" in m
        assert len(m["effects"]) == 1
        eff = m["effects"][0]
        assert eff["effect_type"] == "additive_damage"
        assert eff["value"] == pytest.approx(1.65)


# ===========================================================================
# GET /api/enemies
# ===========================================================================

class TestListEnemies:
    def test_empty_db(self, client: TestClient):
        resp = client.get("/api/enemies")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_returns_all(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies")
        data = resp.json()
        assert len(data) == 3

    def test_search_by_name(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies", params={"search": "lancer"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Grineer Lancer"

    def test_filter_by_faction(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies", params={"faction": "Grineer"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Grineer Lancer"

    def test_filter_faction_corpus(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies", params={"faction": "Corpus"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["name"] == "Corpus Crewman"

    def test_pagination(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies", params={"limit": 1, "offset": 0})
        data = resp.json()
        assert len(data) == 1

    def test_enemy_summary_shape(self, client: TestClient, seed_enemies):
        resp = client.get("/api/enemies", params={"search": "Lancer"})
        e = resp.json()[0]
        assert "id" in e
        assert e["name"] == "Grineer Lancer"
        assert e["faction"] == "Grineer"
        assert e["base_level"] == 1
        assert len(e["health_layers"]) == 2
        layer = e["health_layers"][0]
        assert "health_type" in layer
        assert "base_value" in layer


# ===========================================================================
# POST /api/optimise
# ===========================================================================

class TestOptimise:
    def test_happy_path(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        weapon_id = weapons[0].id  # Braton Prime
        mod_ids = [m.id for m in mods if m.effects]  # All mods with effects
        enemy_id = enemies[0].id  # Grineer Lancer

        resp = client.post("/api/optimise", json={
            "weapon_id": weapon_id,
            "mod_ids": mod_ids,
            "enemy_config": {"enemy_id": enemy_id, "level": 30},
            "dps_mode": "single_shot_max",
            "target_faction": "Grineer",
            "beam_width": 10,
            "top_n": 3,
        })
        assert resp.status_code == 200
        data = resp.json()

        assert data["weapon_name"] == "Braton Prime"
        assert data["enemy_name"] == "Grineer Lancer"
        assert data["dps_mode"] == "single_shot_max"
        assert len(data["builds"]) == 3
        assert data["pruned_mod_count"] > 0
        assert data["total_candidates_evaluated"] > 0

        # Check build structure.
        build = data["builds"][0]
        assert build["rank"] == 1
        assert build["score"] > 0
        assert "mods" in build
        assert "breakdown" in build
        assert "step_contributions" in build

        # Breakdown should have all pipeline steps.
        bd = build["breakdown"]
        assert "base_damage" in bd
        assert "after_additive_mods" in bd
        assert "after_multishot" in bd
        assert "after_elementals" in bd
        assert "after_faction" in bd
        assert "after_crits" in bd
        assert "after_resistances" in bd
        assert "final_dps" in bd
        assert bd["final_dps"] > 0

    def test_builds_sorted_by_score(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        resp = client.post("/api/optimise", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [m.id for m in mods if m.effects],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "single_shot_max",
            "beam_width": 10,
            "top_n": 3,
        })
        builds = resp.json()["builds"]
        scores = [b["score"] for b in builds]
        assert scores == sorted(scores, reverse=True)

    def test_serration_in_top_build(self, client: TestClient, seed_all):
        """Serration is the strongest additive damage mod — should appear in top build."""
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        resp = client.post("/api/optimise", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [m.id for m in mods if m.effects],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "single_shot_max",
            "beam_width": 20,
            "top_n": 1,
        })
        top_build = resp.json()["builds"][0]
        mod_names = {m["name"] for m in top_build["mods"]}
        assert "Serration" in mod_names

    def test_weapon_not_found(self, client: TestClient, seed_all):
        enemies = seed_all["enemies"]
        resp = client.post("/api/optimise", json={
            "weapon_id": 99999,
            "mod_ids": [],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
        })
        assert resp.status_code == 404
        assert "weapon" in resp.json()["detail"].lower()

    def test_enemy_not_found(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        resp = client.post("/api/optimise", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [],
            "enemy_config": {"enemy_id": 99999, "level": 30},
        })
        assert resp.status_code == 404
        assert "enemy" in resp.json()["detail"].lower()

    def test_default_mod_pool(self, client: TestClient, seed_all):
        """When mod_ids is empty, the optimiser should use all mods with effects."""
        weapons = seed_all["weapons"]
        enemies = seed_all["enemies"]

        resp = client.post("/api/optimise", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [],  # Empty → use all curated mods
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "average_ttk",
            "beam_width": 10,
            "top_n": 2,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["builds"]) == 2
        # Should have used mods with effects (7 of 8 seeded mods).
        assert data["pruned_mod_count"] > 0

    def test_aoe_mode(self, client: TestClient, seed_all):
        """Ignis Wraith (AoE weapon) with AOE_CLEAR mode."""
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        ignis = next(w for w in weapons if w.name == "Ignis Wraith")
        resp = client.post("/api/optimise", json={
            "weapon_id": ignis.id,
            "mod_ids": [m.id for m in mods if m.effects],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "aoe_clear",
            "beam_width": 10,
            "top_n": 2,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["weapon_name"] == "Ignis Wraith"
        assert data["dps_mode"] == "aoe_clear"
        assert len(data["builds"]) == 2


# ===========================================================================
# POST /api/preview
# ===========================================================================

class TestPreview:
    def test_happy_path(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        # Pick Serration + Split Chamber.
        serration = next(m for m in mods if m.name == "Serration")
        split_chamber = next(m for m in mods if m.name == "Split Chamber")

        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [serration.id, split_chamber.id],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "single_shot_max",
        })
        assert resp.status_code == 200
        data = resp.json()

        assert data["weapon_name"] == "Braton Prime"
        assert data["enemy_name"] == "Grineer Lancer"
        assert data["dps_mode"] == "single_shot_max"
        assert data["score"] > 0
        assert len(data["mods"]) == 2
        assert "breakdown" in data
        assert "step_contributions" in data

    def test_preview_with_no_mods(self, client: TestClient, seed_all):
        """Preview with empty mod list should return base weapon stats."""
        weapons = seed_all["weapons"]
        enemies = seed_all["enemies"]

        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["score"] > 0
        assert len(data["mods"]) == 0

    def test_preview_breakdown_structure(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        serration = next(m for m in mods if m.name == "Serration")
        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [serration.id],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
        })
        bd = resp.json()["breakdown"]

        # All pipeline steps present.
        assert bd["base_damage"]["total"] > 0
        assert bd["after_additive_mods"]["total"] > bd["base_damage"]["total"]
        assert bd["additive_multiplier"] > 1.0
        assert bd["final_dps"] > 0

    def test_preview_step_contributions(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        serration = next(m for m in mods if m.name == "Serration")
        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [serration.id],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
        })
        sc = resp.json()["step_contributions"]
        assert "base_damage" in sc
        assert "additive_mods_multiplier" in sc
        assert "multishot_multiplier" in sc
        assert "elemental_damage_added" in sc
        assert "faction_multiplier" in sc
        assert "avg_crit_multiplier" in sc
        assert "final_dps" in sc

    def test_weapon_not_found(self, client: TestClient, seed_all):
        enemies = seed_all["enemies"]
        resp = client.post("/api/preview", json={
            "weapon_id": 99999,
            "mod_ids": [],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
        })
        assert resp.status_code == 404

    def test_enemy_not_found(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [],
            "enemy_config": {"enemy_id": 99999, "level": 30},
        })
        assert resp.status_code == 404

    def test_average_ttk_mode(self, client: TestClient, seed_all):
        weapons = seed_all["weapons"]
        mods = seed_all["mods"]
        enemies = seed_all["enemies"]

        serration = next(m for m in mods if m.name == "Serration")
        resp = client.post("/api/preview", json={
            "weapon_id": weapons[0].id,
            "mod_ids": [serration.id],
            "enemy_config": {"enemy_id": enemies[0].id, "level": 30},
            "dps_mode": "average_ttk",
        })
        assert resp.status_code == 200
        assert resp.json()["dps_mode"] == "average_ttk"
        assert resp.json()["score"] > 0


# ===========================================================================
# Validation edge cases
# ===========================================================================

class TestValidation:
    def test_invalid_weapon_type_filter(self, client: TestClient):
        resp = client.get("/api/weapons", params={"weapon_type": "NotAType"})
        assert resp.status_code == 422  # Pydantic validation error

    def test_invalid_faction_filter(self, client: TestClient):
        resp = client.get("/api/enemies", params={"faction": "NotAFaction"})
        assert resp.status_code == 422

    def test_limit_too_high(self, client: TestClient):
        resp = client.get("/api/weapons", params={"limit": 1000})
        assert resp.status_code == 422

    def test_limit_too_low(self, client: TestClient):
        resp = client.get("/api/weapons", params={"limit": 0})
        assert resp.status_code == 422

    def test_optimise_missing_enemy_config(self, client: TestClient, seed_weapons):
        resp = client.post("/api/optimise", json={
            "weapon_id": seed_weapons[0].id,
            "mod_ids": [],
        })
        assert resp.status_code == 422

    def test_preview_missing_mod_ids(self, client: TestClient, seed_weapons, seed_enemies):
        resp = client.post("/api/preview", json={
            "weapon_id": seed_weapons[0].id,
            "enemy_config": {"enemy_id": seed_enemies[0].id, "level": 30},
        })
        assert resp.status_code == 422
