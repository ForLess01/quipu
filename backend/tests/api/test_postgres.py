"""Opt-in integration test against a fresh, migrated PostgreSQL test database."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.db.postgres import connect_postgres
from app.db.registry_sqlite import SqlRegistryRepository
from app.main import create_app
from app.mlops.registry import ReleaseRegistry
from app.settings import Settings
from tests.api.test_admin import seed_v11_active


def test_real_postgres_registry_and_student_flow() -> None:
    dsn = os.environ.get("QUIPU_TEST_POSTGRES_URL")
    if not dsn:
        pytest.skip("set QUIPU_TEST_POSTGRES_URL to a fresh local PostgreSQL test database")
    database_url = SecretStr(dsn)
    settings = Settings(env="demo", database_url=database_url, admin_key=SecretStr("test-admin"))
    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").status_code == 503
        db = connect_postgres(dsn)
        try:
            seed_v11_active(ReleaseRegistry(SqlRegistryRepository(db)))
        finally:
            db.close()

        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["active_release"] == "v1.1"
        route = client.get("/api/route/suggest", params={"start": "Peru", "goal": "Lake_Titicaca", "k": 5})
        assert route.status_code == 200, route.json()
        decision_id = route.json()["decision_id"]
        pack_request = {
            "decision_id": decision_id,
            "doc_ids": ["Bolivia", "Lake_Titicaca", "Peru"],
            "include_arxiv_html": False,
        }
        download = client.post(
            "/api/pack/download",
            json=pack_request,
        )
        assert download.status_code == 200, download.json()
        assert download.json()["total_bytes"] == 13_641
        payload = {
            "event_id": "event-1",
            "decision_id": decision_id,
            "session_token": "session-1",
            "local_seq": 1,
            "elapsed_ms": 350,
            "event_type": "pack_verified",
            "doc_id": "Bolivia",
            "interaction_origin": "pending_queue",
            "is_online": True,
            "outcome": "opened_network",
        }
        for expected in ("accepted", "already_received"):
            response = client.post("/api/telemetry/sync", json={"consent_version": "v1", "events": [payload]})
            assert response.status_code == 200, response.json()
            assert response.json()["results"][0]["status"] == expected

    with TestClient(create_app(settings)) as restarted:
        assert restarted.get("/api/health").json()["active_release"] == "v1.1"
        response = restarted.post(
            "/api/pack/download",
            json=pack_request,
        )
        assert response.status_code == 200, response.json()

        def rollback(client: TestClient) -> int:
            result = client.post(
                "/api/admin/rollback",
                headers={"X-Admin-Key": "test-admin"},
                json={"target_release_id": "v1.0", "expected_active_release": "v1.1", "reason": "test"},
            )
            return result.status_code

        with TestClient(create_app(settings)) as second, ThreadPoolExecutor(2) as pool:
            assert sorted(pool.map(rollback, [restarted, second])) == [200, 409]
        assert restarted.get("/api/health").json()["active_release"] == "v1.0"
