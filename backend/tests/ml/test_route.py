"""Guided-route model (docs/15:38-42) reproduced against the historical annex (OFFGRID_MVP_v2.md:312-385)."""

import pytest
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from app.ml.route import (
    RouteModel,
    build_graph,
    category_matrix,
    cluster_articles,
    parse_paths,
    temporal_split,
    top_k_hits,
)
from app.mlops.datasets import (
    load_wikispeedia_categories,
    load_wikispeedia_links,
    load_wikispeedia_paths,
)


@pytest.fixture(scope="module")
def wikispeedia():
    graph = build_graph(load_wikispeedia_links().itertuples(index=False, name=None))
    paths_df = load_wikispeedia_paths()
    records = parse_paths(zip(paths_df["ts"], paths_df["path"], strict=True))
    articles, X = category_matrix(load_wikispeedia_categories().itertuples(index=False, name=None))
    return graph, records, articles, X


def test_t_ml_04_wikispeedia_k20_silhouette_on_category_vectors(wikispeedia) -> None:
    """docs/10:15 and docs/17:45: Wikispeedia uses fixed K=20 with `Silhouette >= 0.90`.

    Representation per the annex (OFFGRID_MVP_v2.md:349-354, 362): one-hot top-level category
    vectors from `categories.tsv`.
    """
    _, _, _, X = wikispeedia
    labels = KMeans(n_clusters=20, n_init=10, random_state=42).fit_predict(X)
    score = float(silhouette_score(X, labels))
    print(f"T-ML-04 Wikispeedia k=20 category Silhouette = {score:.4f}")
    assert score >= 0.90


def test_category_matrix_has_annex_shape(wikispeedia) -> None:
    _, _, articles, X = wikispeedia
    assert len(articles) == 4598
    assert X.shape == (4598, 16)
    assert set(X.ravel().tolist()) <= {0.0, 1.0}


def test_temporal_split_matches_annex(wikispeedia) -> None:
    graph, records, _, _ = wikispeedia
    split = temporal_split(records, graph)
    assert (len(split.train), len(split.val), len(split.test)) == (35406, 7535, 7549)


def test_route_model_reproduces_annex_baseline_top5(wikispeedia) -> None:
    graph, records, articles, X = wikispeedia
    split = temporal_split(records, graph)
    group = cluster_articles(articles, X, k=20)
    model = RouteModel.fit(split.train, graph, group)
    assert top_k_hits(model, split.test, graph, k=5) == 4854


def test_rank_excludes_start_and_goal_and_is_deterministic(wikispeedia) -> None:
    graph, records, articles, X = wikispeedia
    split = temporal_split(records, graph)
    model = RouteModel.fit(split.train, graph, cluster_articles(articles, X, k=20))
    candidates = sorted(graph["Peru"])
    ranked = model.rank("Peru", "Lake_Titicaca", candidates)
    assert "Peru" not in ranked and "Lake_Titicaca" not in ranked
    assert sorted(ranked) == sorted(set(candidates) - {"Peru", "Lake_Titicaca"})
    assert ranked == model.rank("Peru", "Lake_Titicaca", list(reversed(candidates)))


@pytest.mark.parametrize("beta", [0.0, 0.10, 0.25])
def test_beta_local_accepts_documented_values(beta: float) -> None:
    model = RouteModel.fit([], {}, {}, beta_local=beta)
    assert model.beta_local == beta


def test_beta_local_rejects_undocumented_values() -> None:
    with pytest.raises(ValueError):
        RouteModel.fit([], {}, {}, beta_local=0.5)


def test_cluster_articles_uses_the_annex_kmeans_partition(wikispeedia) -> None:
    """Served model and CT pipeline must share the annex partition (OFFGRID_MVP_v2.md:316-344, 362)."""
    from app.ml.annex_kmeans import annex_kmeans

    _, _, articles, X = wikispeedia
    group = cluster_articles(articles, X, k=20)
    assert [group[a] for a in articles] == [int(x) for x in annex_kmeans(X, 20)]


def test_route_model_exposes_fitted_counts_read_only(wikispeedia) -> None:
    graph, records, articles, X = wikispeedia
    split = temporal_split(records, graph)
    model = RouteModel.fit(split.train[:100], graph, cluster_articles(articles, X, k=20))
    counts = model.counts()
    assert set(counts) == {"h", "p", "m", "c", "f", "cl"}
    counts["h"].clear()
    assert model.counts()["h"]  # caller got copies
