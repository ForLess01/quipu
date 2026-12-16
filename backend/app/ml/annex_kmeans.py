"""Port of the annex K-Means (OFFGRID_MVP_v2.md:322-343) used to cluster Wikispeedia goals.

`app.ml.route.cluster_articles` (scikit-learn) yields a different K=20 partition than the annex's
own deterministic K-Means (4 LCG seeds, k-means++ style seeding, <= 32 Lloyd iterations); on that
partition the clean batch measures 4,918 hits (166 / 102) instead of the documented 4,921
(166 / 99). The CT pipeline therefore reproduces the annex clustering bit for bit.
"""

from __future__ import annotations

import numpy as np

_MASK = 0xFFFFFFFF
MAX_ITERATIONS = 32
SEEDS = (1, 2, 3, 4)


def _lcg(seed: int):
    state = (seed * 1337) & _MASK

    def rnd() -> float:
        nonlocal state
        state = (state * 1664525 + 1013904223) & _MASK
        return state / 4294967296

    return rnd


def _sq_dist(X: np.ndarray, center: np.ndarray) -> np.ndarray:
    """Squared distance with the same left-to-right column accumulation as the annex."""
    total = np.zeros(X.shape[0])
    for j in range(X.shape[1]):
        total = total + (X[:, j] - center[j]) ** 2
    return total


def _run(X: np.ndarray, k: int, seed: int) -> tuple[float, np.ndarray]:
    n = X.shape[0]
    rnd = _lcg(seed)
    centers = [X[int(np.floor(rnd() * n))]]
    ds = np.full(n, np.inf)
    while len(centers) < k:
        ds = np.minimum(ds, _sq_dist(X, centers[-1]))
        remaining = float(np.cumsum(ds)[-1]) * rnd()
        picked = -1
        for i, value in enumerate(ds):
            remaining -= value
            if remaining <= 0:
                picked = i
                break
        if picked < 0:
            raise RuntimeError("k-means seeding found no candidate")
        centers.append(X[picked])
    labels = np.full(n, -1)
    loss = 0.0
    for _ in range(MAX_ITERATIONS):
        dist = np.stack([_sq_dist(X, c) for c in centers])
        new_labels = np.argmin(dist, axis=0)
        loss = float(np.cumsum(dist[new_labels, np.arange(n)])[-1])
        changed = bool((new_labels != labels).any())
        labels = new_labels
        if not changed:
            break
        centers = [
            X[labels == j].sum(axis=0) / np.sum(labels == j) if np.any(labels == j) else centers[j]
            for j in range(k)
        ]
    return loss, labels


def annex_kmeans(X: np.ndarray, k: int) -> np.ndarray:
    """Cluster labels of the best (lowest loss) of the four annex seeds."""
    best_loss = np.inf
    best_labels: np.ndarray | None = None
    for seed in SEEDS:
        loss, labels = _run(np.asarray(X, dtype=float), k, seed)
        if loss < best_loss:
            best_loss, best_labels = loss, labels
    assert best_labels is not None
    return best_labels
