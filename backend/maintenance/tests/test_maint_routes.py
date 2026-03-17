"""Tests for maintenance API routes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.app import create_app
from backend.api.maintenance_routes import get_overrides_path
from backend.data.database import Base, get_db
from backend.data.models import FlaggedContentModel, PendingChangeModel

# ---------------------------------------------------------------------------
# SQLite in-memory engine
# ---------------------------------------------------------------------------

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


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
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def overrides_file(tmp_path: Path) -> Path:
    path = tmp_path / "overrides.json"
    path.write_text(json.dumps({"weapons": {}, "mods": {}, "enemies": {}}))
    return path


@pytest.fixture(autouse=True)
def client(db_session: Session, overrides_file: Path):
    app = create_app()

    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    def _override_get_overrides_path():
        return overrides_file

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_overrides_path] = _override_get_overrides_path
    with TestClient(app) as c:
        yield c


# ---------------------------------------------------------------------------
# Override tests
# ---------------------------------------------------------------------------

class TestOverridesEndpoints:
    def test_list_overrides_empty(self, client: TestClient):
        resp = client.get("/api/maintenance/overrides")
        assert resp.status_code == 200
        data = resp.json()
        assert data == {"weapons": {}, "mods": {}, "enemies": {}}

    def test_create_override(self, client: TestClient):
        resp = client.post("/api/maintenance/overrides", json={
            "entity_type": "weapons",
            "entity_name": "Braton Prime",
            "fields": {"fire_rate": 10.0},
        })
        assert resp.status_code == 200
        assert resp.json()["weapons"]["Braton Prime"] == {"fire_rate": 10.0}

    def test_create_override_invalid_type(self, client: TestClient):
        resp = client.post("/api/maintenance/overrides", json={
            "entity_type": "invalid",
            "entity_name": "Foo",
            "fields": {"x": 1},
        })
        assert resp.status_code == 400

    def test_delete_override(self, client: TestClient):
        # Create first
        client.post("/api/maintenance/overrides", json={
            "entity_type": "weapons",
            "entity_name": "Braton",
            "fields": {"fire_rate": 10.0},
        })
        # Delete
        resp = client.delete("/api/maintenance/overrides/weapons/Braton")
        assert resp.status_code == 200
        assert "Braton" not in resp.json()["weapons"]

    def test_delete_override_invalid_type(self, client: TestClient):
        resp = client.delete("/api/maintenance/overrides/invalid/Foo")
        assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Pending Changes tests
# ---------------------------------------------------------------------------

class TestPendingChangesEndpoints:
    def test_list_empty(self, client: TestClient):
        resp = client.get("/api/maintenance/pending-changes")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_with_data(self, client: TestClient, db_session: Session):
        db_session.add(PendingChangeModel(
            source="test",
            affected_entity="weapon:Braton",
            change_type="stat_change:fire_rate",
            status="pending",
            created_at="2026-01-01T00:00:00Z",
        ))
        db_session.commit()
        resp = client.get("/api/maintenance/pending-changes")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_filter_by_status(self, client: TestClient, db_session: Session):
        db_session.add(PendingChangeModel(
            source="test", affected_entity="a", change_type="x",
            status="pending", created_at="2026-01-01",
        ))
        db_session.add(PendingChangeModel(
            source="test", affected_entity="b", change_type="x",
            status="approved", created_at="2026-01-01",
        ))
        db_session.commit()
        resp = client.get("/api/maintenance/pending-changes?status=pending")
        assert len(resp.json()) == 1
        assert resp.json()[0]["affected_entity"] == "a"

    def test_approve_change(self, client: TestClient, db_session: Session):
        change = PendingChangeModel(
            source="freshness_check",
            affected_entity="weapon:Braton",
            change_type="stat_change:fire_rate",
            old_value="9.0",
            new_value="10.0",
            status="pending",
            created_at="2026-01-01",
        )
        db_session.add(change)
        db_session.commit()
        db_session.refresh(change)

        resp = client.post(
            f"/api/maintenance/pending-changes/{change.id}/review",
            json={"action": "approve"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    def test_reject_change(self, client: TestClient, db_session: Session):
        change = PendingChangeModel(
            source="test", affected_entity="x", change_type="y",
            status="pending", created_at="2026-01-01",
        )
        db_session.add(change)
        db_session.commit()
        db_session.refresh(change)

        resp = client.post(
            f"/api/maintenance/pending-changes/{change.id}/review",
            json={"action": "reject"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "rejected"

    def test_review_not_found(self, client: TestClient):
        resp = client.post(
            "/api/maintenance/pending-changes/9999/review",
            json={"action": "approve"},
        )
        assert resp.status_code == 404

    def test_review_invalid_action(self, client: TestClient, db_session: Session):
        change = PendingChangeModel(
            source="test", affected_entity="x", change_type="y",
            status="pending", created_at="2026-01-01",
        )
        db_session.add(change)
        db_session.commit()
        db_session.refresh(change)

        resp = client.post(
            f"/api/maintenance/pending-changes/{change.id}/review",
            json={"action": "invalid"},
        )
        assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Flagged Content tests
# ---------------------------------------------------------------------------

class TestFlaggedContentEndpoints:
    def test_list_empty(self, client: TestClient):
        resp = client.get("/api/maintenance/flagged-content")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_with_data(self, client: TestClient, db_session: Session):
        db_session.add(FlaggedContentModel(
            source_type="forum",
            url="https://example.com/patch",
            title="Update 36.0",
            matched_keywords=["Braton", "nerf"],
            status="new",
            created_at="2026-01-01",
        ))
        db_session.commit()
        resp = client.get("/api/maintenance/flagged-content")
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["title"] == "Update 36.0"

    def test_review_flagged(self, client: TestClient, db_session: Session):
        item = FlaggedContentModel(
            source_type="forum", url="https://example.com",
            status="new", created_at="2026-01-01",
        )
        db_session.add(item)
        db_session.commit()
        db_session.refresh(item)

        resp = client.post(
            f"/api/maintenance/flagged-content/{item.id}/review",
            json={"status": "reviewed", "notes": "Checked, no action needed"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "reviewed"
        assert resp.json()["notes"] == "Checked, no action needed"

    def test_review_not_found(self, client: TestClient):
        resp = client.post(
            "/api/maintenance/flagged-content/9999/review",
            json={"status": "dismissed"},
        )
        assert resp.status_code == 404

    def test_review_invalid_status(self, client: TestClient, db_session: Session):
        item = FlaggedContentModel(
            source_type="forum", url="https://example.com",
            status="new", created_at="2026-01-01",
        )
        db_session.add(item)
        db_session.commit()
        db_session.refresh(item)

        resp = client.post(
            f"/api/maintenance/flagged-content/{item.id}/review",
            json={"status": "invalid"},
        )
        assert resp.status_code == 400
