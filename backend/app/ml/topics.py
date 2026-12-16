"""NMF topics and the 2-D TruncatedSVD map (docs/15:31-32, docs/15:37)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer

from app.ml.ranking import build_tfidf, fit_svd
from app.ml.text import ALL_STOPWORDS, normalize_text

MIN_TOPICS = 3
MAX_TOPICS = 5
TOP_WORDS = 4
MAX_ITER = 500


@dataclass(frozen=True)
class TopicResult:
    W: np.ndarray
    H: np.ndarray
    top_words: list[list[str]]
    reconstruction_error: float
    n_iter: int
    converged: bool


def fit_topics(texts: Sequence[str], n_topics: int) -> TopicResult:
    if not MIN_TOPICS <= n_topics <= MAX_TOPICS:
        raise ValueError(f"n_topics must be in {MIN_TOPICS}..{MAX_TOPICS}, got {n_topics}")
    vectorizer = TfidfVectorizer(
        preprocessor=normalize_text,
        stop_words=sorted(ALL_STOPWORDS),
        min_df=2,
        max_df=0.7,
        sublinear_tf=True,
    )
    X = vectorizer.fit_transform(texts)
    model = NMF(n_components=n_topics, init="nndsvda", random_state=42, max_iter=MAX_ITER)
    W = model.fit_transform(X)
    vocab = vectorizer.get_feature_names_out()
    top = [[str(vocab[i]) for i in np.argsort(-row, kind="stable")[:TOP_WORDS]] for row in model.components_]
    error = float(model.reconstruction_err_)
    return TopicResult(
        W=W,
        H=model.components_,
        top_words=top,
        reconstruction_error=error,
        n_iter=int(model.n_iter_),
        converged=bool(np.isfinite(error) and model.n_iter_ < MAX_ITER),
    )


def svd_2d(texts: Sequence[str]) -> list[list[float]]:
    """First two TruncatedSVD coordinates per document, or ``[]`` if dimensions are lacking."""
    if len(texts) < 3:
        return []
    X = build_tfidf().fit_transform(texts)
    if min(X.shape) < 3:
        return []
    svd = fit_svd(X, max_components=2)
    if svd is None or svd.n_components < 2:
        return []
    return [[float(v) for v in row] for row in svd.transform(X)]
