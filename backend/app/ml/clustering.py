"""Dual clustering (docs/15:33): KMeans auto-K by Silhouette + Ward hierarchical tree."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import silhouette_score

CANDIDATE_KS = (3, 4, 5)
SEED = 42


@dataclass(frozen=True)
class ClusteringResult:
    k: int
    labels: list[int]
    silhouettes: dict[int, float]


def auto_kmeans(Z: np.ndarray, ks: Sequence[int] = CANDIDATE_KS, seed: int = SEED) -> ClusteringResult:
    """Fit KMeans for each valid K (``2 <= K < n``) and keep the max-Silhouette one."""
    n = Z.shape[0]
    scores: dict[int, float] = {}
    labels_by_k: dict[int, np.ndarray] = {}
    for k in ks:
        if not 2 <= k < n:
            continue
        labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(Z)
        if len(set(labels)) < 2:
            continue
        scores[k] = float(silhouette_score(Z, labels))
        labels_by_k[k] = labels
    if not scores:
        raise ValueError("not enough documents to cluster")
    best = max(scores, key=lambda k: (scores[k], -k))
    return ClusteringResult(best, [int(x) for x in labels_by_k[best]], scores)


def ward_tree(Z: np.ndarray, doc_ids: Sequence[str]) -> dict[str, Any]:
    """Ward dendrogram as nested JSON-able dicts; every document appears exactly once as a leaf."""
    n = Z.shape[0]
    if n != len(doc_ids):
        raise ValueError("doc_ids length must match the number of rows")
    if n == 0:
        raise ValueError("cannot build a tree without documents")
    if n == 1:
        return {"doc_id": doc_ids[0]}
    model = AgglomerativeClustering(linkage="ward", n_clusters=1, compute_distances=True).fit(Z)
    nodes: list[dict[str, Any]] = [{"doc_id": d} for d in doc_ids]
    for (left, right), dist in zip(model.children_, model.distances_, strict=True):
        a, b = nodes[left], nodes[right]
        size = _size(a) + _size(b)
        nodes.append({"size": size, "distance": float(dist), "children": [a, b]})
    return nodes[-1]


def _size(node: dict[str, Any]) -> int:
    return node.get("size", 1)


def tree_doc_ids(tree: dict[str, Any]) -> list[str]:
    if "doc_id" in tree:
        return [tree["doc_id"]]
    return [d for child in tree["children"] for d in tree_doc_ids(child)]
