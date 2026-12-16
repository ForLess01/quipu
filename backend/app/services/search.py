"""SearchOrchestrator: federation -> normaliser -> hybrid ranking -> topics, clusters, tree, SVD map."""

from typing import Annotated, Any

import numpy as np
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, field_validator

from app.api.deps import StrictModel
from app.connectors.federation import FederatedSearch
from app.connectors.models import Language, SearchOutcome, SearchQuery, SourceName, SourceStatus, TopicId
from app.connectors.topics import TOPICS
from app.ml.clustering import auto_kmeans, ward_tree
from app.ml.ranking import HybridRanker, embed_texts, normalize_documents
from app.ml.ranking import RawDoc as MlRawDoc
from app.ml.topics import fit_topics, svd_2d
from app.services.doc_store import DocStore, ServedDoc

MIN_DOCS_FOR_TOPICS = 6


class SearchRequest(StrictModel):
    """docs/06:158: exactly four required fields; strict integer, closed domains, no repeats."""

    topic_id: TopicId
    languages: list[Language] = Field(min_length=1)
    sources: list[SourceName] = Field(min_length=1)
    max_results: Annotated[int, Field(strict=True, ge=1, le=40)]

    @field_validator("languages", "sources")
    @classmethod
    def _no_repeats(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("repeated values")
        return value

    def to_query(self) -> SearchQuery:
        return SearchQuery(
            topic_id=self.topic_id,
            languages=tuple(self.languages),
            sources=tuple(self.sources),
            max_results=self.max_results,
        )


class SearchDoc(BaseModel):
    doc_id: str
    title: str
    source: str
    lang: str
    url: str | None
    rel_score: float
    cluster_id: int
    topic_index: int | None
    bytes: int


class NmfTopic(BaseModel):
    topic_index: int
    top_words: list[str]
    doc_count: int


class Cluster(BaseModel):
    cluster_id: int
    size: int
    doc_ids: list[str]


class SvdPoint(BaseModel):
    doc_id: str
    x: float
    y: float


class SearchResponse(BaseModel):
    topic_id: str
    source_mode: str
    source_status: list[SourceStatus]
    docs: list[SearchDoc]
    nmf_topics: list[NmfTopic]
    clusters: list[Cluster]
    hierarchy_tree: dict[str, Any]
    svd_2d: list[SvdPoint]


class SearchOrchestrator:
    def __init__(self, federated: FederatedSearch, store: DocStore) -> None:
        self._federated = federated
        self._store = store

    async def run(self, query: SearchQuery) -> SearchResponse:
        outcome = await self._federated.search(query)  # NoDataAvailableError propagates to the route
        self._store.connectors_mode = _connectors_mode(outcome.source_mode)
        return await run_in_threadpool(self._rank, query, outcome)

    def _rank(self, query: SearchQuery, outcome: SearchOutcome) -> SearchResponse:
        meta = {f"{d.source}:{d.source_id}": d for d in outcome.docs}
        clean = normalize_documents(
            [MlRawDoc(f"{d.source}:{d.source_id}", d.title, d.text, d.source, d.lang) for d in outcome.docs]
        )
        clean.sort(key=lambda c: c.doc_id)
        if not clean:
            return SearchResponse(
                topic_id=query.topic_id,
                source_mode=outcome.source_mode,
                source_status=outcome.source_status,
                docs=[],
                nmf_topics=[],
                clusters=[],
                hierarchy_tree={},
                svd_2d=[],
            )

        texts = [f"{c.title}. {c.text}" for c in clean]
        topic = TOPICS[query.topic_id]  # the editorial query comes from the catalog, never from user text
        queries = [topic.query(lang) for lang in query.languages]
        scores = HybridRanker().fit(texts).score_many(queries).max(axis=0)
        order = sorted(range(len(clean)), key=lambda i: (-float(scores[i]), clean[i].doc_id))[
            : query.max_results
        ]
        chosen = [clean[i] for i in order]
        chosen_scores = [float(scores[i]) for i in order]
        chosen_texts = [texts[i] for i in order]
        ids = [c.doc_id for c in chosen]

        Z = _embedding(chosen_texts)
        labels = _cluster_labels(Z)
        tree = ward_tree(Z, ids)
        topics, dominant = _nmf(chosen_texts)
        points = svd_2d(chosen_texts)

        docs = [
            SearchDoc(
                doc_id=c.doc_id,
                title=c.title,
                source=c.source,
                lang=c.lang,
                url=meta[c.doc_id].url,
                rel_score=score,
                cluster_id=labels[n],
                topic_index=dominant[n],
                bytes=len(_content_md(c.title, c.text).encode("utf-8")),
            )
            for n, (c, score) in enumerate(zip(chosen, chosen_scores, strict=True))
        ]
        self._store.put_many(
            ServedDoc(
                doc_id=c.doc_id,
                title=c.title,
                source=c.source,
                lang=c.lang,
                content_md=_content_md(c.title, c.text),
                links=(),
                attribution_url=meta[c.doc_id].url or "",
                rel_score=score,
                cluster_id=labels[n],
            )
            for n, (c, score) in enumerate(zip(chosen, chosen_scores, strict=True))
        )
        clusters = [
            Cluster(
                cluster_id=cid,
                size=sum(1 for lab in labels if lab == cid),
                doc_ids=[ids[n] for n, lab in enumerate(labels) if lab == cid],
            )
            for cid in sorted(set(labels))
        ]
        svd = [SvdPoint(doc_id=i, x=p[0], y=p[1]) for i, p in zip(ids, points, strict=False)]
        return SearchResponse(
            topic_id=query.topic_id,
            source_mode=outcome.source_mode,
            source_status=outcome.source_status,
            docs=docs,
            nmf_topics=topics,
            clusters=clusters,
            hierarchy_tree=tree,
            svd_2d=svd,
        )


def _connectors_mode(source_mode: str) -> str:
    return {"live": "live", "partial_fallback": "degraded", "cached_fallback": "snapshot"}[source_mode]


def _content_md(title: str, text: str) -> str:
    return f"# {title}\n\n{text}\n"


def _embedding(texts: list[str]) -> np.ndarray:
    try:
        Z = embed_texts(texts)
    except ValueError:
        Z = np.zeros((len(texts), 0))
    return Z if Z.shape[1] > 0 else np.zeros((len(texts), 1))


def _cluster_labels(Z: np.ndarray) -> list[int]:
    try:
        return auto_kmeans(Z).labels
    except ValueError:  # too few documents for K in {3, 4, 5}: one cluster
        return [0] * Z.shape[0]


def _nmf(texts: list[str]) -> tuple[list[NmfTopic], list[int | None]]:
    none: list[int | None] = [None] * len(texts)
    if len(texts) < MIN_DOCS_FOR_TOPICS:
        return [], none
    k = 3 if len(texts) < 16 else 4 if len(texts) < 30 else 5
    try:
        result = fit_topics(texts, k)
    except ValueError:  # vocabulary too small after stop-word / document-frequency pruning
        return [], none
    dominant: list[int | None] = [int(np.argmax(row)) if row.max() > 0 else None for row in result.W]
    topics = [
        NmfTopic(topic_index=t, top_words=words, doc_count=sum(1 for d in dominant if d == t))
        for t, words in enumerate(result.top_words)
    ]
    return topics, dominant
