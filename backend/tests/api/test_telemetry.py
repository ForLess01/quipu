"""T-API-07, T-SEC-02, T-SEC-03, T-SEC-04 — POST /api/telemetry/sync (docs/06:152,2.2; docs/17:63,70-73)."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.services.telemetry import read_intervals_ms

CATALOG = "2026.12.15"
SESSION = "6f1c1c1e-52c7-4d6e-9a53-0a1a9c2f7b10"


def seed_decision(db: sqlite3.Connection, env: str, decision_id: str = "dec-1") -> None:
    db.execute(
        "INSERT OR IGNORE INTO model_releases (release_id, environment, status, catalog_version, "
        "feature_store_sha, artifact_sha256, min_client_version, hyperparameters, metrics, "
        "gate_decision, decision_reason) VALUES ('v1.0', ?, 'active', ?, 'fs', 'art', '1.0.0', '{}', '{}', "
        "'PROMOTE', 'seed')",
        (env, CATALOG),
    )
    db.execute(
        "INSERT INTO decisions (decision_id, environment, client_version, release_id, catalog_version, mode, "
        "budget_bytes, essential_doc_ids, recommended_doc_ids, strategy) VALUES "
        "(?, ?, '1.0.0', 'v1.0', ?, 'topic_search', 1000, '[]', '[]', 'q_learning')",
        (decision_id, env, CATALOG),
    )


def event(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "event_id": "evt-1",
        "decision_id": "dec-1",
        "session_token": SESSION,
        "local_seq": 1,
        "elapsed_ms": 2000,
        "event_type": "open_attempt",
        "doc_id": "wikipedia:Peru",
        "interaction_origin": "article_link",
        "is_online": False,
        "outcome": "opened_local",
    }
    base.update(overrides)
    return base


def body(*events: dict[str, Any], consent_version: str = "consent-v1") -> dict[str, Any]:
    return {"consent_version": consent_version, "events": list(events)}


def count(db: sqlite3.Connection, table: str = "telemetry_events") -> int:
    return db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_t_api_07_same_event_id_three_times_is_one_row(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        statuses = []
        for _ in range(3):
            response = client.post("/api/telemetry/sync", json=body(event()))
            assert response.status_code == 200
            statuses.append(response.json()["results"][0]["status"])
        assert statuses == ["accepted", "already_received", "already_received"]
        assert count(app.state.db) == 1
        batch = app.state.db.execute(
            "SELECT received_count, accepted_count, duplicate_count FROM telemetry_batches"
        ).fetchall()
        assert batch == [(3, 1, 2)]  # every attempt counted before deduplication (docs/06:2.2)


def test_t_api_07_read_interval_comes_from_local_sequence_not_reception(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        # Delivered together and out of order: the interval still follows local_seq.
        response = client.post(
            "/api/telemetry/sync",
            json=body(
                event(event_id="evt-2", local_seq=2, elapsed_ms=12000),
                event(event_id="evt-1", local_seq=1, elapsed_ms=2000),
            ),
        )
        assert [r["status"] for r in response.json()["results"]] == ["accepted", "accepted"]
        assert read_intervals_ms(app.state.db, "demo", SESSION) == [10000]


def test_t_api_07_negative_elapsed_is_rejected(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        response = client.post("/api/telemetry/sync", json=body(event(elapsed_ms=-1)))
        assert response.status_code == 422
        assert count(app.state.db) == 0


def test_t_api_07_inconsistent_sequence_is_isolated(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        client.post("/api/telemetry/sync", json=body(event(event_id="evt-1", local_seq=1, elapsed_ms=5000)))
        # seq 2 claims an earlier elapsed time than seq 1: the clock went backwards.
        response = client.post(
            "/api/telemetry/sync", json=body(event(event_id="evt-2", local_seq=2, elapsed_ms=1000))
        )
        assert response.json()["results"][0]["status"] == "quarantined"
        row = app.state.db.execute(
            "SELECT quarantine_status, exclusion_reason FROM telemetry_events WHERE event_id = 'evt-2'"
        ).fetchone()
        assert row == ("excluded_rule", "elapsed_regression")
        assert read_intervals_ms(app.state.db, "demo", SESSION) == []


def test_t_api_07_conflicting_reuse_is_rejected_permanently(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        client.post("/api/telemetry/sync", json=body(event()))
        same_id_other_data = client.post("/api/telemetry/sync", json=body(event(elapsed_ms=2500)))
        same_seq_other_id = client.post("/api/telemetry/sync", json=body(event(event_id="evt-9")))
        assert same_id_other_data.json()["results"][0]["status"] == "rejected_permanent"
        assert same_seq_other_id.json()["results"][0]["status"] == "rejected_permanent"
        assert count(app.state.db) == 1


def test_unknown_decision_is_rejected_per_event_not_per_request(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        response = client.post(
            "/api/telemetry/sync",
            json=body(event(), event(event_id="evt-2", local_seq=2, decision_id="nope", elapsed_ms=3000)),
        )
        assert response.status_code == 200
        results = response.json()["results"]
        assert [r["status"] for r in results] == ["accepted", "rejected_permanent"]
        assert results[1]["event_id"] == "evt-2"
        assert count(app.state.db) == 1


def test_batch_limit_is_500_events(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        events = [event(event_id=f"e{i}", local_seq=i + 1, elapsed_ms=i) for i in range(501)]
        assert client.post("/api/telemetry/sync", json=body(*events)).status_code == 422
        assert count(app.state.db) == 0


def test_t_sec_04_consent_is_mandatory(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        assert client.post("/api/telemetry/sync", json=body(event(), consent_version="")).status_code == 422
        assert client.post("/api/telemetry/sync", json={"events": [event()]}).status_code == 422
        assert count(app.state.db) == 0
        assert count(app.state.db, "telemetry_batches") == 0


def test_t_sec_03_forbidden_fields_are_rejected_without_echo(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    decoy = "decoy-private-note-4242"
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        for field in ("notes", "query", "raw_query", "ip_address", "gps", "email", "timestamp"):
            response = client.post("/api/telemetry/sync", json=body(event(**{field: decoy})))
            assert response.status_code == 422, field
            assert decoy not in response.text
        assert count(app.state.db) == 0


def test_t_sec_03_free_text_in_identifier_fields_is_rejected(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    decoy = "my private note about quinoa & frost"
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo")
        for field in ("doc_id", "event_id", "session_token", "decision_id"):
            response = client.post("/api/telemetry/sync", json=body(event(**{field: decoy})))
            assert response.status_code == 422, field
            assert decoy not in response.text
        assert count(app.state.db) == 0


def test_t_sec_02_environment_is_fixed_by_deployment(make_app: Callable[..., FastAPI]) -> None:
    demo_app, prod_app = make_app("demo"), make_app("prod")
    with TestClient(demo_app) as demo, TestClient(prod_app) as prod:
        seed_decision(demo_app.state.db, "demo")
        seed_decision(prod_app.state.db, "prod")
        # A request cannot choose its own scope.
        assert demo.post("/api/telemetry/sync", json=body(event(environment="prod"))).status_code == 422
        assert demo.post("/api/telemetry/sync", json=body(event())).status_code == 200
        assert count(demo_app.state.db) == 1
        assert count(prod_app.state.db) == 0  # demo events never reach prod data
        rows = demo_app.state.db.execute("SELECT DISTINCT environment FROM telemetry_events").fetchall()
        assert rows == [("demo",)]
        # The same ids in prod are independent rows scoped to prod.
        assert (
            prod.post("/api/telemetry/sync", json=body(event())).json()["results"][0]["status"] == "accepted"
        )
        assert prod_app.state.db.execute("SELECT DISTINCT environment FROM telemetry_events").fetchall() == [
            ("prod",)
        ]


def test_t_sec_02_decision_of_another_environment_is_unknown(make_app: Callable[..., FastAPI]) -> None:
    app = make_app("prod")
    with TestClient(app) as client:
        seed_decision(app.state.db, "demo", "dec-demo")  # a demo row living in the same database
        response = client.post("/api/telemetry/sync", json=body(event(decision_id="dec-demo")))
        assert response.json()["results"][0]["status"] == "rejected_permanent"
        assert count(app.state.db) == 0
