"""Guided-route model `Start → Goal` (docs/15:38-42).

Faithful port of the historical annex (OFFGRID_MVP_v2.md:345-379):

    score(a, g, v) = ln(1 + h[a,v]) + ln(1 + 8·m[a,g,v]) + ln(1 + 8·1[v → g])
                   + ln(1 + 32·c[g,v] / sqrt(1 + f[v])) + ln(1 + cl[a, km(g), v])
                   + p[v] / 1e6                      (annex popularity tie-break)
                   + β_local · p̃_local(a, g, v)      (docs/15; β_local ∈ {0, 0.10, 0.25})

`km(g)` is the K=20 K-Means cluster of the goal over one-hot top-level category vectors.
"""

import math
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np

from app.ml.annex_kmeans import annex_kmeans

BETA_LOCAL_VALUES = (0.0, 0.10, 0.25)
BACK = "<"
N_CATEGORY_COLUMNS = 16  # annex: Float64Array(1 + 15)


@dataclass(frozen=True)
class PathRecord:
    t: int
    z: tuple[str, ...]


@dataclass(frozen=True)
class Step:
    """First transition `a → b` of a finished path towards goal `g`."""

    a: str
    b: str
    g: str
    z: tuple[str, ...]


@dataclass(frozen=True)
class TemporalSplit:
    train: list[Step]
    val: list[Step]
    test: list[Step]


def parse_paths(rows: Iterable[tuple[str | int, str]]) -> list[PathRecord]:
    """`(timestamp, "A;B;...;Goal")` rows → records sorted by time (stable, like the annex)."""
    records = [PathRecord(int(t), tuple(path.split(";"))) for t, path in rows]
    return sorted(records, key=lambda r: r.t)


def build_graph(edges: Iterable[tuple[str, str]]) -> dict[str, set[str]]:
    graph: dict[str, set[str]] = {}
    for source, destination in edges:
        graph.setdefault(source, set()).add(destination)
    return graph


def category_matrix(rows: Iterable[tuple[str, str]]) -> tuple[list[str], np.ndarray]:
    """One-hot top-level category vectors (`subject.<Top>.…`), articles sorted."""
    category_ids: dict[str, int] = {}
    vectors: dict[str, np.ndarray] = {}
    for article, category in rows:
        top = category.split(".")[1]
        index = category_ids.setdefault(top, len(category_ids))
        vectors.setdefault(article, np.zeros(N_CATEGORY_COLUMNS))[index] = 1.0
    articles = sorted(vectors)
    return articles, np.array([vectors[a] for a in articles])


def cluster_articles(articles: Sequence[str], X: np.ndarray, k: int = 20) -> dict[str, int]:
    """`km(g)`: the annex K-Means partition (bit-exact port), shared by the served model and CT.

    scikit-learn's KMeans reaches the same Silhouette (0.9573) with a different K=20 partition,
    which shifts the documented challenger result from 4,921 (166/99) to 4,918 (166/102).
    """
    labels = annex_kmeans(X, k)
    return dict(zip(articles, (int(label) for label in labels), strict=True))


def temporal_split(records: Sequence[PathRecord], graph: Mapping[str, set[str]]) -> TemporalSplit:
    """70 / 15 / 15 cut points over all records by time, then the annex validity filter."""
    n = len(records)
    val_t = records[math.floor(n * 0.7)].t
    test_t = records[math.floor(n * 0.85)].t
    train: list[Step] = []
    val: list[Step] = []
    test: list[Step] = []
    for record in records:
        z = record.z
        if len(z) < 3:
            continue
        a, b, g = z[0], z[1], z[-1]
        if b in (BACK, g, a) or a == g or b not in graph.get(a, ()):
            continue
        step = Step(a, b, g, z)
        if record.t < val_t:
            train.append(step)
        elif record.t < test_t:
            val.append(step)
        else:
            test.append(step)
    return TemporalSplit(train, val, test)


class RouteModel:
    def __init__(
        self,
        graph: Mapping[str, set[str]],
        group: Mapping[str, int],
        counts: dict[str, Counter],
        beta_local: float,
        p_local: Callable[[str, str, str], float] | None,
    ) -> None:
        self._graph = graph
        self._group = group
        self._h, self._p, self._m = counts["h"], counts["p"], counts["m"]
        self._c, self._f, self._cl = counts["c"], counts["f"], counts["cl"]
        self.beta_local = beta_local
        self._p_local = p_local

    @classmethod
    def fit(
        cls,
        steps: Iterable[Step],
        graph: Mapping[str, set[str]],
        group: Mapping[str, int],
        *,
        beta_local: float = 0.0,
        p_local: Callable[[str, str, str], float] | None = None,
    ) -> "RouteModel":
        if beta_local not in BETA_LOCAL_VALUES:
            raise ValueError(f"beta_local must be one of {BETA_LOCAL_VALUES}")
        counts = {name: Counter() for name in ("h", "p", "m", "c", "f", "cl")}
        for step in steps:
            a, b, g = step.a, step.b, step.g
            counts["h"][(a, b)] += 1
            counts["p"][b] += 1
            counts["m"][(a, g, b)] += 1
            counts["cl"][(a, group.get(g), b)] += 1
            for v in {x for x in step.z[:-1] if x != BACK and x != g}:
                counts["c"][(g, v)] += 1
                counts["f"][v] += 1
        return cls(graph, group, counts, beta_local, p_local)

    def score(self, a: str, g: str, v: str) -> float:
        value = (
            math.log(1 + self._h[(a, v)])
            + math.log(1 + 8 * self._m[(a, g, v)])
            + math.log(1 + 8 * int(g in self._graph.get(v, ())))
            + math.log(1 + 32 * self._c[(g, v)] / math.sqrt(1 + self._f[v]))
            + math.log(1 + self._cl[(a, self._group.get(g), v)])
            + self._p[v] / 1e6
        )
        if self.beta_local and self._p_local is not None:
            value += self.beta_local * self._p_local(a, g, v)
        return value

    def counts(self) -> dict[str, Counter]:
        """Copies of the fitted counts (the model's only learned parameters)."""
        return {
            "h": Counter(self._h),
            "p": Counter(self._p),
            "m": Counter(self._m),
            "c": Counter(self._c),
            "f": Counter(self._f),
            "cl": Counter(self._cl),
        }

    def explain(self, a: str, g: str, v: str) -> dict[str, float]:
        """Per-term contributions of the main score (tie-break and local terms excluded)."""
        return {
            "frequent_next_step": math.log(1 + self._h[(a, v)]),
            "same_goal_history": math.log(1 + 8 * self._m[(a, g, v)]),
            "links_to_goal": math.log(1 + 8 * int(g in self._graph.get(v, ()))),
            "goal_cooccurrence": math.log(1 + 32 * self._c[(g, v)] / math.sqrt(1 + self._f[v])),
            "goal_cluster_history": math.log(1 + self._cl[(a, self._group.get(g), v)]),
        }

    def rank(self, a: str, g: str, candidates: Iterable[str]) -> list[str]:
        """Candidates excluding `a` and `g`, best first; ties broken by name (annex order)."""
        options = {v for v in candidates if v != a and v != g}
        return sorted(options, key=lambda v: (-self.score(a, g, v), v))


def top_k_hits(model: RouteModel, steps: Iterable[Step], graph: Mapping[str, set[str]], k: int) -> int:
    """Count steps whose observed next article `b` ranks within top-`k` (annex rank rule)."""
    hits = 0
    for step in steps:
        a, g, b = step.a, step.g, step.b
        target = model.score(a, g, b)
        rank = 1
        for v in graph[a]:
            if v in (a, g):
                continue
            x = model.score(a, g, v)
            if x > target or (x == target and v < b):
                rank += 1
        hits += rank <= k
    return hits
