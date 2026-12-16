"""T-API-01: /api/health and /api/manifest/latest (docs/06:143-154,170; docs/17:59)."""

from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient

ENV = "demo"


def activate_release(app: FastAPI, release_id: str = "v1.0", min_client_version: str = "1.0.0") -> None:
    registry = app.state.registry
    registry.register_candidate(
        environment=ENV,
        release_id=release_id,
        catalog_version="2026.12.15",
        feature_store_sha="f" * 64,
        artifact_sha256="a" * 64,
        min_client_version=min_client_version,
        hyperparameters={},
        metrics={},
    )
    registry.bootstrap_active(ENV, release_id, actor="test", reason="bootstrap")


def test_t_api_01_health_and_manifest_are_consistent(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        activate_release(app)
        health = client.get("/api/health")
        manifest = client.get("/api/manifest/latest", params={"client_version": "1.2.0", "env": ENV})
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["db_ok"] is True
    assert body["app_version"] == app.state.settings.app_version
    assert body["connectors_mode"] == "live"
    assert manifest.status_code == 200
    assert manifest.json() == {
        "release_id": "v1.0",
        "parent_release_id": None,
        "catalog_version": body["catalog_version"],
        "artifact_sha256": "a" * 64,
        "compatible": True,
    }
    assert body["active_release"] == manifest.json()["release_id"]


def test_t_api_01_incompatible_client_is_reported(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        activate_release(app, min_client_version="2.0.0")
        old = client.get("/api/manifest/latest", params={"client_version": "1.9.9"})
        new = client.get("/api/manifest/latest", params={"client_version": "2.0.0"})
    assert old.status_code == 200 and old.json()["compatible"] is False
    assert new.json()["compatible"] is True


def test_t_api_01_semver_compares_numerically_not_lexically(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        activate_release(app, min_client_version="1.9.0")
        response = client.get("/api/manifest/latest", params={"client_version": "1.10.0"})
    assert response.json()["compatible"] is True


def test_t_api_01_503_without_active_release(client: TestClient) -> None:
    health = client.get("/api/health")
    manifest = client.get("/api/manifest/latest", params={"client_version": "1.0.0"})
    assert health.status_code == 503
    assert health.json()["status"] == "unavailable"
    assert health.json()["active_release"] is None
    assert health.json()["db_ok"] is True
    assert manifest.status_code == 503


def test_manifest_env_can_only_confirm_the_deployment_env(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        activate_release(app)
        other = client.get("/api/manifest/latest", params={"client_version": "1.0.0", "env": "prod"})
        same = client.get("/api/manifest/latest", params={"client_version": "1.0.0", "env": ENV})
    assert other.status_code == 403
    assert same.status_code == 200


def test_manifest_rejects_malformed_client_version(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        activate_release(app)
        response = client.get("/api/manifest/latest", params={"client_version": "not a version"})
    assert response.status_code == 422
    assert "not a version" not in response.text
