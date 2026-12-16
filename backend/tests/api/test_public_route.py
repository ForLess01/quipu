"""GET /api/route/suggest (docs/06:148, docs/15:38-42)."""

import hashlib
import json
import re
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.mlops.feature_store import load_peru_guided_catalog

URL = "/api/route/suggest"
DOWNLOAD = "/api/pack/download"


def _activate_release(app: FastAPI) -> str:
    registry = app.state.registry
    registry.register_candidate(
        environment="demo",
        release_id="v1.0.0",
        catalog_version="2026.12.15",
        feature_store_sha="a" * 64,
        artifact_sha256="b" * 64,
        min_client_version="1.0.0",
        hyperparameters={},
        metrics={},
    )
    registry.bootstrap_active("demo", "v1.0.0", actor="admin", reason="bootstrap")
    return "v1.0.0"


@pytest.fixture(scope="module")
def catalog_bytes() -> dict[str, int]:
    return {a["id"]: a["bytes"] for a in load_peru_guided_catalog()["articles"]}


def test_route_suggest_without_active_release_is_503(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app()) as client:
        response = client.get(URL, params={"start": "Peru", "goal": "Lake_Titicaca", "k": 5})
    assert response.status_code == 503


def test_route_suggest_peru_to_lake_titicaca(make_app: Callable[..., FastAPI], catalog_bytes) -> None:
    app = make_app()
    with TestClient(app) as client:
        release_id = _activate_release(app)
        response = client.get(URL, params={"start": "Peru", "goal": "Lake_Titicaca", "k": 5})
        assert response.status_code == 200
        body = response.json()
        row = app.state.db.execute(
            "SELECT mode, strategy, release_id, essential_doc_ids, recommended_doc_ids, budget_bytes "
            "FROM decisions WHERE decision_id = ?",
            (body["decision_id"],),
        ).fetchone()

    assert body["release_id"] == release_id
    assert body["essentials"] == ["Peru", "Lake_Titicaca"]
    suggestions = body["suggestions"]
    ids = [s["id"] for s in suggestions]
    assert len(ids) == 5 and len(set(ids)) == 5
    assert set(ids) <= set(catalog_bytes) - {"Peru", "Lake_Titicaca"}
    norms = [s["score_norm"] for s in suggestions]
    assert norms == sorted(norms, reverse=True)
    assert norms[0] == 1.0 and all(0.0 <= n <= 1.0 for n in norms)
    assert all(s["bytes"] == catalog_bytes[s["id"]] for s in suggestions)
    assert all(isinstance(s["reason"], str) and s["reason"] for s in suggestions)

    mode, strategy, saved_release, essentials, recommended, budget = row
    assert (mode, strategy, saved_release) == ("guided_route", "wikispeedia_hybrid", release_id)
    assert json.loads(essentials) == ["Peru", "Lake_Titicaca"]
    assert json.loads(recommended) == ids
    assert budget == sum(catalog_bytes[x] for x in ["Peru", "Lake_Titicaca", *ids])


def test_guided_pack_survives_restart_and_only_serves_authorized_content(make_app) -> None:
    catalog = {a["id"]: a for a in load_peru_guided_catalog()["articles"]}
    app = make_app()
    with TestClient(app) as client:
        _activate_release(app)
        route = client.get(URL, params={"start": "Peru", "goal": "Lake_Titicaca", "k": 5}).json()
        assert re.fullmatch("[0-9a-f]{32}", route["decision_id"])
        suggested = {s["id"] for s in route["suggestions"]}
        assert "Bolivia" in suggested
        body = {"decision_id": route["decision_id"], "doc_ids": ["Peru"], "include_arxiv_html": False}
        first = client.post(DOWNLOAD, json=body)
        assert first.status_code == 200
        assert [f["doc_id"] for f in first.json()["files"]] == ["Lake_Titicaca", "Peru"]

    with TestClient(make_app()) as client:
        response = client.post(DOWNLOAD, json={**body, "doc_ids": ["Bolivia"]})
        assert response.status_code == 200
        pack = response.json()
        files = pack["files"]
        assert [f["doc_id"] for f in files] == ["Bolivia", "Lake_Titicaca", "Peru"]
        assert {"Lake_Titicaca", "Bolivia"} <= set(files[-1]["links"])
        for file in files:
            article = catalog[file["doc_id"]]
            assert file["content_md"] == article["text"]
            assert file["title"] == article["title"]
            assert file["attribution_url"] == article["url"]
            assert (file["source"], file["lang"]) == ("wikipedia", "en")
            assert file["links"] == [i for i in article["links_in_catalog"] if i in catalog]
            encoded = file["content_md"].encode()
            assert len(encoded) == file["bytes"] == article["bytes"]
            assert hashlib.sha256(encoded).hexdigest() == file["sha256"] == article["sha256"]
        assert pack["total_bytes"] == sum(f["bytes"] for f in files)
        manifest = [{k: f[k] for k in ("bytes", "doc_id", "sha256")} for f in files]
        assert hashlib.sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest() == (
            pack["manifest_sha256"]
        )
        unrelated = min(set(catalog) - suggested - set(route["essentials"]))
        assert client.post(DOWNLOAD, json={**body, "doc_ids": [unrelated]}).status_code == 422
        assert client.post(DOWNLOAD, json={**body, "decision_id": "0" * 32}).status_code == 404
        plan = {"doc_ids": ["Bolivia"], "budget_bytes": 250000, "study_minutes": 30}
        assert client.post("/api/pack/plan", json=plan).status_code == 422
    with TestClient(make_app(env="pilot")) as client:
        assert client.post(DOWNLOAD, json=body).status_code == 404


@pytest.mark.parametrize(
    ("change", "status"),
    [("digest", 422), ("version", 404), ("limit", 413)],
)
def test_guided_download_rechecks_integrity_version_and_cap(make_app, monkeypatch, change, status) -> None:
    app = make_app()
    with TestClient(app) as client:
        _activate_release(app)
        route = client.get(URL, params={"start": "Peru", "goal": "Lake_Titicaca"}).json()
        catalog = load_peru_guided_catalog()
        if change == "limit":
            monkeypatch.setattr("app.services.pack.MAX_BUDGET_BYTES", 1)
        elif change == "version":
            catalog["catalog_version"] = "other"
        else:
            next(a for a in catalog["articles"] if a["id"] == "Peru")["sha256"] = "0" * 64
        monkeypatch.setattr("app.services.pack.load_peru_guided_catalog", lambda directory: catalog)
        body = {"decision_id": route["decision_id"], "doc_ids": ["Peru"], "include_arxiv_html": False}
        assert client.post(DOWNLOAD, json=body).status_code == status


def test_route_suggest_is_deterministic(make_app: Callable[..., FastAPI]) -> None:
    app = make_app()
    with TestClient(app) as client:
        _activate_release(app)
        params = {"start": "Peru", "goal": "Machu_Picchu", "k": 3}
        first = client.get(URL, params=params).json()["suggestions"]
        second = client.get(URL, params=params).json()["suggestions"]
    assert first == second


@pytest.mark.parametrize(
    "params",
    [
        {"start": "my secret notes", "goal": "Lake_Titicaca", "k": 5},
        {"start": "Peru", "goal": "Atlantis_SECRET", "k": 5},
        {"start": "Peru", "goal": "Peru", "k": 5},
        {"start": "Peru", "goal": "Lake_Titicaca", "k": 0},
        {"start": "Peru", "goal": "Lake_Titicaca", "k": 15},
    ],
)
def test_route_suggest_rejects_out_of_catalog_or_invalid_input_without_echo(
    make_app: Callable[..., FastAPI], params: dict
) -> None:
    app = make_app()
    with TestClient(app) as client:
        _activate_release(app)
        response = client.get(URL, params=params)
        decisions = app.state.db.execute("SELECT COUNT(*) FROM decisions").fetchone()
    assert response.status_code == 422
    assert "secret" not in response.text.lower()
    assert decisions == (0,)
