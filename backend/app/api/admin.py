"""Admin routes: overview, CT run, rollout and rollback (docs/06:151-154). All require `X-Admin-Key`."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import AdminDep, DbDep, RegistryDep, SettingsDep, StrictModel
from app.db.registry_sqlite import SqliteRegistryRepository
from app.db.sqlite import DatabaseConnection, transaction
from app.mlops.registry import (
    AuditAction,
    Release,
    ReleaseConflictError,
    ReleaseNotEligibleError,
    ReleaseRegistry,
    ReleaseStatus,
    TransitionResult,
)
from app.services.ct import ACTOR, CTGovernanceService, SimulatedBatchForbiddenError
from app.services.telemetry import DB_WRITE_LOCK

router = APIRouter(prefix="/api/admin", dependencies=[AdminDep])

ReleaseId = Annotated[str, Field(min_length=1, max_length=64)]


class ReleaseOut(BaseModel):
    release_id: str
    parent_release_id: str | None
    status: str
    catalog_version: str
    artifact_sha256: str
    gate_decision: str
    decision_reason: str
    metrics: dict[str, Any]
    created_at: str
    promoted_at: str | None


class BatchOut(BaseModel):
    batch_id: str
    window_start: str
    window_end: str
    received_count: int
    accepted_count: int
    duplicate_count: int
    rule_excluded_count: int
    iforest_quarantined: int
    candidate_release: str | None


class PipelineOut(BaseModel):
    name: str
    runs: int
    last_run_at: str | None


class QuarantineStats(BaseModel):
    pending: int = 0
    accepted: int = 0
    excluded_rule: int = 0
    quarantined_iforest: int = 0


class OverviewResponse(BaseModel):
    active_release: ReleaseOut | None
    candidate_release: ReleaseOut | None
    rollback_target: ReleaseOut | None
    batches: list[BatchOut]
    releases: list[ReleaseOut]
    quarantine_stats: QuarantineStats
    pipelines: list[PipelineOut]


class CTRunRequest(StrictModel):
    mode: Literal["clean_batch", "poisoned_batch"]


class GateDecisionOut(BaseModel):
    verdict: str
    rule: int
    reason: str
    promoted: bool


class CTRunResponse(BaseModel):
    batch_summary: dict[str, Any]
    iforest_report: dict[str, Any]
    champion_vs_challenger: dict[str, Any]
    gate_decision: GateDecisionOut
    new_release_id: str


class TransitionRequest(StrictModel):
    target_release_id: ReleaseId
    expected_active_release: ReleaseId | None
    reason: Annotated[str, Field(min_length=1, max_length=500)]


class TransitionResponse(BaseModel):
    previous_active: str | None
    new_active: str
    audit_id: int


def _release_out(release: Release) -> ReleaseOut:
    return ReleaseOut(
        release_id=release.release_id,
        parent_release_id=release.parent_release_id,
        status=release.status.value,
        catalog_version=release.catalog_version,
        artifact_sha256=release.artifact_sha256,
        gate_decision=release.gate_decision,
        decision_reason=release.decision_reason,
        metrics=release.metrics,
        created_at=release.created_at.isoformat(),
        promoted_at=release.promoted_at.isoformat() if release.promoted_at else None,
    )


@router.get("/overview")
def overview(db: DbDep, settings: SettingsDep) -> OverviewResponse:
    env = settings.env
    repo = SqliteRegistryRepository(db)
    releases = repo.list_releases(env)
    active = repo.get_active(env)
    candidates = [
        r for r in releases if r.status is ReleaseStatus.CANDIDATE and r.gate_decision == "PROPOSE_PILOT"
    ]
    archived = [r for r in releases if r.status is ReleaseStatus.ARCHIVED]
    parent = next((r for r in archived if active and r.release_id == active.parent_release_id), None)
    rollback_target = parent or (archived[-1] if archived else None)
    batches = db.execute(
        "SELECT batch_id, window_start, window_end, received_count, accepted_count, duplicate_count, "
        "rule_excluded_count, iforest_quarantined, candidate_release FROM telemetry_batches "
        "WHERE environment = ? ORDER BY window_start DESC LIMIT 24",
        (env,),
    ).fetchall()
    stats = dict(
        db.execute(
            "SELECT quarantine_status, COUNT(*) FROM telemetry_events WHERE environment = ? "
            "GROUP BY quarantine_status",
            (env,),
        ).fetchall()
    )
    runs = db.execute(
        "SELECT COUNT(*), MAX(created_at) FROM admin_audit_log WHERE environment = ? AND action = ?",
        (env, AuditAction.TRIGGER_CT.value),
    ).fetchone()
    return OverviewResponse(
        active_release=_release_out(active) if active else None,
        candidate_release=_release_out(candidates[-1]) if candidates else None,
        rollback_target=_release_out(rollback_target) if rollback_target else None,
        batches=[BatchOut(**dict(zip(BatchOut.model_fields, row, strict=True))) for row in batches],
        releases=[_release_out(r) for r in releases],
        quarantine_stats=QuarantineStats(**stats),
        pipelines=[PipelineOut(name="continuous_training", runs=runs[0], last_run_at=runs[1])],
    )


@router.post("/ct/run")
def run_ct(body: CTRunRequest, db: DbDep, registry: RegistryDep, settings: SettingsDep) -> CTRunResponse:
    service = CTGovernanceService(db, registry, settings.env, settings.catalog_version)
    try:
        result = service.run(body.mode)
    except SimulatedBatchForbiddenError:
        raise HTTPException(status_code=403, detail="simulated_batch_only_in_demo") from None
    return CTRunResponse(
        batch_summary=result.batch_summary,
        iforest_report=result.iforest_report,
        champion_vs_challenger=result.champion_vs_challenger,
        gate_decision=GateDecisionOut(**result.gate_decision),
        new_release_id=result.new_release_id,
    )


def _transition(
    action: Literal["rollout", "rollback"],
    body: TransitionRequest,
    registry: ReleaseRegistry,
    env: str,
    db: DatabaseConnection,
) -> TransitionResponse:
    call = registry.activate if action == "rollout" else registry.rollback
    try:
        with DB_WRITE_LOCK, transaction(db):
            result: TransitionResult = call(
                env,
                body.target_release_id,
                expected_active_release=body.expected_active_release,
                actor=ACTOR,
                reason=body.reason,
            )
    except ReleaseConflictError:
        raise HTTPException(status_code=409, detail="active_release_conflict") from None
    except ReleaseNotEligibleError:
        # Ineligible and unknown targets are indistinguishable by design (docs/06:1.1) and are
        # state conflicts, not malformed input: 409 rather than 422.
        raise HTTPException(status_code=409, detail="release_not_eligible") from None
    return TransitionResponse(
        previous_active=result.previous_active, new_active=result.new_active, audit_id=result.audit_id
    )


@router.post("/rollout")
def rollout(
    body: TransitionRequest, registry: RegistryDep, settings: SettingsDep, db: DbDep
) -> TransitionResponse:
    return _transition("rollout", body, registry, settings.env, db)


@router.post("/rollback")
def rollback(
    body: TransitionRequest, registry: RegistryDep, settings: SettingsDep, db: DbDep
) -> TransitionResponse:
    return _transition("rollback", body, registry, settings.env, db)
