"""SQLite adapter for the `RegistryRepository` port (app.mlops.registry)."""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime

from psycopg.errors import UniqueViolation

from app.db.sqlite import DatabaseConnection, transaction
from app.mlops.registry import AuditAction, AuditEntry, Release, ReleaseConflictError, ReleaseStatus

_RELEASE_COLUMNS = (
    "release_id, parent_release_id, environment, status, catalog_version, feature_store_sha, "
    "artifact_sha256, min_client_version, hyperparameters, metrics, gate_decision, decision_reason, "
    "created_at, promoted_at"
)
_AUDIT_COLUMNS = (
    "audit_id, environment, actor, action, from_release_id, to_release_id, "
    "reason, evidence_sha256, created_at"
)


def _ts(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


def _dt(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value is not None else None


def _row_to_release(row: sqlite3.Row | tuple) -> Release:
    (rid, parent, env, status, catalog, fs_sha, art_sha, min_client, hyper, metrics, gate, reason,
     created, promoted) = row  # fmt: skip
    return Release(
        release_id=rid,
        parent_release_id=parent,
        environment=env,
        status=ReleaseStatus(status),
        catalog_version=catalog,
        feature_store_sha=fs_sha,
        artifact_sha256=art_sha,
        min_client_version=min_client,
        hyperparameters=json.loads(hyper),
        metrics=json.loads(metrics),
        gate_decision=gate,
        decision_reason=reason,
        created_at=_dt(created),
        promoted_at=_dt(promoted),
    )


def _row_to_audit(row: tuple) -> AuditEntry:
    audit_id, env, actor, action, from_id, to_id, reason, evidence, created = row
    return AuditEntry(
        environment=env,
        actor=actor,
        action=AuditAction(action),
        reason=reason,
        created_at=_dt(created),
        from_release_id=from_id,
        to_release_id=to_id,
        evidence_sha256=evidence,
        audit_id=audit_id,
    )


class SqlRegistryRepository:
    def __init__(self, conn: DatabaseConnection) -> None:
        self._conn = conn

    def get_release(self, environment: str, release_id: str) -> Release | None:
        row = self._conn.execute(
            f"SELECT {_RELEASE_COLUMNS} FROM model_releases WHERE environment = ? AND release_id = ?",
            (environment, release_id),
        ).fetchone()
        return _row_to_release(row) if row else None

    def get_active(self, environment: str) -> Release | None:
        row = self._conn.execute(
            f"SELECT {_RELEASE_COLUMNS} FROM model_releases WHERE environment = ? AND status = 'active'",
            (environment,),
        ).fetchone()
        return _row_to_release(row) if row else None

    def list_releases(self, environment: str) -> list[Release]:
        order = "rowid" if self._conn.dialect == "sqlite" else "created_at, release_id"
        rows = self._conn.execute(
            f"SELECT {_RELEASE_COLUMNS} FROM model_releases WHERE environment = ? ORDER BY {order}",
            (environment,),
        ).fetchall()
        return [_row_to_release(r) for r in rows]

    def list_audit(self, environment: str) -> list[AuditEntry]:
        rows = self._conn.execute(
            f"SELECT {_AUDIT_COLUMNS} FROM admin_audit_log WHERE environment = ? ORDER BY audit_id",
            (environment,),
        ).fetchall()
        return [_row_to_audit(r) for r in rows]

    def commit(
        self,
        environment: str,
        releases: Sequence[Release],
        audit: Sequence[AuditEntry],
    ) -> list[AuditEntry]:
        for item in (*releases, *audit):
            if item.environment != environment:
                raise ValueError("item does not belong to the committed environment")
        # Demotions first, so the active pointer can move inside one transaction
        # without tripping the partial unique index `uq_model_active`.
        ordered = sorted(releases, key=lambda r: r.status is ReleaseStatus.ACTIVE)
        saved: list[AuditEntry] = []
        try:
            with transaction(self._conn) as conn:
                for release in ordered:
                    self._upsert(conn, release)
                for entry in audit:
                    row = conn.execute(
                        "INSERT INTO admin_audit_log (environment, actor, action, from_release_id, "
                        "to_release_id, reason, evidence_sha256, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                        "RETURNING audit_id",
                        (
                            entry.environment,
                            entry.actor,
                            entry.action.value,
                            entry.from_release_id,
                            entry.to_release_id,
                            entry.reason,
                            entry.evidence_sha256,
                            _ts(entry.created_at),
                        ),
                    ).fetchone()
                    assert row is not None
                    saved.append(replace(entry, audit_id=row[0]))
        except sqlite3.IntegrityError as exc:
            if "model_releases.environment" in str(exc):
                raise ReleaseConflictError(f"more than one active release in {environment!r}") from exc
            raise
        except UniqueViolation as exc:
            if exc.diag.constraint_name == "uq_model_active":
                raise ReleaseConflictError(f"more than one active release in {environment!r}") from exc
            raise
        return saved

    @staticmethod
    def _upsert(conn: DatabaseConnection, release: Release) -> None:
        conn.execute(
            f"INSERT INTO model_releases ({_RELEASE_COLUMNS}) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (environment, release_id) DO UPDATE SET "
            "parent_release_id = excluded.parent_release_id, status = excluded.status, "
            "catalog_version = excluded.catalog_version, feature_store_sha = excluded.feature_store_sha, "
            "artifact_sha256 = excluded.artifact_sha256, min_client_version = excluded.min_client_version, "
            "hyperparameters = excluded.hyperparameters, metrics = excluded.metrics, "
            "gate_decision = excluded.gate_decision, decision_reason = excluded.decision_reason, "
            "promoted_at = excluded.promoted_at",
            (
                release.release_id,
                release.parent_release_id,
                release.environment,
                release.status.value,
                release.catalog_version,
                release.feature_store_sha,
                release.artifact_sha256,
                release.min_client_version,
                json.dumps(release.hyperparameters, sort_keys=True),
                json.dumps(release.metrics, sort_keys=True),
                release.gate_decision,
                release.decision_reason,
                _ts(release.created_at),
                _ts(release.promoted_at),
            ),
        )


# Existing local training and test entry points use this name.
SqliteRegistryRepository = SqlRegistryRepository
