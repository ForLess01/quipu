"""T-ML-03: NMF topics and TruncatedSVD projection (docs/17:44, docs/15:31-32)."""

import numpy as np
import pytest

from app.ml.text import ALL_STOPWORDS, normalize_text
from app.ml.topics import fit_topics, svd_2d
from tests.ml.eval_datasets import load_academic_seed_corpus


@pytest.fixture(scope="module")
def seed_texts() -> list[str]:
    frame = load_academic_seed_corpus()
    return [f"{t}. {x}" for t, x in zip(frame["title"], frame["text"], strict=True)]


@pytest.mark.parametrize("k", [3, 4, 5])
def test_t_ml_03_nmf_converges_nonnegative_and_no_stopwords_in_top4(seed_texts, k):
    result = fit_topics(seed_texts, n_topics=k)
    assert result.converged
    assert np.isfinite(result.reconstruction_error)
    assert result.W.shape[1] == k and result.H.shape[0] == k
    assert (result.W >= 0).all() and (result.H >= 0).all()
    assert len(result.top_words) == k
    for words in result.top_words:
        assert len(words) == 4
        for word in words:
            assert normalize_text(word) not in ALL_STOPWORDS


def test_nmf_topics_are_deterministic(seed_texts):
    a = fit_topics(seed_texts, n_topics=4)
    b = fit_topics(seed_texts, n_topics=4)
    assert a.top_words == b.top_words
    np.testing.assert_allclose(a.W, b.W)


def test_nmf_rejects_k_outside_3_to_5(seed_texts):
    with pytest.raises(ValueError):
        fit_topics(seed_texts, n_topics=6)


def test_svd_2d_returns_two_coordinates_per_document(seed_texts):
    coords = svd_2d(seed_texts)
    assert len(coords) == len(seed_texts)
    assert all(len(c) == 2 for c in coords)


def test_svd_2d_is_empty_when_dimensions_are_insufficient():
    assert svd_2d(["solo un documento"]) == []
    assert svd_2d(["alpha beta", "alpha beta"]) == []
