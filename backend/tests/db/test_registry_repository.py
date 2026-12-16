"""Contract tests for `RegistryRepository` adapters (docs/06:12-135, docs/17:51).

The same behaviour must hold for the in-memory adapter and the SQLite adapter.
"""

import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import pytest

from app.db.registry_sqlite import SqliteRegistryRepository
from app.db.sqlite import connect
from app.mlops.gate import GateDecision, Verdict
from app.mlops.registry import (
    AuditAction,
    AuditEntry,
    InMemoryRegistryRepository,
    Release,
    ReleaseConflictError,
    ReleaseRegistry,
    ReleaseStatus,
)

NOW = datetime(2026, 12, 15, 12, 0, tzinfo=UTC)


def _release(release_id: str, status: ReleaseStatus, environment: str = "demo") -> Release:
    return Release(
        release_id=release_id,
        environment=environment,
        status=status,
        catalog_version="2026.12.15",
        feature_store_sha="a" * 64,
        artifact_sha256="b" * 64,
        min_client_version="1.0.0",
        hyperparameters={"weights": [0.8, 0.15, 0.05]},
        metrics={"top5": 0.65177, "iso_auc": 1.0},
        gate_decision="WAIT",
        decision_reason="pending_gate",
        created_at=NOW,
    )


@pytest.fixture(params=["memory", "sqlite"])
def repo(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[object]:
    if request.param == "memory":
        yield InMemoryRegistryRepository()
        return
    conn = connect(tmp_path / "quipu.sqlite3")
    yield SqliteRegistryRepository(conn)
    conn.close()


def test_commit_round_trips_release_fields(repo) -> None:
    release = _release("v1.0", ReleaseStatus.CANDIDATE)
    repo.commit("demo", [release], [])
    assert repo.get_release("demo", "v1.0") == release
    assert repo.list_releases("demo") == [release]
    assert repo.get_release("prod", "v1.0") is None


def test_commit_assigns_increasing_audit_ids(repo) -> None:
    repo.commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    entries = [
        AuditEntry("demo", "admin", AuditAction.PROMOTE, "bootstrap", NOW, to_release_id="v1.0"),
        AuditEntry("demo", "admin", AuditAction.TRIGGER_CT, "nightly", NOW),
    ]
    saved = repo.commit("demo", [], entries)
    assert [e.audit_id for e in saved] == [1, 2]
    assert repo.list_audit("demo") == saved


def test_second_active_release_is_rejected_without_partial_writes(repo) -> None:
    repo.commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    with pytest.raises(ReleaseConflictError):
        repo.commit(
            "demo",
            [_release("v1.1", ReleaseStatus.ACTIVE)],
            [AuditEntry("demo", "admin", AuditAction.PROMOTE, "bad", NOW, to_release_id="v1.1")],
        )
    assert repo.get_release("demo", "v1.1") is None
    assert repo.list_audit("demo") == []
    assert repo.get_active("demo").release_id == "v1.0"


def test_active_pointer_can_move_within_one_commit(repo) -> None:
    repo.commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    repo.commit(
        "demo",
        [_release("v1.1", ReleaseStatus.ACTIVE), _release("v1.0", ReleaseStatus.ARCHIVED)],
        [],
    )
    assert repo.get_active("demo").release_id == "v1.1"
    assert repo.get_release("demo", "v1.0").status is ReleaseStatus.ARCHIVED


def test_active_release_is_scoped_by_environment(repo) -> None:
    repo.commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    repo.commit("prod", [_release("v1.0", ReleaseStatus.ACTIVE, environment="prod")], [])
    assert repo.get_active("demo").environment == "demo"
    assert repo.get_active("prod").environment == "prod"
    assert repo.get_active("pilot") is None


def test_t_ml_10_rollback_restores_previous_active_release(repo) -> None:
    registry = ReleaseRegistry(repo, clock=lambda: NOW)
    common = {
        "environment": "demo",
        "catalog_version": "2026.12.15",
        "feature_store_sha": "a" * 64,
        "artifact_sha256": "b" * 64,
        "min_client_version": "1.0.0",
        "hyperparameters": {},
        "metrics": {},
    }
    registry.register_candidate(release_id="v1.0", **common)
    registry.bootstrap_active("demo", "v1.0", actor="admin", reason="bootstrap")
    registry.register_candidate(release_id="v1.1", parent_release_id="v1.0", **common)
    registry.apply_gate(
        "demo", "v1.1", GateDecision(Verdict.PROPOSE_PILOT, 8, "all_filters_passed"), actor="ct"
    )
    registry.activate("demo", "v1.1", expected_active_release="v1.0", actor="admin", reason="pilot")

    registry.rollback("demo", "v1.0", expected_active_release="v1.1", actor="admin", reason="regression")

    assert repo.get_active("demo").release_id == "v1.0"
    assert repo.get_release("demo", "v1.1").status is ReleaseStatus.ROLLED_BACK
    assert repo.list_audit("demo")[-1].action is AuditAction.ROLLBACK


def test_sqlite_schema_has_the_six_contract_tables(tmp_path: Path) -> None:
    conn = connect(tmp_path / "quipu.sqlite3")
    names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {
        "model_releases",
        "decisions",
        "packs",
        "telemetry_batches",
        "telemetry_events",
        "admin_audit_log",
    } <= names
    conn.close()


def test_sqlite_enforces_single_active_release_at_the_database_level(tmp_path: Path) -> None:
    conn = connect(tmp_path / "quipu.sqlite3")
    repo = SqliteRegistryRepository(conn)
    repo.commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    repo.commit("demo", [_release("v1.1", ReleaseStatus.CANDIDATE)], [])
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "UPDATE model_releases SET status = 'active' WHERE environment = 'demo' AND release_id = 'v1.1'"
        )
    conn.close()


def test_sqlite_audit_with_unknown_release_rolls_back_whole_commit(tmp_path: Path) -> None:
    conn = connect(tmp_path / "quipu.sqlite3")
    repo = SqliteRegistryRepository(conn)
    with pytest.raises(sqlite3.IntegrityError):
        repo.commit(
            "demo",
            [_release("v1.0", ReleaseStatus.CANDIDATE)],
            [AuditEntry("demo", "admin", AuditAction.PROMOTE, "x", NOW, to_release_id="ghost")],
        )
    assert repo.get_release("demo", "v1.0") is None
    conn.close()


def test_sqlite_state_survives_reconnect(tmp_path: Path) -> None:
    path = tmp_path / "quipu.sqlite3"
    conn = connect(path)
    SqliteRegistryRepository(conn).commit("demo", [_release("v1.0", ReleaseStatus.ACTIVE)], [])
    conn.close()
    conn = connect(path)
    assert SqliteRegistryRepository(conn).get_active("demo").release_id == "v1.0"
    conn.close()
