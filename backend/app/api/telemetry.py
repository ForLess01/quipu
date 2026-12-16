"""Telemetry routes: opt-in, idempotent event sync (docs/06:152, docs/17:T-API-07, T-SEC-02..04)."""

from typing import Annotated, Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.api.deps import DbDep, SettingsDep, StrictModel
from app.services.telemetry import EventStatus, TelemetryEvent, TelemetryIngestService

router = APIRouter(prefix="/api")

# Opaque identifiers only: no whitespace, so free text cannot ride in an id field (T-SEC-03).
OpaqueId = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")]
ConsentVersion = Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")]
MAX_EVENTS = 500


class TelemetryEventIn(StrictModel):
    event_id: OpaqueId
    decision_id: OpaqueId
    session_token: OpaqueId
    local_seq: Annotated[int, Field(ge=1, le=2**31 - 1)]
    elapsed_ms: Annotated[int, Field(ge=0, le=10**10)]
    event_type: Literal["open_attempt", "pending_add", "pack_verified", "sync_retry"]
    doc_id: OpaqueId
    interaction_origin: Literal["article_link", "suggested_list", "search_local", "pending_queue"]
    is_online: bool
    outcome: Literal["opened_local", "opened_network", "missing_offline", "integrity_error"]


class TelemetrySyncRequest(StrictModel):
    consent_version: ConsentVersion
    events: Annotated[list[TelemetryEventIn], Field(max_length=MAX_EVENTS)]


class TelemetryEventResult(BaseModel):
    event_id: str
    status: EventStatus
    reason: str | None = None


class TelemetrySyncResponse(BaseModel):
    results: list[TelemetryEventResult]


@router.post("/telemetry/sync", max_body_size=1_048_576)
def sync_telemetry(body: TelemetrySyncRequest, db: DbDep, settings: SettingsDep) -> TelemetrySyncResponse:
    service = TelemetryIngestService(db, settings.env)
    events = [TelemetryEvent(**e.model_dump()) for e in body.events]
    results = service.sync(body.consent_version, events)
    return TelemetrySyncResponse(
        results=[TelemetryEventResult(event_id=r.event_id, status=r.status, reason=r.reason) for r in results]
    )
