"""Federated search over curated topics with TTL cache, snapshot fallback and per-source timeouts."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping

from app.connectors.base import Connector
from app.connectors.cache import TTLCache, make_key
from app.connectors.clock import Clock
from app.connectors.errors import NoDataAvailableError, SourceUnavailableError
from app.connectors.models import RawDoc, SearchOutcome, SearchQuery, SourceStatus
from app.connectors.snapshot import SnapshotStore
from app.connectors.topics import TOPICS

CONNECTOR_TIMEOUT_S = 5.0  # docs/14:111


class FederatedSearch:
    def __init__(
        self,
        connectors: Mapping[str, Connector],
        cache: TTLCache,
        clock: Clock,
        *,
        environment: str,
        catalog_version: str,
        snapshots: SnapshotStore | None = None,
        timeout_s: float = CONNECTOR_TIMEOUT_S,
    ) -> None:
        self._connectors = connectors
        self._cache = cache
        self._clock = clock
        self._env = environment
        self._catalog = catalog_version
        self._snapshots = snapshots
        self._timeout = timeout_s

    async def search(self, query: SearchQuery) -> SearchOutcome:
        results = await asyncio.gather(*(self._resolve(query, s) for s in query.sources))
        statuses = [
            SourceStatus(source=source, status=status)  # type: ignore[arg-type]
            for source, (status, _) in zip(query.sources, results, strict=True)
        ]
        fresh: list[RawDoc] = []
        snap: list[RawDoc] = []
        for status, docs in results:
            if status in ("live", "ttl_cache"):
                fresh.extend(docs)
            elif status == "snapshot":
                snap.extend(docs)
        degraded = any(s.status in ("snapshot", "unavailable") for s in statuses)
        if not degraded:
            mode = "live"
        elif fresh:
            mode = "partial_fallback"
        elif snap:
            mode = "cached_fallback"
        else:
            raise NoDataAvailableError([(s.source, s.status) for s in statuses])
        return SearchOutcome(source_mode=mode, source_status=statuses, docs=fresh + snap)

    async def _resolve(self, query: SearchQuery, source: str) -> tuple[str, list[RawDoc]]:
        key = make_key(
            self._env,
            self._catalog,
            query.topic_id,
            query.languages,
            query.sources,
            query.max_results,
            source,
        )
        cached = self._cache.get(key)
        if cached is not None:
            return "ttl_cache", cached
        connector = self._connectors.get(source)
        if connector is not None:
            try:
                raw = await self._clock.timeout(
                    connector.search(
                        topic=TOPICS[query.topic_id], languages=query.languages, max_results=query.max_results
                    ),
                    self._timeout,
                )
            except (TimeoutError, SourceUnavailableError):
                pass
            else:
                docs = self._restrict(raw, query)
                self._cache.set(key, docs)
                return "live", docs
        snap = self._from_snapshot(query, source)
        if snap:
            return "snapshot", snap
        return "unavailable", []

    @staticmethod
    def _restrict(docs: list[RawDoc], query: SearchQuery) -> list[RawDoc]:
        """Never widen the requested languages; cap at max_results per source."""
        return [d for d in docs if d.lang in query.languages][: query.max_results]

    def _from_snapshot(self, query: SearchQuery, source: str) -> list[RawDoc]:
        if self._snapshots is None:
            return []
        docs: list[RawDoc] = []
        for lang in query.languages:
            docs.extend(self._snapshots.load(query.topic_id, lang, source) or [])
        return self._restrict(docs, query)
