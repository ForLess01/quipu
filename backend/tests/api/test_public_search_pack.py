"""T-API-02, T-SEC-03 on /api/search and the 503 / empty-result cases (docs/06:158-171; docs/17:60,75)."""

import hashlib
import json
import logging
import time
from collections.abc import Callable
from typing import Any

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.connectors.errors import NoDataAvailableError
from app.connectors.models import RawDoc, SearchOutcome, SearchQuery, SourceStatus
from app.settings import REPO_ROOT
from tests.api.test_public_health_manifest import ENV, activate_release

SEED = REPO_ROOT / "data" / "feature_store" / "academic_seed_corpus.parquet"
SOURCE_MAP = {
    "Wikipedia_EN": "wikipedia",
    "Wikipedia_ES": "wikipedia",
    "Wikibooks_EN": "wikibooks",
    "arXiv": "arxiv",
    "LA_Referencia": "la_referencia",
    "DOAJ": "doaj",
    "CrossRef": "crossref",
}
ALL_SOURCES = ["wikipedia", "wikibooks", "arxiv", "alicia", "la_referencia", "doaj", "crossref"]
VALID_BODY: dict[str, Any] = {
    "topic_id": "automation_peru",
    "languages": ["en", "es"],
    "sources": ALL_SOURCES,
    "max_results": 24,
}


class FakeFederated:
    """Same `async search(SearchQuery) -> SearchOutcome` shape as FederatedSearch; no network."""

    def __init__(self, *, empty: bool = False, no_data: bool = False) -> None:
        self.calls = 0
        self._empty = empty
        self._no_data = no_data
        self._frame = pd.read_parquet(SEED)

    async def search(self, query: SearchQuery) -> SearchOutcome:
        self.calls += 1
        if self._no_data:
            raise NoDataAvailableError([(s, "unavailable") for s in query.sources])
        docs: list[RawDoc] = []
        rows = self._frame[self._frame["domain"] == query.topic_id]  # offline snapshot of that topic
        for row in rows.itertuples():
            source = SOURCE_MAP[row.source]
            if self._empty or source not in query.sources or row.lang not in query.languages:
                continue
            docs.append(
                RawDoc(
                    source=source,
                    source_id=row.doc_id,
                    lang=row.lang,
                    title=row.title,
                    text=row.text,
                    url=row.url,
                )
            )
        statuses = [SourceStatus(source=s, status="live") for s in query.sources]
        return SearchOutcome(source_mode="live", source_status=statuses, docs=docs[: query.max_results])


@pytest.fixture
def fake() -> FakeFederated:
    return FakeFederated()


@pytest.fixture
def served(make_app: Callable[..., FastAPI], fake: FakeFederated):
    app = make_app(federated_search=fake)
    with TestClient(app) as client:
        activate_release(app)
        yield client, app


def search(client: TestClient, **overrides: Any) -> dict[str, Any]:
    response = client.post("/api/search", json={**VALID_BODY, **overrides})
    assert response.status_code == 200, response.text
    return response.json()


def plan_body(doc_ids: list[str], **overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "doc_ids": doc_ids,
        "budget_bytes": 20_000,
        "study_minutes": 30,
        "pinned_ids": [],
        "removed_ids": [],
    }
    return {**body, **overrides}


def test_t_api_02_search_plan_download_flow(served) -> None:
    client, _ = served
    result = search(client)
    assert result["topic_id"] == "automation_peru"
    assert result["source_mode"] == "live"
    assert len(result["source_status"]) == 7
    docs = result["docs"]
    assert 0 < len(docs) <= 24
    assert len({d["doc_id"] for d in docs}) == len(docs)
    assert {"nmf_topics", "clusters", "hierarchy_tree", "svd_2d"} <= result.keys()
    assert sorted(c for cl in result["clusters"] for c in cl["doc_ids"]) == sorted(d["doc_id"] for d in docs)

    ids = sorted(d["doc_id"] for d in docs)
    budget = 20_000
    plan = client.post("/api/pack/plan", json=plan_body(ids, budget_bytes=budget))
    assert plan.status_code == 200, plan.text
    planned = plan.json()
    assert planned["release_id"] == "v1.0"
    assert set(planned["rl_pack"]["doc_ids"]) <= set(ids)
    assert planned["rl_pack"]["bytes_used"] <= budget
    assert {"rl_utility", "greedy_utility", "topics_cov", "sources_cov", "bytes_saved"} <= planned[
        "metrics_comparison"
    ].keys()

    download = client.post(
        "/api/pack/download",
        json={
            "decision_id": planned["decision_id"],
            "doc_ids": planned["rl_pack"]["doc_ids"],
            "include_arxiv_html": True,
        },
    )
    assert download.status_code == 200, download.text
    pack = download.json()
    files = pack["files"]
    assert {f["doc_id"] for f in files} == set(planned["rl_pack"]["doc_ids"])
    assert pack["total_bytes"] == sum(f["bytes"] for f in files) <= budget
    for f in files:
        encoded = f["content_md"].encode("utf-8")
        assert f["bytes"] == len(encoded)
        assert f["sha256"] == hashlib.sha256(encoded).hexdigest()
        assert {"title", "source", "lang", "links", "attribution_url"} <= f.keys()
    manifest = [{"doc_id": f["doc_id"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in files]
    canonical = json.dumps(sorted(manifest, key=lambda m: m["doc_id"]), separators=(",", ":"), sort_keys=True)
    assert pack["manifest_sha256"] == hashlib.sha256(canonical.encode()).hexdigest()


def test_t_api_02_plan_persists_decision_and_download_persists_pack(served) -> None:
    client, app = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    planned = client.post("/api/pack/plan", json=plan_body(ids)).json()
    row = app.state.db.execute(
        "SELECT strategy, mode, release_id, budget_bytes, environment FROM decisions WHERE decision_id = ?",
        (planned["decision_id"],),
    ).fetchone()
    assert row == ("q_learning", "topic_search", "v1.0", 20_000, ENV)
    pack = client.post(
        "/api/pack/download",
        json={
            "decision_id": planned["decision_id"],
            "doc_ids": planned["rl_pack"]["doc_ids"],
            "include_arxiv_html": False,
        },
    ).json()
    stored = app.state.db.execute(
        "SELECT total_bytes, manifest_sha256, decision_id FROM packs WHERE pack_id = ?", (pack["pack_id"],)
    ).fetchone()
    assert stored == (pack["total_bytes"], pack["manifest_sha256"], planned["decision_id"])


def test_t_api_02_foreign_ids_are_rejected_by_plan(served) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    foreign = client.post("/api/pack/plan", json=plan_body([*ids[:2], "wikipedia:not-served-by-this-server"]))
    free_text = client.post("/api/pack/plan", json=plan_body(["my private study notes about quinoa"]))
    assert foreign.status_code == 422
    assert free_text.status_code == 422
    assert "private study notes" not in free_text.text


def test_t_api_02_download_rejects_foreign_decision_and_foreign_ids(served) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    planned = client.post("/api/pack/plan", json=plan_body(ids[:3], budget_bytes=25_000_000)).json()
    unknown = client.post(
        "/api/pack/download", json={"decision_id": "0" * 32, "doc_ids": ids[:1], "include_arxiv_html": False}
    )
    foreign = client.post(
        "/api/pack/download",
        json={"decision_id": planned["decision_id"], "doc_ids": [ids[-1]], "include_arxiv_html": False},
    )
    assert unknown.status_code == 404
    assert foreign.status_code == 422


@pytest.mark.parametrize("budget", [0, -1, 25_000_001])
def test_plan_budget_bounds_are_enforced(served, budget: int) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    assert client.post("/api/pack/plan", json=plan_body(ids, budget_bytes=budget)).status_code == 422


def test_plan_accepts_the_budget_upper_bound(served) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    assert client.post("/api/pack/plan", json=plan_body(ids, budget_bytes=25_000_000)).status_code == 200


def test_plan_pins_are_essential_and_removed_are_excluded(served) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    pinned, removed = ids[0], ids[1]
    planned = client.post(
        "/api/pack/plan",
        json=plan_body(ids, budget_bytes=25_000_000, pinned_ids=[pinned], removed_ids=[removed]),
    ).json()
    assert pinned in planned["rl_pack"]["doc_ids"]
    assert removed not in planned["rl_pack"]["doc_ids"]
    assert removed not in planned["greedy_baseline"]["doc_ids"]


def test_plan_pins_that_do_not_fit_return_413(served) -> None:
    client, app = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    before = app.state.db.execute("SELECT count(*) FROM decisions").fetchone()[0]
    response = client.post("/api/pack/plan", json=plan_body(ids, budget_bytes=10, pinned_ids=[ids[0]]))
    assert response.status_code == 413
    assert app.state.db.execute("SELECT count(*) FROM decisions").fetchone()[0] == before


def test_plan_rejects_overlapping_pins_and_removals(served) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    response = client.post("/api/pack/plan", json=plan_body(ids, pinned_ids=[ids[0]], removed_ids=[ids[0]]))
    assert response.status_code == 422


def test_plan_503_without_active_release(make_app: Callable[..., FastAPI], fake: FakeFederated) -> None:
    with TestClient(make_app(federated_search=fake)) as client:
        ids = sorted(d["doc_id"] for d in search(client)["docs"])
        assert client.post("/api/pack/plan", json=plan_body(ids)).status_code == 503


def test_plan_never_logs_the_decision_id(served, caplog: pytest.LogCaptureFixture) -> None:
    client, _ = served
    ids = sorted(d["doc_id"] for d in search(client)["docs"])
    with caplog.at_level(logging.DEBUG):
        planned = client.post("/api/pack/plan", json=plan_body(ids)).json()
    assert planned["decision_id"] not in caplog.text


@pytest.mark.parametrize("field", ["query", "raw_query", "notes", "ip_address", "gps", "email"])
def test_t_sec_03_search_rejects_forbidden_fields_without_echo(
    make_app: Callable[..., FastAPI], fake: FakeFederated, field: str
) -> None:
    decoy = "decoy-text-lake-titicaca-xyzzy"
    with TestClient(make_app(federated_search=fake)) as client:
        response = client.post("/api/search", json={**VALID_BODY, field: decoy})
    assert response.status_code == 422
    assert decoy not in response.text
    assert field in response.text
    assert fake.calls == 0


@pytest.mark.parametrize(
    "override",
    [
        {"topic_id": "free text about my quinoa"},
        {"topic_id": "automation_peru "},
        {"languages": []},
        {"languages": ["en", "en"]},
        {"languages": ["fr"]},
        {"sources": []},
        {"sources": ["wikipedia", "wikipedia"]},
        {"sources": ["bing"]},
        {"max_results": 0},
        {"max_results": 41},
        {"max_results": "24"},
    ],
)
def test_search_invalid_bodies_are_422_with_no_connector_calls(
    make_app: Callable[..., FastAPI], fake: FakeFederated, override: dict[str, Any]
) -> None:
    with TestClient(make_app(federated_search=fake)) as client:
        response = client.post("/api/search", json={**VALID_BODY, **override})
    assert response.status_code == 422
    assert fake.calls == 0


def test_search_missing_fields_are_422(make_app: Callable[..., FastAPI], fake: FakeFederated) -> None:
    with TestClient(make_app(federated_search=fake)) as client:
        response = client.post("/api/search", json={"topic_id": "automation_peru"})
    assert response.status_code == 422
    assert fake.calls == 0


def test_search_all_sources_reachable_without_matches_is_200_with_empty_docs(
    make_app: Callable[..., FastAPI],
) -> None:
    with TestClient(make_app(federated_search=FakeFederated(empty=True))) as client:
        result = search(client)
    assert result["docs"] == []
    assert result["source_mode"] == "live"
    assert result["clusters"] == [] and result["nmf_topics"] == [] and result["svd_2d"] == []


def test_search_without_any_data_is_503(make_app: Callable[..., FastAPI]) -> None:
    with TestClient(make_app(federated_search=FakeFederated(no_data=True))) as client:
        response = client.post("/api/search", json=VALID_BODY)
    assert response.status_code == 503


def test_search_ranks_docs_by_editorial_query_and_caps_results(served) -> None:
    client, _ = served
    result = search(client, max_results=5, languages=["en"], sources=["wikipedia", "arxiv"])
    docs = result["docs"]
    assert 0 < len(docs) <= 5
    assert all(d["lang"] == "en" for d in docs)
    scores = [d["rel_score"] for d in docs]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 1.0 for s in scores)


def test_search_small_result_sets_degrade_gracefully(served) -> None:
    client, _ = served
    for n in (1, 2, 3):
        result = search(client, max_results=n, sources=["wikibooks"], languages=["en"])
        assert len(result["docs"]) <= n


SCORECARD_TOPICS = [
    "quinoa_frost_altiplano",
    "automation_peru",
    "solar_andes",
    "lake_titicaca_water",
    "offline_ml_education",
]
SCORECARD_BUDGETS = {"20 KB": 20_000, "40 KB": 40_000, "100 KB": 100_000}


@pytest.mark.parametrize("budget_label", list(SCORECARD_BUDGETS))
@pytest.mark.parametrize("topic_id", SCORECARD_TOPICS)
def test_t_ml_06_scorecard_five_topics_by_three_budgets(served, topic_id: str, budget_label: str) -> None:
    """docs/16 row 5: in the five domains and the three budgets, coverage >= Greedy,
    bytes_used <= budget_bytes, zero duplicates and planning < 500 ms (search -> plan, public API)."""
    client, _ = served
    result = search(client, topic_id=topic_id)
    ids = sorted(d["doc_id"] for d in result["docs"])
    assert len(ids) >= 10
    budget = SCORECARD_BUDGETS[budget_label]

    start = time.perf_counter()
    response = client.post("/api/pack/plan", json=plan_body(ids, budget_bytes=budget))
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert response.status_code == 200, response.text
    planned = response.json()
    metrics = planned["metrics_comparison"]
    print(f"T-ML-06 {topic_id} {budget_label}: {elapsed_ms:.0f} ms, topics_cov={metrics['topics_cov']}")

    for pack in (planned["rl_pack"], planned["greedy_baseline"]):
        assert pack["bytes_used"] <= budget
        assert len(pack["doc_ids"]) == len(set(pack["doc_ids"]))
        assert set(pack["doc_ids"]) <= set(ids)
    assert metrics["topics_cov"]["rl"] >= metrics["topics_cov"]["greedy"]
    assert elapsed_ms < 500
