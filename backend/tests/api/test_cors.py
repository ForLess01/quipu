"""Backend CORS boundary (docs/14:157): only configured origins, never a wildcard."""

from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import create_app
from app.settings import Settings

DEV_ORIGIN = "http://localhost:5173"
VERCEL = "https://quipu-forless01.vercel.app"


def _preflight(client: TestClient, origin: str, headers: str = "content-type"):
    return client.options(
        "/api/search",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": headers,
        },
    )


def test_default_allows_local_dev_origin(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app()) as client:
        response = _preflight(client, DEV_ORIGIN)
        health = client.get("/api/health", headers={"Origin": DEV_ORIGIN})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == DEV_ORIGIN
    assert "access-control-allow-credentials" not in response.headers
    assert health.headers["access-control-allow-origin"] == DEV_ORIGIN


def test_unlisted_origin_gets_no_cors_headers(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app()) as client:
        response = _preflight(client, "https://evil.example")
        health = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers
    assert "access-control-allow-origin" not in health.headers


def test_configured_vercel_origin_and_admin_header_are_allowed(tmp_path) -> None:
    settings = Settings(db_path=tmp_path / "demo.sqlite3", cors_origins=[VERCEL])
    with TestClient(create_app(settings)) as client:
        response = _preflight(client, VERCEL, "content-type,x-admin-key")
        dev = _preflight(client, DEV_ORIGIN)
    assert response.headers["access-control-allow-origin"] == VERCEL
    assert "x-admin-key" in response.headers["access-control-allow-headers"].lower()
    assert "access-control-allow-origin" not in dev.headers


@pytest.mark.parametrize(
    "origins", [["*"], ["https://*.vercel.app"], ["not-a-url"], ["http://localhost:5173/"]]
)
def test_wildcards_and_malformed_origins_are_rejected(origins: list[str]) -> None:
    with pytest.raises(ValidationError):
        Settings(cors_origins=origins)


def test_cors_origins_can_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("QUIPU_CORS_ORIGINS", f'["{VERCEL}"]')
    assert Settings().cors_origins == [VERCEL]
