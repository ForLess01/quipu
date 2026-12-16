"""T-ML-04: KMeans auto-K by Silhouette + Ward tree (docs/17:45, docs/15:33)."""

import numpy as np
import pytest
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from app.ml.clustering import auto_kmeans, tree_doc_ids, ward_tree
from app.ml.ranking import embed_texts
from tests.ml.eval_datasets import load_academic_seed_corpus


@pytest.fixture(scope="module")
def seed_embedding():
    frame = load_academic_seed_corpus()
    texts = [f"{t}. {x}" for t, x in zip(frame["title"], frame["text"], strict=True)]
    # doc_id repeats across domains (same paper filed in two domains); key by both.
    ids = [f"{d}|{i}" for d, i in zip(frame["domain"], frame["doc_id"], strict=True)]
    return ids, embed_texts(texts)


def test_t_ml_04_live_clustering_picks_exactly_the_max_silhouette_k(seed_embedding):
    _, Z = seed_embedding
    result = auto_kmeans(Z)
    expected = {}
    for k in (3, 4, 5):
        labels = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(Z)
        expected[k] = float(silhouette_score(Z, labels))
    assert set(result.silhouettes) == {3, 4, 5}
    assert result.k == max(expected, key=expected.get)
    assert result.silhouettes[result.k] == pytest.approx(expected[result.k])
    assert len(result.labels) == Z.shape[0]
    assert set(result.labels) == set(range(result.k))


def test_t_ml_04_ward_tree_contains_every_document_exactly_once(seed_embedding):
    ids, Z = seed_embedding
    tree = ward_tree(Z, ids)
    leaves = tree_doc_ids(tree)
    assert sorted(leaves) == sorted(ids)
    assert len(leaves) == len(set(leaves))


def test_ward_tree_handles_single_document():
    assert tree_doc_ids(ward_tree(np.zeros((1, 2)), ["only"])) == ["only"]


def test_ward_tree_is_json_serialisable(seed_embedding):
    import json

    ids, Z = seed_embedding
    assert json.loads(json.dumps(ward_tree(Z, ids)))


def test_auto_kmeans_skips_k_not_below_sample_count():
    Z = np.array([[0.0, 0.0], [0.0, 1.0], [5.0, 5.0], [5.0, 6.0]])
    result = auto_kmeans(Z)
    assert set(result.silhouettes) == {3}
