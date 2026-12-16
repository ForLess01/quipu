"""T-SEC-01, T-OPS-03, T-ML-10 and the admin routes (docs/06:151-154; docs/17:70,118-129)."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.mlops.gate import GateDecision, Verdict
from app.mlops.registry import ReleaseRegistry
from tests.api.conftest import ADMIN_KEY

AUTH = {"X-Admin-Key": ADMIN_KEY}
ENV = "demo"
ROLLBACK_BODY = {"target_release_id": "v1.0", "expected_active_release": "v1.1", "reason": "bad pilot"}
TABLES = ("model_releases", "decisions", "telemetry_events", "telemetry_batches", "admin_audit_log")


def register(registry: ReleaseRegistry, release_id: str, parent: str | None = None) -> None:
    registry.register_candidate(
        environment=ENV,
        release_id=release_id,
        catalog_version="2026.12.15",
        feature_store_sha="fs",
        artifact_sha256=f"sha-{release_id}",
        min_client_version="1.0.0",
        hyperparameters={},
        metrics={},
        parent_release_id=parent,
    )


def seed_v10_active(registry: ReleaseRegistry) -> None:
    register(registry, "v1.0")
    registry.bootstrap_active(ENV, "v1.0", actor="seed", reason="bootstrap")


def seed_v11_active(registry: ReleaseRegistry) -> None:
    seed_v10_active(registry)
    register(registry, "v1.1", parent="v1.0")
    registry.apply_gate(
        ENV, "v1.1", GateDecision(Verdict.PROPOSE_PILOT, 8, "all_filters_passed"), actor="seed"
    )
    registry.activate(ENV, "v1.1", expected_active_release="v1.0", actor="seed", reason="pilot")


def snapshot(db: sqlite3.Connection) -> dict[str, list[tuple]]:
    return {t: db.execute(f"SELECT * FROM {t} ORDER BY rowid").fetchall() for t in TABLES}


def active_id(db: sqlite3.Connection) -> str | None:
    row = db.execute("SELECT release_id FROM model_releases WHERE status = 'active'").fetchone()
    return row[0] if row else None


ADMIN_CALLS: list[tuple[str, str, dict | None]] = [
    ("get", "/api/admin/overview", None),
    ("post", "/api/admin/ct/run", {"mode": "clean_batch"}),
    (
        "post",
        "/api/admin/rollout",
        {"target_release_id": "v1.1", "expected_active_release": "v1.0", "reason": "x"},
    ),
    ("post", "/api/admin/rollback", ROLLBACK_BODY),
]


@pytest.mark.parametrize(("method", "path", "payload"), ADMIN_CALLS)
def test_t_sec_01_admin_routes_reject_missing_wrong_and_foreign_keys(
    make_app: Callable[..., FastAPI], method: str, path: str, payload: dict | None
) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v11_active(app.state.registry)
        before = snapshot(app.state.db)
        call = getattr(client, method)
        kwargs = {"json": payload} if payload is not None else {}
        assert call(path, **kwargs).status_code == 401
        assert call(path, headers={"X-Admin-Key": "wrong"}, **kwargs).status_code == 403
        assert call(path, headers={"X-Admin-Key": ADMIN_KEY + "x"}, **kwargs).status_code == 403
        assert snapshot(app.state.db) == before  # no mutation


def test_t_sec_01_admin_routes_fail_closed_without_configured_key(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app(admin_key=None)) as client:
        for method, path, payload in ADMIN_CALLS:
            kwargs = {"json": payload} if payload is not None else {}
            assert getattr(client, method)(path, headers=AUTH, **kwargs).status_code == 403


def test_t_ml_10_rollback_over_http_restores_previous_release(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v11_active(app.state.registry)
        assert active_id(app.state.db) == "v1.1"
        response = client.post("/api/admin/rollback", json=ROLLBACK_BODY, headers=AUTH)
        assert response.status_code == 200
        payload = response.json()
        assert payload["previous_active"] == "v1.1"
        assert payload["new_active"] == "v1.0"
        assert active_id(app.state.db) == "v1.0"
        status = app.state.db.execute(
            "SELECT status FROM model_releases WHERE release_id = 'v1.1'"
        ).fetchone()
        assert status == ("rolled_back",)
        audit = app.state.db.execute(
            "SELECT action, from_release_id, to_release_id, reason FROM admin_audit_log WHERE audit_id = ?",
            (payload["audit_id"],),
        ).fetchone()
        assert audit == ("rollback", "v1.1", "v1.0", "bad pilot")


def test_rollback_conflict_is_409_without_partial_changes(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v11_active(app.state.registry)
        before = snapshot(app.state.db)
        stale = {**ROLLBACK_BODY, "expected_active_release": "v1.0"}
        assert client.post("/api/admin/rollback", json=stale, headers=AUTH).status_code == 409
        assert snapshot(app.state.db) == before


def test_rollback_to_ineligible_target_is_409(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v11_active(app.state.registry)
        before = snapshot(app.state.db)
        for target in ("v1.1", "never-existed"):
            body = {**ROLLBACK_BODY, "target_release_id": target}
            assert client.post("/api/admin/rollback", json=body, headers=AUTH).status_code == 409
        assert snapshot(app.state.db) == before


def test_rollout_activates_proposed_candidate_with_audit(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        registry = app.state.registry
        seed_v10_active(registry)
        register(registry, "v1.1", parent="v1.0")
        registry.apply_gate(ENV, "v1.1", GateDecision(Verdict.PROPOSE_PILOT, 8, "ok"), actor="seed")
        body = {"target_release_id": "v1.1", "expected_active_release": "v1.0", "reason": "healthy pilot"}
        response = client.post("/api/admin/rollout", json=body, headers=AUTH)
        assert response.status_code == 200
        payload = response.json()
        assert (payload["previous_active"], payload["new_active"]) == ("v1.0", "v1.1")
        assert active_id(app.state.db) == "v1.1"
        action = app.state.db.execute(
            "SELECT action FROM admin_audit_log WHERE audit_id = ?", (payload["audit_id"],)
        ).fetchone()
        assert action == ("activate_pilot",)


def test_rollout_of_release_without_proposal_is_409_and_changes_nothing(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v10_active(app.state.registry)
        register(app.state.registry, "v1.1", parent="v1.0")  # candidate, never gated
        before = snapshot(app.state.db)
        body = {"target_release_id": "v1.1", "expected_active_release": "v1.0", "reason": "skip the gate"}
        assert client.post("/api/admin/rollout", json=body, headers=AUTH).status_code == 409
        assert snapshot(app.state.db) == before


def test_rollout_rejects_unknown_fields_and_blank_reason(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v10_active(app.state.registry)
        base = {"target_release_id": "v1.1", "expected_active_release": "v1.0", "reason": "r"}
        assert client.post("/api/admin/rollout", json={**base, "extra": 1}, headers=AUTH).status_code == 422
        assert client.post("/api/admin/rollout", json={**base, "reason": ""}, headers=AUTH).status_code == 422
        no_expected = {k: v for k, v in base.items() if k != "expected_active_release"}
        assert client.post("/api/admin/rollout", json=no_expected, headers=AUTH).status_code == 422


def test_overview_reports_active_candidate_rollback_target_and_counters(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app()
    with TestClient(app) as client:
        registry = app.state.registry
        seed_v10_active(registry)
        register(registry, "v1.1", parent="v1.0")
        registry.apply_gate(ENV, "v1.1", GateDecision(Verdict.PROPOSE_PILOT, 8, "ok"), actor="seed")
        data = client.get("/api/admin/overview", headers=AUTH).json()
        assert set(data) == {
            "active_release",
            "candidate_release",
            "rollback_target",
            "batches",
            "releases",
            "quarantine_stats",
            "pipelines",
        }
        assert data["active_release"]["release_id"] == "v1.0"
        assert data["candidate_release"]["release_id"] == "v1.1"
        assert data["rollback_target"] is None
        assert [r["release_id"] for r in data["releases"]] == ["v1.0", "v1.1"]
        assert data["batches"] == []
        assert data["quarantine_stats"] == {
            "pending": 0,
            "accepted": 0,
            "excluded_rule": 0,
            "quarantined_iforest": 0,
        }


def test_overview_on_empty_environment_fails_soft(client: TestClient) -> None:
    data = client.get("/api/admin/overview", headers=AUTH).json()
    assert data["active_release"] is None
    assert data["candidate_release"] is None
    assert data["releases"] == []


def test_overview_exposes_rollback_target_after_activation(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v11_active(app.state.registry)
        data = client.get("/api/admin/overview", headers=AUTH).json()
        assert data["active_release"]["release_id"] == "v1.1"
        assert data["rollback_target"]["release_id"] == "v1.0"


def test_t_ops_03_clean_batch_registers_a_candidate_and_never_activates(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v10_active(app.state.registry)
        before = snapshot(app.state.db)["model_releases"]
        response = client.post("/api/admin/ct/run", json={"mode": "clean_batch"}, headers=AUTH)
        assert response.status_code == 200
        data = response.json()
        assert set(data) == {
            "batch_summary",
            "iforest_report",
            "champion_vs_challenger",
            "gate_decision",
            "new_release_id",
        }
        assert data["gate_decision"]["verdict"] in {v.value for v in Verdict}
        assert data["gate_decision"]["verdict"] != "PROMOTE"
        assert active_id(app.state.db) == "v1.0"  # ceiling PROPOSE_PILOT: never auto-activated
        rows = app.state.db.execute(
            "SELECT status, gate_decision, parent_release_id FROM model_releases WHERE release_id = ?",
            (data["new_release_id"],),
        ).fetchone()
        assert rows is not None and rows[1] == data["gate_decision"]["verdict"] and rows[2] == "v1.0"
        assert snapshot(app.state.db)["model_releases"][0] == before[0]  # champion row untouched
        assert app.state.db.execute(
            "SELECT COUNT(*) FROM admin_audit_log WHERE action = 'trigger_ct' AND to_release_id = ?",
            (data["new_release_id"],),
        ).fetchone() == (1,)


def test_t_ops_03_clean_batch_is_deterministic_and_passes_the_gate(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        seed_v10_active(app.state.registry)
        first = client.post("/api/admin/ct/run", json={"mode": "clean_batch"}, headers=AUTH).json()
        second = client.post("/api/admin/ct/run", json={"mode": "clean_batch"}, headers=AUTH).json()
        assert first["new_release_id"] != second["new_release_id"]
        for key in ("batch_summary", "iforest_report", "champion_vs_challenger", "gate_decision"):
            assert first[key] == second[key]
        assert first["gate_decision"]["verdict"] == "PROPOSE_PILOT"
        assert first["iforest_report"]["contaminated_fraction"] <= 0.25
        assert first["batch_summary"]["n_valid_decisions"] >= 500


def test_t_ops_03_poisoned_batch_is_rejected_with_zero_champion_changes(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app("demo")
    with TestClient(app) as client:
        seed_v10_active(app.state.registry)
        champion_rows = app.state.db.execute(
            "SELECT * FROM model_releases WHERE release_id = 'v1.0'"
        ).fetchall()
        data = client.post("/api/admin/ct/run", json={"mode": "poisoned_batch"}, headers=AUTH).json()
        assert data["gate_decision"]["verdict"] == "REJECT"
        assert data["iforest_report"]["contaminated_fraction"] > 0.25
        assert active_id(app.state.db) == "v1.0"
        assert (
            app.state.db.execute("SELECT * FROM model_releases WHERE release_id = 'v1.0'").fetchall()
            == champion_rows
        )
        assert app.state.db.execute(
            "SELECT status FROM model_releases WHERE release_id = ?", (data["new_release_id"],)
        ).fetchone() == ("rejected",)


@pytest.mark.parametrize("env", ["pilot", "prod"])
def test_t_ops_03_poisoned_batch_is_forbidden_outside_demo(
    make_app: Callable[..., FastAPI], env: str
) -> None:
    app = make_app(env)
    with TestClient(app) as client:
        before = snapshot(app.state.db)
        response = client.post("/api/admin/ct/run", json={"mode": "poisoned_batch"}, headers=AUTH)
        assert response.status_code == 403
        assert snapshot(app.state.db) == before


def test_ct_run_rejects_unknown_mode_and_fields(client: TestClient) -> None:
    assert client.post("/api/admin/ct/run", json={"mode": "other"}, headers=AUTH).status_code == 422
    assert (
        client.post("/api/admin/ct/run", json={"mode": "clean_batch", "x": 1}, headers=AUTH).status_code
        == 422
    )


def test_ct_run_works_without_an_active_release(client: TestClient) -> None:
    data = client.post("/api/admin/ct/run", json={"mode": "clean_batch"}, headers=AUTH).json()
    assert data["new_release_id"]


def test_ct_audit_time_is_server_side(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        client.post("/api/admin/ct/run", json={"mode": "clean_batch"}, headers=AUTH)
        created = app.state.db.execute("SELECT created_at FROM admin_audit_log").fetchone()[0]
        assert datetime.fromisoformat(created.replace("Z", "+00:00")).year >= datetime.now(UTC).year


@pytest.mark.parametrize("env", ["pilot", "prod"])
@pytest.mark.parametrize("mode", ["clean_batch", "poisoned_batch"])
def test_simulated_ct_batches_are_forbidden_outside_demo(
    make_app: Callable[..., FastAPI], env: str, mode: str
) -> None:
    # docs/06:134: "Los lotes sintéticos/envenenados se admiten solo en `demo`, nunca como
    # evidencia de `pilot` ni `prod`". CT run only has simulated batches today.
    app = make_app(env)
    with TestClient(app) as client:
        before = snapshot(app.state.db)
        response = client.post("/api/admin/ct/run", json={"mode": mode}, headers=AUTH)
        assert response.status_code == 403
        assert response.json() == {"detail": "simulated_batch_only_in_demo"}
        assert snapshot(app.state.db) == before
