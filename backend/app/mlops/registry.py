"""Model Registry: release lifecycle, activation and rollback (docs/06:14-33,116-135).

Pure domain layer: `RegistryRepository` is a DB-agnostic port; adapters (in-memory
here, SQLite/Postgres elsewhere) must make `commit` atomic. Every row is scoped by
`environment`. A single `active` release per environment is the serving pointer.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Protocol

from app.mlops.gate import GateDecision, Verdict

ENVIRONMENTS = ("demo", "pilot", "prod")


class ReleaseStatus(StrEnum):
    CANDIDATE = "candidate"
    WAITING = "waiting"
    REJECTED = "rejected"
    PILOT = "pilot"
    ACTIVE = "active"
    ARCHIVED = "archived"
    ROLLED_BACK = "rolled_back"


class AuditAction(StrEnum):
    TRIGGER_CT = "trigger_ct"
    PROPOSE_PILOT = "propose_pilot"
    ACTIVATE_PILOT = "activate_pilot"
    PROMOTE = "promote"
    ROLLBACK = "rollback"
    INJECT_TEST_BATCH = "inject_test_batch"


GATE_DECISIONS = ("BLOCK", "WAIT", "REJECT", "PROPOSE_PILOT", "PROMOTE")


class ReleaseConflictError(Exception):
    """`expected_active_release` mismatch or invariant violation (maps to HTTP 409)."""


class ReleaseNotEligibleError(Exception):
    """The target release cannot take part in the requested transition."""


def _check_environment(environment: str) -> None:
    if environment not in ENVIRONMENTS:
        raise ValueError(f"unknown environment: {environment!r}")


@dataclass(frozen=True)
class Release:
    release_id: str
    environment: str
    status: ReleaseStatus
    catalog_version: str
    feature_store_sha: str
    artifact_sha256: str
    min_client_version: str
    hyperparameters: dict[str, Any]
    metrics: dict[str, Any]
    gate_decision: str
    decision_reason: str
    created_at: datetime
    parent_release_id: str | None = None
    promoted_at: datetime | None = None

    def __post_init__(self) -> None:
        _check_environment(self.environment)
        if self.gate_decision not in GATE_DECISIONS:
            raise ValueError(f"unknown gate_decision: {self.gate_decision!r}")


@dataclass(frozen=True)
class AuditEntry:
    environment: str
    actor: str
    action: AuditAction
    reason: str
    created_at: datetime
    from_release_id: str | None = None
    to_release_id: str | None = None
    evidence_sha256: str | None = None
    audit_id: int | None = None

    def __post_init__(self) -> None:
        _check_environment(self.environment)


@dataclass(frozen=True)
class TransitionResult:
    previous_active: str | None
    new_active: str
    audit_id: int


class RegistryRepository(Protocol):
    """Port. `commit` applies release upserts and audit appends in one transaction."""

    def get_release(self, environment: str, release_id: str) -> Release | None: ...

    def get_active(self, environment: str) -> Release | None: ...

    def list_releases(self, environment: str) -> list[Release]: ...

    def list_audit(self, environment: str) -> list[AuditEntry]: ...

    def commit(
        self,
        environment: str,
        releases: Sequence[Release],
        audit: Sequence[AuditEntry],
    ) -> list[AuditEntry]:
        """All-or-nothing. Raises `ReleaseConflictError` if >1 active would result."""
        ...


@dataclass
class InMemoryRegistryRepository:
    _releases: dict[tuple[str, str], Release] = field(default_factory=dict)
    _audit: list[AuditEntry] = field(default_factory=list)
    _next_audit_id: int = 1

    def get_release(self, environment: str, release_id: str) -> Release | None:
        return self._releases.get((environment, release_id))

    def get_active(self, environment: str) -> Release | None:
        for (env, _), release in self._releases.items():
            if env == environment and release.status is ReleaseStatus.ACTIVE:
                return release
        return None

    def list_releases(self, environment: str) -> list[Release]:
        return [r for (env, _), r in self._releases.items() if env == environment]

    def list_audit(self, environment: str) -> list[AuditEntry]:
        return [e for e in self._audit if e.environment == environment]

    def commit(
        self,
        environment: str,
        releases: Sequence[Release],
        audit: Sequence[AuditEntry],
    ) -> list[AuditEntry]:
        staged = dict(self._releases)
        for release in releases:
            if release.environment != environment:
                raise ValueError("release does not belong to the committed environment")
            staged[(environment, release.release_id)] = release
        actives = [
            r for (env, _), r in staged.items() if env == environment and r.status is ReleaseStatus.ACTIVE
        ]
        if len(actives) > 1:
            raise ReleaseConflictError(f"more than one active release in {environment!r}")
        saved: list[AuditEntry] = []
        next_id = self._next_audit_id
        for entry in audit:
            if entry.environment != environment:
                raise ValueError("audit entry does not belong to the committed environment")
            saved.append(replace(entry, audit_id=next_id))
            next_id += 1
        # Validation done: swap state in.
        self._releases = staged
        self._audit.extend(saved)
        self._next_audit_id = next_id
        return saved


def _utcnow() -> datetime:
    return datetime.now(UTC)


class ReleaseRegistry:
    """Application-facing lifecycle service over a `RegistryRepository`."""

    def __init__(self, repository: RegistryRepository, clock: Callable[[], datetime] = _utcnow) -> None:
        self._repo = repository
        self._clock = clock

    def register_candidate(
        self,
        *,
        environment: str,
        release_id: str,
        catalog_version: str,
        feature_store_sha: str,
        artifact_sha256: str,
        min_client_version: str,
        hyperparameters: dict[str, Any],
        metrics: dict[str, Any],
        parent_release_id: str | None = None,
    ) -> Release:
        _check_environment(environment)
        if self._repo.get_release(environment, release_id) is not None:
            raise ValueError(f"release already exists: {environment}/{release_id}")
        if parent_release_id is not None and self._repo.get_release(environment, parent_release_id) is None:
            raise ValueError(f"unknown parent release: {parent_release_id!r}")
        release = Release(
            release_id=release_id,
            parent_release_id=parent_release_id,
            environment=environment,
            status=ReleaseStatus.CANDIDATE,
            catalog_version=catalog_version,
            feature_store_sha=feature_store_sha,
            artifact_sha256=artifact_sha256,
            min_client_version=min_client_version,
            hyperparameters=dict(hyperparameters),
            metrics=dict(metrics),
            gate_decision=Verdict.WAIT.value,
            decision_reason="pending_gate",
            created_at=self._clock(),
        )
        self._repo.commit(environment, [release], [])
        return release

    def _require(self, environment: str, release_id: str) -> Release:
        release = self._repo.get_release(environment, release_id)
        if release is None:
            raise ReleaseNotEligibleError(f"unknown release: {environment}/{release_id}")
        return release

    def bootstrap_active(
        self, environment: str, release_id: str, *, actor: str, reason: str
    ) -> TransitionResult:
        """Create the first active release of an environment (no gate; fails if one exists)."""
        _check_environment(environment)
        release = self._require(environment, release_id)
        if self._repo.get_active(environment) is not None:
            raise ReleaseConflictError(f"{environment!r} already has an active release")
        now = self._clock()
        activated = replace(
            release,
            status=ReleaseStatus.ACTIVE,
            gate_decision="PROMOTE",
            decision_reason=reason,
            promoted_at=now,
        )
        entry = AuditEntry(
            environment=environment,
            actor=actor,
            action=AuditAction.PROMOTE,
            reason=reason,
            created_at=now,
            from_release_id=None,
            to_release_id=release_id,
        )
        saved = self._repo.commit(environment, [activated], [entry])
        return TransitionResult(None, release_id, saved[0].audit_id or 0)

    def apply_gate(self, environment: str, release_id: str, decision: GateDecision, *, actor: str) -> Release:
        release = self._require(environment, release_id)
        if release.status not in (ReleaseStatus.CANDIDATE, ReleaseStatus.WAITING):
            raise ReleaseNotEligibleError(f"cannot gate a {release.status.value} release")
        status = {
            Verdict.WAIT: ReleaseStatus.WAITING,
            Verdict.REJECT: ReleaseStatus.REJECTED,
            Verdict.BLOCK: ReleaseStatus.REJECTED,
            Verdict.PROPOSE_PILOT: ReleaseStatus.CANDIDATE,
        }[decision.verdict]
        updated = replace(
            release,
            status=status,
            gate_decision=decision.verdict.value,
            decision_reason=decision.reason,
        )
        audit: list[AuditEntry] = []
        if decision.verdict is Verdict.PROPOSE_PILOT:
            audit.append(
                AuditEntry(
                    environment=environment,
                    actor=actor,
                    action=AuditAction.PROPOSE_PILOT,
                    reason=decision.reason,
                    created_at=self._clock(),
                    to_release_id=release_id,
                )
            )
        self._repo.commit(environment, [updated], audit)
        return updated

    def _expect_active(self, environment: str, expected: str | None) -> Release | None:
        active = self._repo.get_active(environment)
        current = active.release_id if active else None
        if current != expected:
            raise ReleaseConflictError(
                f"expected active release {expected!r} but found {current!r} in {environment!r}"
            )
        return active

    def activate(
        self,
        environment: str,
        release_id: str,
        *,
        expected_active_release: str | None,
        actor: str,
        reason: str,
        evidence_sha256: str | None = None,
    ) -> TransitionResult:
        """Activate a pilot-proposed release (`pilot`/`demo` -> activate_pilot, `prod` -> promote)."""
        _check_environment(environment)
        previous = self._expect_active(environment, expected_active_release)
        target = self._require(environment, release_id)
        if (
            target.status is not ReleaseStatus.CANDIDATE
            or target.gate_decision != Verdict.PROPOSE_PILOT.value
        ):
            raise ReleaseNotEligibleError("release has no PROPOSE_PILOT gate decision")
        now = self._clock()
        changed = [replace(target, status=ReleaseStatus.ACTIVE, promoted_at=now)]
        if previous is not None:
            changed.append(replace(previous, status=ReleaseStatus.ARCHIVED))
        action = AuditAction.PROMOTE if environment == "prod" else AuditAction.ACTIVATE_PILOT
        entry = AuditEntry(
            environment=environment,
            actor=actor,
            action=action,
            reason=reason,
            created_at=now,
            from_release_id=previous.release_id if previous else None,
            to_release_id=release_id,
            evidence_sha256=evidence_sha256,
        )
        saved = self._repo.commit(environment, changed, [entry])
        return TransitionResult(previous.release_id if previous else None, release_id, saved[0].audit_id or 0)

    def rollback(
        self,
        environment: str,
        target_release_id: str,
        *,
        expected_active_release: str | None,
        actor: str,
        reason: str,
        evidence_sha256: str | None = None,
    ) -> TransitionResult:
        """Restore a previously active release; all-or-nothing, 409-style on mismatch."""
        _check_environment(environment)
        previous = self._expect_active(environment, expected_active_release)
        if previous is None:
            raise ReleaseConflictError(f"no active release in {environment!r}")
        target = self._require(environment, target_release_id)
        if target.status is not ReleaseStatus.ARCHIVED:
            raise ReleaseNotEligibleError("rollback target must be a previously active release")
        now = self._clock()
        changed = [
            replace(previous, status=ReleaseStatus.ROLLED_BACK),
            replace(target, status=ReleaseStatus.ACTIVE),
        ]
        entry = AuditEntry(
            environment=environment,
            actor=actor,
            action=AuditAction.ROLLBACK,
            reason=reason,
            created_at=now,
            from_release_id=previous.release_id,
            to_release_id=target_release_id,
            evidence_sha256=evidence_sha256,
        )
        saved = self._repo.commit(environment, changed, [entry])
        return TransitionResult(previous.release_id, target_release_id, saved[0].audit_id or 0)
