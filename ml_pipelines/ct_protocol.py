"""Pure functions of the Continuous-Training protocol (annex OFFGRID_MVP_v2.md:345-379, docs/15:50-70)."""

from __future__ import annotations

import io
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

import ml_pipelines  # noqa: F401  (puts backend/ on sys.path)
from app.ml.annex_kmeans import annex_kmeans
from app.ml.anomaly import CONTAMINATION, DWELL_CAP_S, N_ESTIMATORS, QuarantineGate, session_features  # noqa: E402
from app.ml.packer import ALPHA, EPISODES, GAMMA, W_REL, W_SOURCE, W_TOPIC  # noqa: E402
from app.ml.route import (  # noqa: E402
    RouteModel,
    Step,
    TemporalSplit,
    build_graph,
    category_matrix,
    parse_paths,
    temporal_split,
)
from app.mlops import datasets  # noqa: E402

K_CLUSTERS = 20
TOP_K = 5
POISON_COPIES = 20  # the annex's artificial duplicate: train + 20 x val
IF_SEED = 42
N_TRAIN, N_HELDOUT, N_ATTACKS = 300, 200, 40


@dataclass(frozen=True)
class RouteData:
    graph: dict[str, set[str]]
    split: TemporalSplit
    group: dict[str, int]


def load_route_data(raw_dir: Path | None = None) -> RouteData:
    """Wikispeedia graph, annex temporal split (35,406 / 7,535 / 7,549) and annex K=20 clusters."""
    wiki = Path(raw_dir) / "wikispeedia" if raw_dir else None
    graph = build_graph(
        datasets.load_wikispeedia_links(wiki / "links.tsv" if wiki else None).itertuples(
            index=False, name=None
        )
    )
    paths = datasets.load_wikispeedia_paths(wiki / "paths_finished.tsv" if wiki else None)
    split = temporal_split(parse_paths(zip(paths["ts"], paths["path"], strict=True)), graph)
    categories = datasets.load_wikispeedia_categories(wiki / "categories.tsv" if wiki else None)
    articles, X = category_matrix(categories.itertuples(index=False, name=None))
    labels = annex_kmeans(X, K_CLUSTERS)
    return RouteData(graph, split, {a: int(label) for a, label in zip(articles, labels, strict=True)})


def challenger_steps(split: TemporalSplit, batch_type: str) -> list[Step]:
    """`train + val` (clean) or `train + 20 x val` (poisoned)."""
    copies = POISON_COPIES if batch_type == "poisoned" else 1
    return [*split.train, *(split.val * copies)]


def batch_entries(split: TemporalSplit, batch_type: str) -> list[int]:
    """Identity of every received entry: replaying the validation batch repeats the same ids."""
    copies = POISON_COPIES if batch_type == "poisoned" else 1
    return [i for _ in range(copies) for i in range(len(split.val))]


def top_k_hit_vector(
    model: RouteModel, steps: Sequence[Step], graph: Mapping[str, set[str]], k: int = TOP_K
) -> np.ndarray:
    """Per-test-step 0/1 vector: the observed next article ranks within top-k (annex rank rule)."""
    hits = np.zeros(len(steps))
    for i, step in enumerate(steps):
        a, g, b = step.a, step.g, step.b
        target = model.score(a, g, b)
        rank = 1
        for v in graph[a]:
            if v in (a, g):
                continue
            x = model.score(a, g, v)
            if x > target or (x == target and v < b):
                rank += 1
        hits[i] = rank <= k
    return hits


def fitted_counts(model: RouteModel, group: Mapping[str, int]) -> dict[str, Any]:
    """Serializable fitted state of a `RouteModel` (the counts are its only learned parameters)."""
    counts = model.counts()
    return {
        "counts": {name: dict(c) for name, c in counts.items()},
        "group": dict(group),
        "beta_local": model.beta_local,
        "k_clusters": K_CLUSTERS,
        "clustering": "annex_kmeans",
    }


def joblib_bytes(obj: Any) -> bytes:
    buffer = io.BytesIO()
    joblib.dump(obj, buffer)
    return buffer.getvalue()


@dataclass(frozen=True)
class IsolationEvaluation:
    gate: QuarantineGate
    metrics: dict[str, Any]


def _attacks(rng: np.random.Generator, catalog: list[str]) -> np.ndarray:
    """Synthetic bots: < 0.8 s per step, repeated pages, some off-catalog hits."""
    rows = []
    for _ in range(N_ATTACKS):
        n = int(rng.integers(6, 25))
        per_step = float(rng.uniform(0.05, 0.79))
        pool = list(rng.choice(catalog, size=int(rng.integers(2, 6)), replace=False))
        pages = [str(rng.choice(pool)) for _ in range(n)]
        for i in range(n):
            if rng.random() < 0.2:
                pages[i] = f"__off_catalog_{i}"
        rows.append(session_features(pages, per_step * n, catalog=set(catalog)))
    return np.array(rows)


def evaluate_isolation_forest(paths: pd.DataFrame) -> IsolationEvaluation:
    """T-ML-05 protocol on real Wikispeedia sessions: 300 train / 200 held-out humans / 40 bots."""
    sessions = [
        (tuple(raw.split(";")), float(dur))
        for raw, dur in zip(paths["path"], paths["dur"], strict=True)
        if float(dur) > 0
    ]
    rng = np.random.default_rng(IF_SEED)
    order = rng.permutation(len(sessions))
    train = [sessions[i] for i in order[:N_TRAIN]]
    held = [sessions[i] for i in order[N_TRAIN : N_TRAIN + N_HELDOUT]]
    catalog = sorted({p for pages, _ in sessions for p in pages if p != "<"})
    attacks = _attacks(rng, catalog)
    gate = QuarantineGate(random_state=IF_SEED).fit(
        np.array([session_features(pages, dur) for pages, dur in train])
    )
    held_features = np.array([session_features(pages, dur) for pages, dur in held])
    scores = np.concatenate([gate.score(held_features), gate.score(attacks)])
    labels = np.concatenate([np.zeros(len(held_features)), np.ones(len(attacks))])
    metrics = {
        "protocol": "T-ML-05: 300 train / 200 held-out human sessions / 40 synthetic bots (seed 42)",
        "roc_auc": float(roc_auc_score(labels, scores)),
        "attack_recall": float(np.mean(gate.is_quarantined(attacks))),
        "human_fp_rate": float(np.mean(gate.is_quarantined(held_features))),
        "n_estimators": N_ESTIMATORS,
        "contamination": CONTAMINATION,
        "dwell_cap_s": DWELL_CAP_S,
        "dwell_transform": "log1p",
    }
    return IsolationEvaluation(gate, metrics)


def q_policy_config() -> dict[str, Any]:
    """docs/15:103 Q-Learning hyper-parameters (the policy itself is trained per pack request)."""
    return {
        "alpha": ALPHA, "gamma": GAMMA, "episodes": EPISODES,
        "w_rel": W_REL, "w_topic": W_TOPIC, "w_source": W_SOURCE,
    }  # fmt: skip


def count_wins_losses(champion: np.ndarray, challenger: np.ndarray) -> tuple[int, int]:
    return int(np.sum((challenger == 1) & (champion == 0))), int(np.sum((challenger == 0) & (champion == 1)))
