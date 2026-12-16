"""Hybrid ranking (docs/15:29-32): Okapi BM25 + TF-IDF (1,2)-gram + TruncatedSVD cosine."""

from __future__ import annotations

import html
import re
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer
from sklearn.preprocessing import normalize

from app.ml.text import ALL_STOPWORDS, normalize_text, tokenize

HYBRID_WEIGHTS = {"bm25": 0.80, "tfidf": 0.15, "svd": 0.05}
MAX_SVD_COMPONENTS = 8
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")


@dataclass(frozen=True)
class RawDoc:
    doc_id: str
    title: str
    text: str
    source: str
    lang: str


@dataclass(frozen=True)
class CleanDoc:
    doc_id: str
    title: str
    text: str
    source: str
    lang: str


def _clean(value: str) -> str:
    return _SPACE_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", html.unescape(value)))).strip()


def normalized_title(title: str) -> str:
    return _SPACE_RE.sub(" ", _PUNCT_RE.sub(" ", normalize_text(_clean(title)))).strip()


def normalize_documents(raw_docs: Sequence[RawDoc]) -> list[CleanDoc]:
    """RawDoc -> CleanDoc: strip HTML, decode entities, dedup by normalised title (first wins)."""
    seen: set[str] = set()
    clean: list[CleanDoc] = []
    for doc in raw_docs:
        key = normalized_title(doc.title)
        if key in seen:
            continue
        seen.add(key)
        clean.append(CleanDoc(doc.doc_id, _clean(doc.title), _clean(doc.text), doc.source, doc.lang))
    return clean


def _minmax_rows(matrix: np.ndarray) -> np.ndarray:
    """Per-query (row) min-max normalisation; constant rows become zeros."""
    lo = matrix.min(axis=1, keepdims=True)
    span = matrix.max(axis=1, keepdims=True) - lo
    out = np.zeros_like(matrix, dtype=float)
    np.divide(matrix - lo, span, out=out, where=span > 0)
    return out


class BM25:
    """Okapi BM25, sparse and vectorised: scores = Q @ W.T with W precomputed."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._vectorizer = CountVectorizer(analyzer=tokenize)

    def fit(self, docs: Sequence[str]) -> BM25:
        tf = self._vectorizer.fit_transform(docs).tocsr().astype(float)
        n_docs = tf.shape[0]
        doc_len = np.asarray(tf.sum(axis=1)).ravel()
        avgdl = doc_len.mean() if n_docs and doc_len.mean() > 0 else 1.0
        df = np.bincount(tf.indices, minlength=tf.shape[1])
        idf = np.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
        rows = np.repeat(np.arange(n_docs), np.diff(tf.indptr))
        norm = self.k1 * (1.0 - self.b + self.b * doc_len[rows] / avgdl)
        weights = tf.copy()
        weights.data = tf.data * (self.k1 + 1.0) / (tf.data + norm) * idf[tf.indices]
        self._weights = weights.T.tocsr()  # (V, N)
        return self

    def score_many(self, queries: Sequence[str]) -> np.ndarray:
        q = self._vectorizer.transform(queries).astype(float)
        return np.asarray((q @ self._weights).todense())


def _stopword_list() -> list[str]:
    return sorted(ALL_STOPWORDS)


def build_tfidf() -> TfidfVectorizer:
    """TF-IDF over (1,2)-grams with EN+ES stopwords and accent normalisation."""
    return TfidfVectorizer(
        preprocessor=normalize_text,
        stop_words=_stopword_list(),
        ngram_range=(1, 2),
        sublinear_tf=True,
    )


class TfidfRanker:
    def __init__(self) -> None:
        self.vectorizer = build_tfidf()

    def fit(self, docs: Sequence[str]) -> TfidfRanker:
        self._matrix = self.vectorizer.fit_transform(docs)
        return self

    def score_many(self, queries: Sequence[str]) -> np.ndarray:
        q = self.vectorizer.transform(queries)
        return np.asarray((q @ self._matrix.T).todense())


def fit_svd(matrix: sp.spmatrix, max_components: int = MAX_SVD_COMPONENTS) -> TruncatedSVD | None:
    """Uncentred TruncatedSVD (NOT PCA) with up to ``max_components`` bounded by dimensions."""
    n_components = min(max_components, min(matrix.shape) - 1)
    if n_components < 1:
        return None
    svd = TruncatedSVD(n_components=n_components, random_state=42)
    svd.fit(matrix)
    return svd


def svd_embed(matrix: sp.spmatrix, max_components: int = MAX_SVD_COMPONENTS) -> np.ndarray:
    """Row-normalised SVD projection (LSA embedding) used for clustering."""
    svd = fit_svd(matrix, max_components)
    if svd is None:
        return np.zeros((matrix.shape[0], 0))
    return normalize(svd.transform(matrix))


def embed_texts(texts: Sequence[str], max_components: int = MAX_SVD_COMPONENTS) -> np.ndarray:
    return svd_embed(build_tfidf().fit_transform(texts), max_components)


class SvdRanker:
    def __init__(self, tfidf: TfidfRanker) -> None:
        self._tfidf = tfidf

    def fit(self) -> SvdRanker:
        self._svd = fit_svd(self._tfidf._matrix)
        self._docs = normalize(self._svd.transform(self._tfidf._matrix)) if self._svd is not None else None
        return self

    def score_many(self, queries: Sequence[str]) -> np.ndarray:
        n_docs = self._tfidf._matrix.shape[0]
        if self._svd is None or self._docs is None:
            return np.zeros((len(queries), n_docs))
        q = normalize(self._svd.transform(self._tfidf.vectorizer.transform(queries)))
        return q @ self._docs.T


class HybridRanker:
    """``rel_score = 0.80 * mm(BM25) + 0.15 * mm(TF-IDF) + 0.05 * mm(SVD cosine)`` per query."""

    weights = HYBRID_WEIGHTS

    def __init__(self) -> None:
        self.bm25 = BM25()
        self.tfidf = TfidfRanker()
        self.svd = SvdRanker(self.tfidf)

    def fit(self, docs: Sequence[str]) -> HybridRanker:
        self.bm25.fit(docs)
        self.tfidf.fit(docs)
        self.svd.fit()
        return self

    def score_many(self, queries: Sequence[str]) -> np.ndarray:
        parts = {
            "bm25": self.bm25.score_many(queries),
            "tfidf": self.tfidf.score_many(queries),
            "svd": self.svd.score_many(queries),
        }
        total = sum(self.weights[name] * _minmax_rows(m) for name, m in parts.items())
        return np.clip(total, 0.0, 1.0)

    def score(self, query: str) -> np.ndarray:
        return self.score_many([query])[0]
