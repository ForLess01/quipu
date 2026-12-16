"""Shared API fixtures: an app wired to a throwaway SQLite file and a fixed admin key."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings

ADMIN_KEY = "test-admin-key-0123456789"


@pytest.fixture
def make_app(tmp_path: Path) -> Callable[..., FastAPI]:
    def _make(env: str = "demo", admin_key: str | None = ADMIN_KEY, **kwargs: Any) -> FastAPI:
        settings = Settings(env=env, admin_key=admin_key, db_path=tmp_path / f"{env}.sqlite3")
        return create_app(settings, **kwargs)

    return _make


@pytest.fixture
def client(make_app: Callable[..., FastAPI]) -> Iterator[TestClient]:
    with TestClient(make_app()) as test_client:
        yield test_client
