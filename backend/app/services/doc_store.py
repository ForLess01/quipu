"""Bounded in-memory store of documents recently served by /api/search.

Pack planning and download only accept IDs that this server returned (docs/06:162, T-API-02);
the store also keeps the content needed to build packs and the candidate set of each decision.
"""

import threading
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass, field

MAX_DOCS = 2000
MAX_DECISIONS = 500


@dataclass(frozen=True)
class ServedDoc:
    doc_id: str
    title: str
    source: str
    lang: str
    content_md: str
    links: tuple[str, ...]
    attribution_url: str
    rel_score: float
    cluster_id: int

    @property
    def bytes(self) -> int:
        return len(self.content_md.encode("utf-8"))


@dataclass
class DocStore:
    max_docs: int = MAX_DOCS
    max_decisions: int = MAX_DECISIONS
    connectors_mode: str = "live"
    _docs: OrderedDict[str, ServedDoc] = field(default_factory=OrderedDict)
    _decisions: OrderedDict[str, frozenset[str]] = field(default_factory=OrderedDict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def put_many(self, docs: Iterable[ServedDoc]) -> None:
        with self._lock:
            for doc in docs:
                self._docs[doc.doc_id] = doc
                self._docs.move_to_end(doc.doc_id)
            while len(self._docs) > self.max_docs:
                self._docs.popitem(last=False)

    def get_all(self, doc_ids: Iterable[str]) -> dict[str, ServedDoc] | None:
        """Every requested document, or None if any ID was not served (or already evicted)."""
        with self._lock:
            found = {i: self._docs.get(i) for i in doc_ids}
        if any(doc is None for doc in found.values()):
            return None
        return {i: doc for i, doc in found.items() if doc is not None}

    def remember_decision(self, decision_id: str, candidates: Iterable[str]) -> None:
        with self._lock:
            self._decisions[decision_id] = frozenset(candidates)
            while len(self._decisions) > self.max_decisions:
                self._decisions.popitem(last=False)

    def decision_candidates(self, decision_id: str) -> frozenset[str]:
        with self._lock:
            return self._decisions.get(decision_id, frozenset())
