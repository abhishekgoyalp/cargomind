"""Integration tests for FastAPI routes, DB counts, and RBAC enforcement."""

from fastapi.testclient import TestClient

from backend.app.config import get_settings
from backend.app.main import app
from database.connection import get_db
from database.init_db import verify_database


def _make_client(db_session):
    def _override_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_db
    return TestClient(app)


def _login(client: TestClient, username: str) -> str:
    pwd = get_settings().demo_auth_password
    res = client.post("/api/v1/auth/login", json={"username": username, "password": pwd})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_database_record_counts_and_fk_integrity(db_session):
    report = verify_database(db_session)
    assert report["_fk_integrity"]["ok"] is True
    for table, info in report.items():
        if table.startswith("_"):
            continue
        assert info["match"] is True, f"{table} count mismatch: {info}"


def test_health_endpoints(db_session):
    client = _make_client(db_session)
    try:
        r1 = client.get("/api/v1/health")
        assert r1.status_code == 200
        assert r1.json()["is_synthetic"] is True
        r2 = client.get("/api/v1/health/ready")
        assert r2.status_code == 200
        assert r2.json()["database"] == "connected"
    finally:
        app.dependency_overrides.clear()


def test_rbac_blocks_analyst_from_approving_draft(db_session):
    client = _make_client(db_session)
    try:
        analyst_token = _login(client, "elena.rossi")
        headers = {"Authorization": f"Bearer {analyst_token}"}
        drafts = client.get("/api/v1/notifications?approval_status=PENDING_APPROVAL", headers=headers)
        assert drafts.status_code == 200
        draft_id = drafts.json()["items"][0]["draft_id"]

        denied = client.post(f"/api/v1/notifications/{draft_id}/approve", headers=headers)
        assert denied.status_code == 403
    finally:
        app.dependency_overrides.clear()


def test_shipment_detail_and_risk_endpoints(db_session):
    client = _make_client(db_session)
    try:
        token = _login(client, "priya.nair")
        headers = {"Authorization": f"Bearer {token}"}
        res = client.get("/api/v1/shipments/SHP-000123", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["shipment_id"] == "SHP-000123"
        assert data["risk"]["raw_risk_score"] == 105
        assert data["risk"]["risk_category"] == "HIGH"
    finally:
        app.dependency_overrides.clear()
