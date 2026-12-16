"""T-API-05: request construction and parsing rules per source, asserted on a mock transport."""

from __future__ import annotations

import httpx
import pytest

from app.connectors.arxiv import ArxivConnector
from app.connectors.crossref import CrossrefConnector, strip_jats
from app.connectors.doaj import DoajConnector
from app.connectors.errors import SourceUnavailableError
from app.connectors.factory import build_connectors
from app.connectors.models import RawDoc
from app.connectors.rate_limit import limiter_for
from app.connectors.topics import TOPICS
from tests.connectors.conftest import ATOM_FEED, wiki_handler

pytestmark = pytest.mark.asyncio

TOPIC = TOPICS["automation_peru"]
MAIL = "ops@example.org"


async def test_t_api_05_crossref_sends_mailto_and_has_abstract_filter(net, clock):
    net.json_route("api.crossref.org", {"message": {"items": []}})
    conn = build_connectors(net.client(), clock, MAIL)["crossref"]
    await conn.search(topic=TOPIC, languages=["en"], max_results=7)
    ((_, req),) = net.calls
    assert req.url.params["mailto"] == MAIL
    assert req.url.params["filter"] == "has-abstract:true"
    assert req.url.params["rows"] == "7"
    assert req.url.params["query"] == TOPIC.query_en


async def test_t_api_05_crossref_strips_jats_tags_and_drops_empty_abstracts(net, clock):
    items = [
        {
            "DOI": "10.1/a",
            "title": ["Paper"],
            "abstract": "<jats:p>Hello <jats:italic>world</jats:italic> &amp; more</jats:p>",
            "URL": "https://doi.org/10.1/a",
        },
        {"DOI": "10.1/b", "title": ["No abstract"], "abstract": ""},
    ]
    net.json_route("api.crossref.org", {"message": {"items": items}})
    conn = CrossrefConnector(net.client(), limiter_for("crossref", clock), MAIL)
    docs = await conn.search(topic=TOPIC, languages=["en"], max_results=5)
    assert [d.text for d in docs] == ["Hello world & more"]
    assert strip_jats("<jats:p>a</jats:p>") == "a"


async def test_t_api_05_doaj_keeps_only_english_and_spanish(net, clock):
    def article(i: str, langs: list[str]) -> dict:
        return {"id": i, "bibjson": {"title": f"T{i}", "abstract": "abs", "journal": {"language": langs}}}

    net.json_route(
        "doaj.org",
        {
            "results": [
                article("1", ["EN"]),
                article("2", ["ES"]),
                article("3", ["RU"]),
                article("4", ["PT", "FR"]),
            ]
        },
    )
    conn = DoajConnector(net.client(), limiter_for("doaj", clock), MAIL)
    docs = await conn.search(topic=TOPIC, languages=["en"], max_results=10)
    assert {d.lang for d in docs} <= {"en", "es"}
    assert [d.source_id for d in docs] == ["1", "2"]
    ((_, req),) = net.calls
    assert req.url.params["pageSize"] == "10"
    assert req.url.path.startswith("/api/search/articles/")


async def test_t_api_05_wikipedia_sends_descriptive_user_agent_and_batched_extracts(net, clock):
    async def handler(request: httpx.Request) -> httpx.Response:
        return wiki_handler(request)

    net.route("en.wikipedia.org", handler)
    conn = build_connectors(net.client(), clock, MAIL)["wikipedia"]
    docs = await conn.search(topic=TOPIC, languages=["en"], max_results=2)
    assert [d.text for d in docs] == ["Quinoa is a grain.", "The Altiplano is a plateau."]
    assert len(net.calls) == 2  # one search + ONE batched extracts request for both titles
    for _, req in net.calls:
        ua = req.headers["User-Agent"]
        assert "Quipu" in ua and "mailto:" in ua and "github.com" in ua
    extracts = net.calls[1][1].url.params
    assert extracts["exintro"] == "1"
    assert extracts["exlimit"] == "max"
    assert extracts["titles"] == "Quinoa|Altiplano"


async def test_t_api_05_wikibooks_uses_wikibooks_host_per_language(net, clock):
    net.route("es.wikibooks.org", lambda r: _async(wiki_handler(r)))
    conn = build_connectors(net.client(), clock, MAIL)["wikibooks"]
    docs = await conn.search(topic=TOPIC, languages=["es"], max_results=2)
    assert {d.lang for d in docs} == {"es"} and {d.source for d in docs} == {"wikibooks"}
    assert net.calls[0][1].url.params["srsearch"] == TOPIC.query_es


async def _async(value):
    return value


async def test_t_api_05_arxiv_parses_atom_abstract_and_builds_query(net, clock):
    net.route("export.arxiv.org", lambda r: _async(httpx.Response(200, text=ATOM_FEED)))
    conn = build_connectors(net.client(), clock, MAIL)["arxiv"]
    docs = await conn.search(topic=TOPIC, languages=["en", "es"], max_results=3)
    assert docs == [
        RawDoc(
            source="arxiv",
            source_id="2401.00001v1",
            lang="en",
            title="Frost prediction for quinoa",
            text="An abstract about frost.",
            url="http://arxiv.org/abs/2401.00001v1",
        )
    ]
    params = net.calls[0][1].url.params
    assert params["search_query"] == f"all:{TOPIC.query_en}"
    assert params["max_results"] == "3"


async def test_t_api_05_arxiv_spanish_only_request_makes_no_call(net, clock):
    conn = build_connectors(net.client(), clock, MAIL)["arxiv"]
    assert await conn.search(topic=TOPIC, languages=["es"], max_results=3) == []
    assert net.calls == []


async def test_t_api_05_arxiv_html_full_text_falls_back_to_abstract_on_404(net, clock):
    doc = RawDoc(source="arxiv", source_id="2401.00001v1", lang="en", title="t", text="the abstract")
    conn: ArxivConnector = build_connectors(net.client(), clock, MAIL)["arxiv"]  # type: ignore[assignment]
    net.route("arxiv.org", lambda r: _async(httpx.Response(404, text="nope")))
    assert await conn.fetch_full_text(doc) == "the abstract"
    net.routes.clear()
    net.route(
        "arxiv.org",
        lambda r: _async(httpx.Response(200, text="<html><script>x()</script><p>Full &amp; text</p></html>")),
    )
    assert await conn.fetch_full_text(doc) == "Full & text"
    assert net.calls[-1][1].url.path == "/html/2401.00001v1"


@pytest.mark.parametrize("name", ["alicia", "la_referencia"])
async def test_t_api_05_vufind_sources_query_by_topic_and_parse_records(net, clock, name):
    host = {"alicia": "alicia.concytec.gob.pe", "la_referencia": "www.lareferencia.info"}[name]
    net.json_route(
        host,
        {
            "records": [
                {"id": "x1", "title": "Tesis", "summary": ["Resumen"], "urls": [{"url": "http://h/1"}]}
            ]
        },
    )
    conn = build_connectors(net.client(), clock, MAIL)[name]
    docs = await conn.search(topic=TOPIC, languages=["es"], max_results=4)
    assert (docs[0].source, docs[0].text, docs[0].url) == (name, "Resumen", "http://h/1")
    assert net.calls[0][1].url.params["lookfor"] == TOPIC.query_es
    assert net.calls[0][1].url.params["limit"] == "4"


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(403, text="Forbidden"),
        httpx.Response(200, text="<title>Making sure you're not a bot!</title> Protected by Anubis"),
    ],
)
async def test_t_api_05_anti_bot_blocks_are_unavailable_and_never_retried(net, clock, response):
    net.route("alicia.concytec.gob.pe", lambda r: _async(response))
    conn = build_connectors(net.client(), clock, MAIL)["alicia"]
    with pytest.raises(SourceUnavailableError):
        await conn.search(topic=TOPIC, languages=["es"], max_results=4)
    assert len(net.calls) == 1
