"""`ml_pipelines/build_snapshots.py`: per-(topic, lang, source) Snapshot Fallback files (docs/14:40)."""

import asyncio
import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import pytest
from ml_pipelines import build_snapshots as bs

from app.connectors.cache import TTLCache
from app.connectors.clock import SystemClock
from app.connectors.errors import NoDataAvailableError, SourceUnavailableError
from app.connectors.federation import FederatedSearch
from app.connectors.models import ALL_SOURCES, RawDoc, SearchQuery, SourceStatus
from app.connectors.snapshot import SnapshotStore
from app.connectors.topics import TOPICS
from app.settings import REPO_ROOT


class FakeConnector:
    def __init__(self, name: str, fail: bool = False) -> None:
        self.name = name
        self.fail = fail
        self.calls: list[tuple[str, tuple[str, ...], int]] = []

    async def search(self, *, topic, languages: Sequence[str], max_results: int) -> list[RawDoc]:
        self.calls.append((topic.topic_id, tuple(languages), max_results))
        if self.fail:
            raise SourceUnavailableError(self.name)
        lang = languages[0]
        other = "es" if lang == "en" else "en"
        return [
            RawDoc(source=self.name, source_id=f"{topic.topic_id}-{lang}-1", lang=lang, title="T1", text="x"),
            RawDoc(
                source=self.name, source_id=f"{topic.topic_id}-{other}-9", lang=other, title="Other", text="y"
            ),
        ]


def _connectors(failing: set[str] = frozenset()) -> dict[str, FakeConnector]:
    return {s: FakeConnector(s, fail=s in failing) for s in ALL_SOURCES}


def test_builds_every_topic_language_and_source(tmp_path: Path) -> None:
    connectors = _connectors()
    report = asyncio.run(bs.build_snapshots(connectors, tmp_path, max_results=7))

    store = SnapshotStore(tmp_path)
    for topic_id in TOPICS:
        for lang in ("en", "es"):
            for source in ALL_SOURCES:
                docs = store.load(topic_id, lang, source)
                assert docs is not None and [d.lang for d in docs] == [lang]
    assert all(
        c.calls and all(n == 7 and len(langs) == 1 for _, langs, n in c.calls) for c in connectors.values()
    )
    assert report["files_written"] == len(TOPICS) * 2 * len(ALL_SOURCES)
    assert {r["status"] for r in report["results"]} == {"live"}


def test_unavailable_source_is_reported_and_writes_no_file(tmp_path: Path) -> None:
    report = asyncio.run(bs.build_snapshots(_connectors({"alicia"}), tmp_path, max_results=5))
    assert not list(tmp_path.glob("*__alicia.json"))
    alicia = [r for r in report["results"] if r["source"] == "alicia"]
    assert len(alicia) == len(TOPICS) * 2 and {r["status"] for r in alicia} == {"unavailable"}
    assert all(r["docs"] == 0 for r in alicia)


def test_existing_snapshot_is_kept_when_the_source_is_unavailable(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    old = [RawDoc(source="alicia", source_id="old", lang="es", title="Old", text="z")]
    store.save("solar_andes", "es", "alicia", old)
    asyncio.run(bs.build_snapshots(_connectors({"alicia"}), tmp_path, max_results=5))
    assert store.load("solar_andes", "es", "alicia") == old


def test_report_never_contains_the_contact_email(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    report = asyncio.run(bs.build_snapshots(_connectors(), tmp_path, max_results=3))
    out = tmp_path / "report.json"
    bs.write_report(report, out)
    assert "contact" not in out.read_text(encoding="utf-8").lower()
    assert "@" not in out.read_text(encoding="utf-8")


def test_save_is_deterministic_validated_and_atomic(tmp_path: Path) -> None:
    store = SnapshotStore(tmp_path)
    docs = [RawDoc(source="wikipedia", source_id="2", lang="en", title="B", text="ñ")]
    path = store.save("solar_andes", "en", "wikipedia", docs)
    first = path.read_bytes()
    store.save("solar_andes", "en", "wikipedia", docs)
    assert path.read_bytes() == first
    assert json.loads(first.decode("utf-8"))[0]["text"] == "ñ"
    assert not list(tmp_path.glob("*.tmp"))
    with pytest.raises(ValueError):
        store.save(
            "solar_andes", "en", "wikipedia", [RawDoc(source="arxiv", source_id="1", lang="en", title="x")]
        )
    with pytest.raises(ValueError):
        store.save(
            "solar_andes",
            "en",
            "wikipedia",
            [RawDoc(source="wikipedia", source_id="1", lang="es", title="x")],
        )


SNAPSHOTS = REPO_ROOT / "data" / "snapshots"


def test_committed_snapshots_are_valid_and_license_audited() -> None:
    assert set(TOPICS) == {
        "automation_peru",
        "lake_titicaca_water",
        "quinoa_frost_altiplano",
        "solar_andes",
        "offline_ml_education",
    }
    files = sorted(SNAPSHOTS.glob("*__*__*.json"))
    store = SnapshotStore(SNAPSHOTS)
    audit = json.loads((SNAPSHOTS / "LICENSE_AUDIT.json").read_text(encoding="utf-8"))
    report = json.loads((SNAPSHOTS / "SNAPSHOT_REPORT.json").read_text(encoding="utf-8"))
    live = {
        store.path_for(row["topic_id"], row["lang"], row["source"]).name
        for row in report["results"]
        if row["status"] == "live"
    }
    assert {path.name for path in files} == live - set(audit["deleted_files"])
    assert {path.stem.split("__")[0] for path in files} == set(TOPICS)
    assert not list(SNAPSHOTS.glob("*__alicia.json"))
    removed: set[tuple[str, str]] = set()
    removed_digests: set[tuple[str, str]] = set()
    for row in audit["removed"]:
        source = row["file"].split("__")[-1].removesuffix(".json")
        if "source_id_sha256" in row:
            removed_digests.add((source, row["source_id_sha256"]))
        else:
            removed.add((source, row["source_id"]))
    kept: dict[str, int] = {}
    for path in files:
        topic_id, lang, source = path.stem.split("__")
        assert topic_id in TOPICS and source in ALL_SOURCES
        docs = store.load(topic_id, lang, source)
        assert docs, path.name
        assert all(d.lang == lang and d.source == source for d in docs)
        assert not {(d.source, d.source_id) for d in docs} & removed
        assert not {
            (d.source, hashlib.sha256(d.source_id.encode()).hexdigest()) for d in docs
        } & removed_digests
        kept[source] = kept.get(source, 0) + len(docs)
    assert kept == audit["docs_kept_by_source"]


@pytest.mark.parametrize("topic_id", TOPICS)
@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("source", ALL_SOURCES)
def test_offline_federation_uses_only_the_selected_snapshot(topic_id: str, lang: str, source: str) -> None:
    store = SnapshotStore(SNAPSHOTS)
    connectors = _connectors(set(ALL_SOURCES))
    clock = SystemClock()
    search = FederatedSearch(
        connectors,
        TTLCache(clock),
        clock,
        environment="demo",
        catalog_version="test",
        snapshots=store,
    )
    query = SearchQuery(topic_id=topic_id, languages=(lang,), sources=(source,), max_results=40)
    expected = store.load(topic_id, lang, source)
    if expected:
        result = asyncio.run(search.search(query))
        assert result.source_mode == "cached_fallback"
        assert result.source_status == [SourceStatus(source=source, status="snapshot")]
        assert result.docs == expected
    else:
        with pytest.raises(NoDataAvailableError) as exc:
            asyncio.run(search.search(query))
        assert exc.value.source_status == [(source, "unavailable")]
    assert connectors[source].calls == [(topic_id, (lang,), query.max_results)]
    assert not any(c.calls for name, c in connectors.items() if name != source)
