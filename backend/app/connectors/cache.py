"""TTL query cache: 30 min, max 100 entries (docs/15:125). Keys never contain free text."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import Sequence

from app.connectors.clock import Clock
from app.connectors.models import RawDoc
from app.connectors.topics import TOPICS

TTL_SECONDS = 30 * 60
MAX_ENTRIES = 100

CacheKey = tuple[str, str, str, tuple[str, ...], tuple[str, ...], int, str]


def make_key(
    environment: str,
    catalog_version: str,
    topic_id: str,
    languages: Sequence[str],
    sources: Sequence[str],
    max_results: int,
    source: str,
) -> CacheKey:
    if topic_id not in TOPICS:
        raise ValueError("unknown topic_id")
    return (
        environment,
        catalog_version,
        topic_id,
        tuple(sorted(languages)),
        tuple(sorted(sources)),
        max_results,
        source,
    )


class TTLCache:
    def __init__(self, clock: Clock, ttl_s: float = TTL_SECONDS, max_entries: int = MAX_ENTRIES) -> None:
        self._clock = clock
        self._ttl = ttl_s
        self._max = max_entries
        self._data: OrderedDict[CacheKey, tuple[float, list[RawDoc]]] = OrderedDict()

    def __len__(self) -> int:
        return len(self._data)

    def get(self, key: CacheKey) -> list[RawDoc] | None:
        entry = self._data.get(key)
        if entry is None:
            return None
        stored_at, docs = entry
        if self._clock.now() - stored_at >= self._ttl:
            del self._data[key]
            return None
        return list(docs)

    def set(self, key: CacheKey, docs: list[RawDoc]) -> None:
        self._data.pop(key, None)
        self._data[key] = (self._clock.now(), list(docs))
        while len(self._data) > self._max:
            self._data.popitem(last=False)
