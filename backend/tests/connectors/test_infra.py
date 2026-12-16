"""Rate limiter, TTL cache, snapshot store and topic catalog (T-API-03 building blocks)."""

from __future__ import annotations

import json

import pytest

from app.connectors.cache import MAX_ENTRIES, TTL_SECONDS, TTLCache, make_key
from app.connectors.models import RawDoc
from app.connectors.rate_limit import MIN_INTERVAL_S, RateLimiter, limiter_for
from app.connectors.snapshot import SnapshotStore
from app.connectors.topics import TOPICS

DOC = RawDoc(source="doaj", source_id="1", lang="en", title="t", text="x")


async def _starts(limiter: RateLimiter, clock, n: int) -> list[float]:
    out = []
    for _ in range(n):
        await limiter.acquire()
        out.append(clock.now())
    return out


@pytest.mark.asyncio
async def test_t_api_03_arxiv_limiter_spaces_calls_by_3_seconds(clock):
    starts = await _starts(limiter_for("arxiv", clock), clock, 3)
    assert [b - a for a, b in zip(starts, starts[1:], strict=False)] == [3.0, 3.0]


@pytest.mark.parametrize(
    ("source", "min_gap"),
    [("crossref", 1 / 3), ("doaj", 1 / 1.5), ("alicia", 1.0), ("la_referencia", 1.0)],
)
@pytest.mark.asyncio
async def test_t_api_03_other_connectors_respect_their_documented_rate(clock, source, min_gap):
    starts = await _starts(limiter_for(source, clock), clock, 4)
    gaps = [b - a for a, b in zip(starts, starts[1:], strict=False)]
    assert all(g >= min_gap - 1e-9 for g in gaps)
    assert MIN_INTERVAL_S[source] == pytest.approx(min_gap)


@pytest.mark.asyncio
async def test_t_api_03_limiter_does_not_wait_when_enough_time_passed(clock):
    limiter = limiter_for("arxiv", clock)
    await limiter.acquire()
    await clock.sleep(10)
    before = clock.now()
    await limiter.acquire()
    assert clock.now() == before


def test_t_api_03_cache_expires_after_30_minutes(clock):
    cache = TTLCache(clock)
    key = make_key("demo", "v1", "solar_andes", ["en"], ["doaj"], 5, "doaj")
    cache.set(key, [DOC])
    clock._now = TTL_SECONDS - 1
    assert cache.get(key) == [DOC]
    clock._now = TTL_SECONDS
    assert cache.get(key) is None


def test_t_api_03_cache_holds_at_most_100_entries_evicting_oldest(clock):
    cache = TTLCache(clock)
    keys = [
        make_key("demo", f"v{i}", "solar_andes", ["en"], ["doaj"], 5, "doaj") for i in range(MAX_ENTRIES + 1)
    ]
    for k in keys:
        cache.set(k, [DOC])
    assert len(cache) == MAX_ENTRIES == 100
    assert cache.get(keys[0]) is None
    assert cache.get(keys[-1]) == [DOC]


def test_t_api_03_cache_key_depends_on_env_catalog_and_validated_fields_only():
    base = ("demo", "v1", "solar_andes", ["es", "en"], ["doaj", "arxiv"], 5, "doaj")
    key = make_key(*base)
    assert key == make_key("demo", "v1", "solar_andes", ["en", "es"], ["arxiv", "doaj"], 5, "doaj")
    assert key != make_key("prod", *base[1:])
    assert key != make_key("demo", "v2", *base[2:])
    with pytest.raises(ValueError):
        make_key("demo", "v1", "free text query about quinoa", ["en"], ["doaj"], 5, "doaj")


def test_t_api_03_snapshot_store_reads_per_topic_lang_source_files(tmp_path):
    (tmp_path / "solar_andes__en__doaj.json").write_text(json.dumps([DOC.model_dump()]))
    store = SnapshotStore(tmp_path)
    assert store.load("solar_andes", "en", "doaj") == [DOC]
    assert store.load("solar_andes", "es", "doaj") is None


def test_t_api_03_snapshot_store_rejects_path_traversal_and_corrupt_files(tmp_path):
    store = SnapshotStore(tmp_path)
    with pytest.raises(ValueError):
        store.load("../etc", "en", "doaj")
    (tmp_path / "solar_andes__en__arxiv.json").write_text("{not json")
    assert store.load("solar_andes", "en", "arxiv") is None


def test_t_api_03_topics_catalog_has_the_five_curated_editorial_queries():
    assert set(TOPICS) == {
        "automation_peru",
        "lake_titicaca_water",
        "quinoa_frost_altiplano",
        "solar_andes",
        "offline_ml_education",
    }
    assert TOPICS["automation_peru"].query_en == "Automation models applied in Peru"
    assert (
        TOPICS["quinoa_frost_altiplano"].query_en
        == "AI and precision agriculture for quinoa frost in the Altiplano"
    )
    assert TOPICS["solar_andes"].query_en == "Solar photovoltaic renewable energy in the High Andes"
    assert TOPICS["lake_titicaca_water"].query_en == "Lake Titicaca water quality and pollution monitoring"
    assert TOPICS["offline_ml_education"].query_en == "Machine learning for offline rural education"
