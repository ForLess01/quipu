"""Exercise the first production release using an isolated PostgreSQL database."""

import os
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from ml_pipelines.bootstrap_champion import prepare, register
from pydantic import SecretStr

from app.main import create_app
from app.services.route import load_published_route_bundle
from app.settings import REPO_ROOT, Settings


def test_production_requires_the_registered_route_artifact(tmp_path: Path) -> None:
    dsn = os.environ.get("QUIPU_TEST_POSTGRES_URL")
    if not dsn:
        pytest.skip("set QUIPU_TEST_POSTGRES_URL to a fresh local PostgreSQL test database")

    data = REPO_ROOT / "data"
    store = tmp_path / "feature_store"
    shutil.copytree(data / "feature_store", store, ignore=shutil.ignore_patterns("route_releases"))
    (tmp_path / "raw").symlink_to(data / "raw", target_is_directory=True)
    release_dir = store / "route_releases"
    settings = Settings(env="prod", database_url=SecretStr(dsn), data_dir=tmp_path)
    release_id = "bootstrap-route-v1"
    path, evidence = prepare(release_id, release_dir, settings)
    manifest_params = {"client_version": settings.app_version}
    route_params = {"start": "Peru", "goal": "Lake_Titicaca", "k": 5}

    with TestClient(create_app(settings)) as client:
        assert client.get("/api/health").status_code == 503
        register(release_id, release_dir, settings)
        register(release_id, release_dir, settings)
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["active_release"] == release_id
        manifest = client.get("/api/manifest/latest", params=manifest_params)
        assert manifest.json()["artifact_sha256"] == evidence["artifact_sha256"]
        assert manifest.json()["compatible"] is True
        route = client.get("/api/route/suggest", params=route_params)
        assert route.status_code == 200, route.json()
        assert route.json()["release_id"] == release_id

        path.write_bytes(b"different bytes")
        load_published_route_bundle.cache_clear()
        assert client.get("/api/health").status_code == 503
        assert client.get("/api/manifest/latest", params=manifest_params).status_code == 503
        assert client.get("/api/route/suggest", params=route_params).status_code == 503
