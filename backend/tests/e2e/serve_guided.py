"""Run only from the real Playwright config, never the deployment entry point."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from app.connectors.cache import TTLCache
from app.connectors.clock import SystemClock
from app.connectors.federation import FederatedSearch
from app.db.registry_sqlite import SqliteRegistryRepository
from app.main import create_app
from app.settings import Settings
from tests.api.test_admin import seed_v11_active


def serve(root: Path) -> None:
    settings = Settings(env="demo", admin_key=None, db_path=root / "guided.sqlite3")
    clock = SystemClock()
    search = FederatedSearch(
        {}, TTLCache(clock), clock, environment="demo", catalog_version=settings.catalog_version
    )
    app = create_app(settings, federated_search=search)

    @app.post("/_test/seed")
    def seed() -> None:
        registry = app.state.registry
        if SqliteRegistryRepository(app.state.db).get_active("demo") is None:
            seed_v11_active(registry)

    @app.post("/_test/change-release")
    def change_release() -> None:
        app.state.registry.rollback(
            "demo", "v1.0", expected_active_release="v1.1", actor="seed", reason="guided E2E"
        )

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("QUIPU_E2E_API_PORT", "18765")))


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        serve(Path(directory))
