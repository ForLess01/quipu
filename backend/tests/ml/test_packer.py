"""T-ML-06 — Q-Learning packer vs Greedy baseline (docs/15:18,34,103; docs/17:47)."""

from __future__ import annotations

import time

import pandas as pd
import pytest

from app.ml.packer import (
    ALPHA,
    EPISODES,
    GAMMA,
    W_REL,
    W_SOURCE,
    W_TOPIC,
    PackItem,
    greedy_pack,
    plan_pack,
)
from app.settings import REPO_ROOT

CORPUS = REPO_ROOT / "data" / "feature_store" / "academic_seed_corpus.parquet"
BUDGETS = {"20 KB": 20_000, "40 KB": 40_000, "100 KB": 100_000}


def _fixture_items() -> list[PackItem]:
    """Deterministic fixture derived from corpus columns.

    cluster_id = index of the sorted ``domain`` (5 domains); rel_score = first 8 hex digits
    of the document ``sha256`` scaled to [0, 1) (a stable pseudo-relevance); bytes = text_bytes.
    """
    df = pd.read_parquet(CORPUS)
    domains = sorted(df["domain"].unique())
    return [
        PackItem(
            doc_id=str(r.doc_id),
            rel_score=int(str(r.sha256)[:8], 16) / 16**8,
            cluster_id=domains.index(r.domain),
            source=str(r.source),
            bytes=int(r.text_bytes),
        )
        for r in df.itertuples()
    ]


def test_t_ml_06_hyperparameters_match_docs() -> None:
    assert (EPISODES, ALPHA, GAMMA) == (700, 0.2, 0.9)
    assert (W_REL, W_TOPIC, W_SOURCE) == (1.0, 0.8, 0.6)


@pytest.mark.parametrize("label", list(BUDGETS))
def test_t_ml_06_rl_respects_budget_no_duplicates_and_covers_topics(label: str) -> None:
    items = _fixture_items()
    assert len({i.cluster_id for i in items}) == 5
    budget = BUDGETS[label]
    sizes = {i.doc_id: i.bytes for i in items}

    start = time.perf_counter()
    plan = plan_pack(items, budget, seed=42)
    elapsed_ms = (time.perf_counter() - start) * 1000
    print(f"T-ML-06 {label}: planning {elapsed_ms:.0f} ms, {plan.comparison}")

    assert sum(sizes[d] for d in plan.rl_pack_ids) <= budget
    assert sum(sizes[d] for d in plan.greedy_pack_ids) <= budget
    assert len(plan.rl_pack_ids) == len(set(plan.rl_pack_ids))
    assert plan.comparison["topics_cov"]["rl"] >= plan.comparison["topics_cov"]["greedy"]
    assert elapsed_ms < 500
    assert set(plan.comparison) >= {
        "rl_utility",
        "greedy_utility",
        "topics_cov",
        "sources_cov",
        "bytes_saved",
    }


def test_t_ml_06_greedy_is_top_n_by_relevance_that_fits() -> None:
    items = [
        PackItem("a", 0.9, 0, "s1", 60),
        PackItem("b", 0.8, 1, "s2", 50),  # skipped: 60 + 50 > 100
        PackItem("c", 0.7, 1, "s2", 40),
    ]
    assert greedy_pack(items, 100) == ["a", "c"]


def test_t_ml_06_rl_never_covers_fewer_topics_than_greedy() -> None:
    # Greedy fills the budget with one cluster's high-relevance docs; the fallback guard must
    # keep RL at least as good on topic coverage whatever the learned policy does.
    items = [PackItem(f"x{i}", 0.9 - i * 0.01, 0, "s", 30) for i in range(3)]
    items += [PackItem(f"y{i}", 0.5, 1 + i, f"t{i}", 20) for i in range(3)]
    plan = plan_pack(items, 90, seed=7)
    assert plan.comparison["topics_cov"]["rl"] >= plan.comparison["topics_cov"]["greedy"]
    assert sum(i.bytes for i in items if i.doc_id in plan.rl_pack_ids) <= 90


def test_t_ml_06_plan_is_deterministic_and_handles_empty_or_tiny_budget() -> None:
    items = _fixture_items()
    a = plan_pack(items, 40_000, seed=42)
    b = plan_pack(items, 40_000, seed=42)
    assert a.rl_pack_ids == b.rl_pack_ids
    assert plan_pack(items, 1, seed=42).rl_pack_ids == []
    assert plan_pack([], 1000, seed=42).rl_pack_ids == []
