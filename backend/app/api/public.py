"""public routes (docs/06:143-154)."""

import re
import sqlite3
import threading
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from psycopg import Error as PostgresError
from pydantic import BaseModel

from app.api.deps import DbDep, SettingsDep
from app.connectors.errors import NoDataAvailableError
from app.db.registry_sqlite import SqlRegistryRepository
from app.db.sqlite import DatabaseConnection
from app.mlops.feature_store import FeatureStoreError
from app.mlops.registry import Release
from app.services.doc_store import DocStore
from app.services.pack import (
    IneligibleDocsError,
    NoActiveReleaseError,
    PackBuilderService,
    PackDownloadRequest,
    PackDownloadResponse,
    PackPlannerService,
    PackPlanRequest,
    PackPlanResponse,
    PackTooLargeError,
    UnknownDecisionError,
)
from app.services.route import InvalidRouteError, RouteService, load_published_route_bundle, load_route_bundle
from app.services.route import NoActiveReleaseError as RouteNoActiveReleaseError
from app.services.search import SearchOrchestrator, SearchRequest, SearchResponse

router = APIRouter(prefix="/api")

_store_lock = threading.Lock()
_SEMVER = re.compile(r"^(\d{1,6})\.(\d{1,6})\.(\d{1,6})")


def get_doc_store(request: Request) -> DocStore:
    with _store_lock:
        store = getattr(request.app.state, "doc_store", None)
        if store is None:
            store = request.app.state.doc_store = DocStore()
    return store


DocStoreDep = Annotated[DocStore, Depends(get_doc_store)]


def _semver(value: str) -> tuple[int, int, int] | None:
    match = _SEMVER.match(value)
    return (int(match[1]), int(match[2]), int(match[3])) if match else None


class HealthResponse(BaseModel):
    status: Literal["ok", "unavailable"]
    app_version: str
    active_release: str | None
    catalog_version: str | None
    db_ok: bool
    connectors_mode: Literal["live", "degraded", "snapshot"]


class ManifestResponse(BaseModel):
    release_id: str
    parent_release_id: str | None
    catalog_version: str
    artifact_sha256: str
    compatible: bool


def _active_release(db: DatabaseConnection, env: str) -> Release | None:
    return SqlRegistryRepository(db).get_active(env)


def _published_bundle(settings: SettingsDep, release: Release):
    if release.catalog_version != settings.catalog_version:
        raise ValueError("Route release references a different catalog")
    return load_published_route_bundle(
        settings.data_dir, release.release_id, release.artifact_sha256, release.feature_store_sha
    )


def _servable_release(db: DatabaseConnection, settings: SettingsDep) -> Release | None:
    release = _active_release(db, settings.env)
    if release is not None and db.dialect == "postgres" and settings.env == "prod":
        try:
            _published_bundle(settings, release)
        except (OSError, ValueError, FeatureStoreError):
            return None
    return release


@router.get("/health")
def health(settings: SettingsDep, db: DbDep, store: DocStoreDep, response: Response) -> HealthResponse:
    try:
        db.execute("SELECT 1").fetchone()
        db_ok = True
        release = _servable_release(db, settings)
    except (sqlite3.Error, PostgresError):
        db_ok, release = False, None
    ok = db_ok and release is not None
    if not ok:
        response.status_code = 503
    return HealthResponse(
        status="ok" if ok else "unavailable",
        app_version=settings.app_version,
        active_release=release.release_id if release else None,
        catalog_version=release.catalog_version if release else None,
        db_ok=db_ok,
        connectors_mode=store.connectors_mode,  # type: ignore[arg-type]
    )


@router.get("/manifest/latest")
def manifest_latest(
    settings: SettingsDep,
    db: DbDep,
    client_version: Annotated[str, Query(pattern=r"^\d{1,6}\.\d{1,6}\.\d{1,6}$")],
    env: Annotated[Literal["demo", "pilot", "prod"] | None, Query()] = None,
) -> ManifestResponse:
    if env is not None and env != settings.env:
        raise HTTPException(status_code=403, detail="environment_mismatch")  # env may only confirm the scope
    try:
        release = _servable_release(db, settings)
    except (sqlite3.Error, PostgresError):
        release = None
    if release is None:
        raise HTTPException(status_code=503, detail="no_active_release")
    client, minimum = _semver(client_version), _semver(release.min_client_version)
    return ManifestResponse(
        release_id=release.release_id,
        parent_release_id=release.parent_release_id,
        catalog_version=release.catalog_version,
        artifact_sha256=release.artifact_sha256,
        compatible=client is not None and minimum is not None and client >= minimum,
    )


@router.post("/search")
async def search(body: SearchRequest, request: Request, store: DocStoreDep) -> SearchResponse:
    orchestrator = SearchOrchestrator(request.app.state.federated_search, store)
    try:
        return await orchestrator.run(body.to_query())
    except NoDataAvailableError:
        raise HTTPException(status_code=503, detail="no_data_available") from None


@router.post("/pack/plan")
def pack_plan(
    body: PackPlanRequest, settings: SettingsDep, db: DbDep, store: DocStoreDep
) -> PackPlanResponse:
    try:
        return PackPlannerService(db, store, settings.env).plan(body)
    except NoActiveReleaseError:
        raise HTTPException(status_code=503, detail="no_active_release") from None
    except IneligibleDocsError:
        raise HTTPException(status_code=422, detail="doc_ids_not_eligible") from None
    except PackTooLargeError:
        raise HTTPException(status_code=413, detail="essentials_exceed_budget") from None


@router.post("/pack/download")
def pack_download(
    body: PackDownloadRequest, settings: SettingsDep, db: DbDep, store: DocStoreDep
) -> PackDownloadResponse:
    try:
        return PackBuilderService(db, store, settings).build(body)
    except UnknownDecisionError:
        raise HTTPException(status_code=404, detail="decision_not_found") from None
    except IneligibleDocsError:
        raise HTTPException(status_code=422, detail="doc_ids_not_eligible") from None
    except PackTooLargeError:
        raise HTTPException(status_code=413, detail="pack_exceeds_budget") from None


class RouteSuggestion(BaseModel):
    id: str
    reason: str
    score_norm: float
    bytes: int


class RouteSuggestResponse(BaseModel):
    decision_id: str
    release_id: str
    essentials: list[str]
    suggestions: list[RouteSuggestion]


@router.get("/route/suggest")
def route_suggest(
    settings: SettingsDep,
    db: DbDep,
    start: Annotated[str, Query(min_length=1, max_length=200)],
    goal: Annotated[str, Query(min_length=1, max_length=200)],
    k: Annotated[int, Query(ge=1, le=14)] = 5,
) -> RouteSuggestResponse:
    """Guided route over curated catalog IDs only; free text never reaches the model (docs/06:148)."""
    try:
        release_id = None
        if db.dialect == "postgres" and settings.env == "prod":
            release = _active_release(db, settings.env)
            if release is None:
                raise RouteNoActiveReleaseError
            bundle = _published_bundle(settings, release)
            release_id = release.release_id
        else:
            bundle = load_route_bundle(settings.data_dir / "raw", settings.data_dir / "feature_store")
        service = RouteService(
            db, settings.env, settings.catalog_version, bundle, bound_release_id=release_id
        )
        result = service.suggest(start, goal, k)
    except InvalidRouteError:
        raise HTTPException(status_code=422, detail="route_not_in_catalog") from None
    except (RouteNoActiveReleaseError, OSError, ValueError, FeatureStoreError, PostgresError):
        raise HTTPException(status_code=503, detail="no_active_release") from None
    return RouteSuggestResponse(
        decision_id=result["decision_id"],
        release_id=result["release_id"],
        essentials=result["essentials"],
        suggestions=[RouteSuggestion(**vars(s)) for s in result["suggestions"]],
    )
