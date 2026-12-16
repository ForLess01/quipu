"""Idempotent, environment-scoped telemetry ingestion (docs/06:2.2, docs/15:50-70).

Decision for the ambiguity at docs/17:76: schema, consent and size violations are request-level
`422` (nothing is stored); an event that is well-formed but cannot be admitted (unknown decision,
id/sequence reuse with different data) is a per-event `rejected_permanent`, so one bad event never
blocks the rest of an outbox batch. Time never comes from the device wall clock: intervals derive
from `elapsed_ms` ordered by `local_seq`; `received_at` is set by the server (SQL default).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from app.db.sqlite import WRITE_LOCK, DatabaseConnection, transaction

# Serialises writers sharing the single SQLite connection (route handlers run in a thread pool).
DB_WRITE_LOCK = WRITE_LOCK  # single process-wide lock owned by app.db.sqlite

EventStatus = Literal["accepted", "already_received", "rejected_permanent", "quarantined"]

_PAYLOAD_COLUMNS = (
    "decision_id, session_token, local_seq, elapsed_ms, event_type, doc_id, interaction_origin, "
    "is_online, outcome"
)


@dataclass(frozen=True)
class TelemetryEvent:
    event_id: str
    decision_id: str
    session_token: str
    local_seq: int
    elapsed_ms: int
    event_type: str
    doc_id: str
    interaction_origin: str
    is_online: bool
    outcome: str

    def payload(self) -> tuple[object, ...]:
        return (
            self.decision_id,
            self.session_token,
            self.local_seq,
            self.elapsed_ms,
            self.event_type,
            self.doc_id,
            self.interaction_origin,
            int(self.is_online),
            self.outcome,
        )


@dataclass(frozen=True)
class EventResult:
    event_id: str
    status: EventStatus
    reason: str | None = None


def _utcnow() -> datetime:
    return datetime.now(UTC)


def _iso(value: datetime) -> str:
    return value.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _storage_id(conn: DatabaseConnection, kind: str, value: str) -> str:
    if conn.dialect == "postgres":
        return str(uuid5(NAMESPACE_URL, f"quipu:telemetry:{kind}:{value}"))
    return value


class TelemetryIngestService:
    """One transaction per request; every attempt is counted before deduplication."""

    def __init__(
        self,
        conn: DatabaseConnection,
        environment: str,
        clock: Callable[[], datetime] = _utcnow,
    ) -> None:
        self._conn = conn
        self._env = environment
        self._clock = clock

    def sync(self, consent_version: str, events: Sequence[TelemetryEvent]) -> list[EventResult]:
        window_start = self._clock().replace(minute=0, second=0, microsecond=0)
        batch_id = _storage_id(self._conn, "batch", f"batch-{window_start:%Y%m%dT%H}")
        counts = {"received": 0, "accepted": 0, "duplicate": 0, "excluded": 0}
        results: list[EventResult] = []
        with DB_WRITE_LOCK, transaction(self._conn) as conn:
            conn.execute(
                "INSERT INTO telemetry_batches (batch_id, environment, window_start, window_end) "
                "VALUES (?, ?, ?, ?) ON CONFLICT (environment, batch_id) DO NOTHING",
                (batch_id, self._env, _iso(window_start), _iso(window_start + timedelta(hours=1))),
            )
            for event in events:
                counts["received"] += 1
                stored = event
                if conn.dialect == "postgres":
                    try:
                        decision_id = str(UUID(event.decision_id))
                    except ValueError:
                        counts["excluded"] += 1
                        results.append(EventResult(event.event_id, "rejected_permanent", "unknown_decision"))
                        continue
                    stored = replace(
                        event,
                        event_id=_storage_id(conn, "event", event.event_id),
                        session_token=_storage_id(conn, "session", event.session_token),
                        decision_id=decision_id,
                    )
                result = self._admit(conn, batch_id, consent_version, stored, counts)
                results.append(replace(result, event_id=event.event_id))
            conn.execute(
                "UPDATE telemetry_batches SET received_count = received_count + ?, "
                "accepted_count = accepted_count + ?, duplicate_count = duplicate_count + ?, "
                "rule_excluded_count = rule_excluded_count + ? WHERE environment = ? AND batch_id = ?",
                (
                    counts["received"],
                    counts["accepted"],
                    counts["duplicate"],
                    counts["excluded"],
                    self._env,
                    batch_id,
                ),
            )
        return results

    def _admit(
        self,
        conn: DatabaseConnection,
        batch_id: str,
        consent_version: str,
        event: TelemetryEvent,
        counts: dict[str, int],
    ) -> EventResult:
        env = self._env
        known = conn.execute(
            "SELECT 1 FROM decisions WHERE environment = ? AND decision_id = ?", (env, event.decision_id)
        ).fetchone()
        if known is None:
            counts["excluded"] += 1
            return EventResult(event.event_id, "rejected_permanent", "unknown_decision")

        existing = conn.execute(
            f"SELECT {_PAYLOAD_COLUMNS} FROM telemetry_events WHERE environment = ? AND event_id = ?",
            (env, event.event_id),
        ).fetchone()
        if existing is not None:
            counts["duplicate"] += 1
            if tuple(existing) == event.payload():
                return EventResult(event.event_id, "already_received")
            return EventResult(event.event_id, "rejected_permanent", "event_id_conflict")

        seq_taken = conn.execute(
            "SELECT 1 FROM telemetry_events WHERE environment = ? AND session_token = ? AND local_seq = ?",
            (env, event.session_token, event.local_seq),
        ).fetchone()
        if seq_taken is not None:
            counts["duplicate"] += 1
            return EventResult(event.event_id, "rejected_permanent", "sequence_conflict")

        regression = conn.execute(
            "SELECT 1 FROM telemetry_events WHERE environment = ? AND session_token = ? "
            "AND quarantine_status != 'excluded_rule' "
            "AND ((local_seq < ? AND elapsed_ms > ?) OR (local_seq > ? AND elapsed_ms < ?)) LIMIT 1",
            (env, event.session_token, event.local_seq, event.elapsed_ms, event.local_seq, event.elapsed_ms),
        ).fetchone()
        quarantine_status, reason = (
            ("excluded_rule", "elapsed_regression") if regression else ("pending", None)
        )
        conn.execute(
            "INSERT INTO telemetry_events (event_id, decision_id, batch_id, session_token, local_seq, "
            "elapsed_ms, event_type, doc_id, interaction_origin, is_online, outcome, consent_version, "
            "environment, quarantine_status, exclusion_reason) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event.event_id,
                event.decision_id,
                batch_id,
                event.session_token,
                event.local_seq,
                event.elapsed_ms,
                event.event_type,
                event.doc_id,
                event.interaction_origin,
                event.is_online,
                event.outcome,
                consent_version,
                env,
                quarantine_status,
                reason,
            ),
        )
        if regression:
            counts["excluded"] += 1
            return EventResult(event.event_id, "quarantined", reason)
        counts["accepted"] += 1
        return EventResult(event.event_id, "accepted")


def read_intervals_ms(conn: DatabaseConnection, environment: str, session_token: str) -> list[int]:
    """Reading intervals of one session: `elapsed_ms` differences ordered by `local_seq`."""
    rows = conn.execute(
        "SELECT elapsed_ms FROM telemetry_events WHERE environment = ? AND session_token = ? "
        "AND quarantine_status != 'excluded_rule' ORDER BY local_seq",
        (environment, _storage_id(conn, "session", session_token)),
    ).fetchall()
    elapsed = [r[0] for r in rows]
    return [b - a for a, b in zip(elapsed, elapsed[1:], strict=False)]
