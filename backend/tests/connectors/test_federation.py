"""T-API-03 and T-API-04: federated search, cache, rate limit, timeout and fallbacks."""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import ValidationError

from app.connectors.cache import TTLCache
from app.connectors.errors import NoDataAvailableError
from app.connectors.factory import build_connectors
from app.connectors.federation import FederatedSearch
from app.connectors.models import RawDoc, SearchQuery
from app.connectors.snapshot import SnapshotStore
from tests.connectors.conftest import ATOM_FEED, wiki_handler

pytestmark = pytest.mark.asyncio

ALICIA = "alicia.concytec.gob.pe"


async def _async(value):
    return value


def make_search(net, clock, snapshots=None) -> FederatedSearch:
    return FederatedSearch(
        build_connectors(net.client(), clock, "ops@example.org"),
        TTLCache(clock),
        clock,
        environment="demo",
        catalog_version="cat-1",
        snapshots=snapshots,
    )


def q(topic="automation_peru", languages=("en",), sources=("arxiv",), max_results=5) -> SearchQuery:
    return SearchQuery(topic_id=topic, languages=languages, sources=sources, max_results=max_results)


def snapshot_dir(tmp_path, topic, lang, source, title="Snap"):
    doc = RawDoc(source=source, source_id="s1", lang=lang, title=title, text="cached")
    (tmp_path / f"{topic}__{lang}__{source}.json").write_text(json.dumps([doc.model_dump()]))
    return SnapshotStore(tmp_path)


def arxiv_ok(net):
    net.route("export.arxiv.org", lambda r: _async(httpx.Response(200, text=ATOM_FEED)))


async def test_t_api_03_second_identical_call_is_served_from_cache_with_zero_http(net, clock):
    arxiv_ok(net)
    search = make_search(net, clock)
    first = await search.search(q())
    assert [s.status for s in first.source_status] == ["live"] and len(net.calls) == 1
    second = await search.search(q())
    assert len(net.calls) == 1  # 0 external HTTP requests for the 2nd identical call
    assert [s.status for s in second.source_status] == ["ttl_cache"]
    assert second.source_mode == "live" and second.docs == first.docs


async def test_t_api_03_two_different_queries_space_arxiv_calls_at_least_3_seconds(net, clock):
    arxiv_ok(net)
    search = make_search(net, clock)
    await search.search(q("automation_peru"))
    await search.search(q("solar_andes"))
    times = [t for t, _ in net.to("export.arxiv.org")]
    assert len(times) == 2 and times[1] - times[0] >= 3.0


async def test_t_api_03_cache_is_not_shared_across_different_validated_fields(net, clock):
    arxiv_ok(net)
    search = make_search(net, clock)
    await search.search(q(max_results=5))
    await search.search(q(max_results=6))
    assert len(net.calls) == 2


async def test_t_api_03_ttl_expiry_triggers_a_new_live_call(net, clock):
    arxiv_ok(net)
    search = make_search(net, clock)
    await search.search(q())
    clock._now += 30 * 60
    outcome = await search.search(q())
    assert outcome.source_status[0].status == "live" and len(net.calls) == 2


@pytest.mark.parametrize(
    "bad",
    [
        {"topic_id": "quinoa prices in Puno", "languages": ["en"], "sources": ["arxiv"], "max_results": 5},
        {"topic_id": "solar_andes", "languages": ["fr"], "sources": ["arxiv"], "max_results": 5},
        {"topic_id": "solar_andes", "languages": ["en"], "sources": ["bing"], "max_results": 5},
        {"topic_id": "solar_andes", "languages": ["en", "en"], "sources": ["arxiv"], "max_results": 5},
        {"topic_id": "solar_andes", "languages": ["en"], "sources": ["arxiv"], "max_results": 41},
        {"topic_id": "solar_andes", "languages": ["en"], "sources": ["arxiv"], "max_results": 5, "q": "x"},
    ],
)
async def test_t_api_03_search_query_rejects_free_text_and_out_of_domain_values(bad):
    with pytest.raises(ValidationError):
        SearchQuery(**bad)


async def test_t_api_04_alicia_timeout_gives_partial_fallback_under_6_seconds(net, clock):
    net.hang_route(ALICIA)
    net.route("en.wikipedia.org", lambda r: _async(wiki_handler(r)))
    search = make_search(net, clock)
    start = clock.now()
    outcome = await search.search(q(sources=("wikipedia", "alicia")))
    assert clock.now() - start < 6.0
    assert outcome.source_mode == "partial_fallback"
    statuses = {s.source: s.status for s in outcome.source_status}
    assert statuses == {"wikipedia": "live", "alicia": "unavailable"}
    assert {d.source for d in outcome.docs} == {"wikipedia"}


async def test_t_api_04_alicia_timeout_with_only_snapshot_gives_cached_fallback(net, clock, tmp_path):
    net.hang_route(ALICIA)
    store = snapshot_dir(tmp_path, "automation_peru", "es", "alicia")
    search = make_search(net, clock, store)
    start = clock.now()
    outcome = await search.search(q(languages=("es",), sources=("alicia",)))
    assert clock.now() - start < 6.0
    assert outcome.source_mode == "cached_fallback"
    assert outcome.source_status[0].status == "snapshot"
    assert [d.title for d in outcome.docs] == ["Snap"]


async def test_t_api_04_alicia_timeout_without_any_backup_raises_typed_error(net, clock):
    net.hang_route(ALICIA)
    search = make_search(net, clock)
    start = clock.now()
    with pytest.raises(NoDataAvailableError) as err:
        await search.search(q(languages=("es",), sources=("alicia",)))
    assert clock.now() - start < 6.0
    assert err.value.source_status == [("alicia", "unavailable")]


async def test_t_api_04_repeat_after_alicia_outage_is_fully_served_from_ttl_cache(net, clock):
    net.route("en.wikipedia.org", lambda r: _async(wiki_handler(r)))
    net.json_route(ALICIA, {"records": [{"id": "a", "title": "T"}]})
    search = make_search(net, clock)
    query = q(sources=("wikipedia", "alicia"))
    await search.search(query)
    net.routes.clear()
    net.hang_route(ALICIA)
    net.route("en.wikipedia.org", lambda r: _async(wiki_handler(r)))
    # Per-source TTL entries exist for both sources, so a repeat is fully cached and not degraded.
    again = await search.search(query)
    assert again.source_mode == "live" and {s.status for s in again.source_status} == {"ttl_cache"}


async def test_t_api_04_fallback_never_substitutes_languages_or_sources(net, clock, tmp_path):
    net.hang_route(ALICIA)
    # Snapshots exist for another language and another source only.
    snapshot_dir(tmp_path, "automation_peru", "en", "alicia")
    store = snapshot_dir(tmp_path, "automation_peru", "es", "la_referencia")
    search = make_search(net, clock, store)
    with pytest.raises(NoDataAvailableError):
        await search.search(q(languages=("es",), sources=("alicia",)))
    assert net.to("www.lareferencia.info") == []  # LA Referencia is not silently queried instead


async def test_t_api_04_forbidden_source_is_unavailable_and_not_retried(net, clock):
    net.route(ALICIA, lambda r: _async(httpx.Response(403, text="Anubis")))
    net.route("en.wikipedia.org", lambda r: _async(wiki_handler(r)))
    outcome = await make_search(net, clock).search(q(sources=("wikipedia", "alicia")))
    assert {s.source: s.status for s in outcome.source_status}["alicia"] == "unavailable"
    assert len(net.to(ALICIA)) == 1


async def test_t_api_04_documents_outside_requested_languages_are_dropped(net, clock):
    net.json_route(
        "doaj.org",
        {
            "results": [
                {"id": "1", "bibjson": {"title": "EN", "journal": {"language": ["EN"]}}},
                {"id": "2", "bibjson": {"title": "ES", "journal": {"language": ["ES"]}}},
            ]
        },
    )
    outcome = await make_search(net, clock).search(q(sources=("doaj",), languages=("en",)))
    assert [d.lang for d in outcome.docs] == ["en"]


async def test_t_api_04_responding_source_with_no_matches_is_not_a_failure(net, clock):
    net.json_route("doaj.org", {"results": []})
    outcome = await make_search(net, clock).search(q(sources=("doaj",)))
    assert outcome.source_mode == "live" and outcome.docs == []
