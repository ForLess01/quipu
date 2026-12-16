"""FastAPI composition root: settings, persistence, release registry, search and routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, ingest, public, telemetry
from app.api.deps import validation_error_handler
from app.connectors.cache import TTLCache
from app.connectors.clock import SystemClock
from app.connectors.factory import build_connectors
from app.connectors.federation import FederatedSearch
from app.connectors.snapshot import SnapshotStore
from app.db.postgres import connect_postgres
from app.db.registry_sqlite import SqlRegistryRepository
from app.db.sqlite import connect
from app.mlops.registry import ReleaseRegistry
from app.settings import Settings


def create_app(
    settings: Settings | None = None, *, federated_search: FederatedSearch | None = None
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.db = (
            connect_postgres(settings.database_url.get_secret_value())
            if settings.database_url is not None
            else connect(settings.db_path)
        )
        app.state.registry = ReleaseRegistry(SqlRegistryRepository(app.state.db))
        http_client: httpx.AsyncClient | None = None
        if federated_search is None:
            clock = SystemClock()
            http_client = httpx.AsyncClient()
            app.state.federated_search = FederatedSearch(
                build_connectors(http_client, clock, settings.contact_email),
                TTLCache(clock),
                clock,
                environment=settings.env,
                catalog_version=settings.catalog_version,
                snapshots=SnapshotStore(settings.snapshot_dir),
            )
        else:
            app.state.federated_search = federated_search
        try:
            yield
        finally:
            if http_client is not None:
                await http_client.aclose()
            app.state.db.close()

    app = FastAPI(title="Quipu API", version=settings.app_version, lifespan=lifespan)
    app.state.settings = settings
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Admin-Key"],
    )
    for router_module in (public, telemetry, ingest, admin):
        app.include_router(router_module.router)
    return app


app = create_app()
