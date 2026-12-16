"""Tabular Q-Learning pack planner with a Greedy top-N baseline (docs/15:18,34,103).

MDP: state = (topic_mask, budget_bin); action = a cluster, which adds that cluster's
highest-relevance unpicked document that still fits. Reward per pick:
``W_REL*rel + W_TOPIC*[new topic] + W_SOURCE*[new source]``.

Hard invariants hold regardless of what is learned: the pack never exceeds the budget, never
repeats a document, and RL falls back to the Greedy pack if it covers fewer topics.
"""

from __future__ import annotations

import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

EPISODES = 700
ALPHA = 0.2
GAMMA = 0.9
EPS_START = 0.45
EPS_END = 0.05
W_REL = 1.0
W_TOPIC = 0.8
W_SOURCE = 0.6
BUDGET_BINS = 10


@dataclass(frozen=True)
class PackItem:
    doc_id: str
    rel_score: float
    cluster_id: int
    source: str
    bytes: int


@dataclass(frozen=True)
class PackPlan:
    rl_pack_ids: list[str]
    greedy_pack_ids: list[str]
    comparison: dict[str, Any]


def _dedupe(items: list[PackItem]) -> list[PackItem]:
    seen: set[str] = set()
    out = []
    for it in items:
        if it.doc_id not in seen and it.bytes >= 0:
            seen.add(it.doc_id)
            out.append(it)
    return out


def greedy_pack(items: list[PackItem], budget_bytes: int) -> list[str]:
    """Top-N by relevance that fits (items that do not fit are skipped)."""
    picked, used = [], 0
    for it in sorted(_dedupe(items), key=lambda i: (-i.rel_score, i.doc_id)):
        if used + it.bytes <= budget_bytes:
            picked.append(it.doc_id)
            used += it.bytes
    return picked


class _Env:
    def __init__(self, items: list[PackItem], budget: int) -> None:
        self.budget = budget
        self.clusters = sorted({i.cluster_id for i in items})
        self.bit = {c: 1 << k for k, c in enumerate(self.clusters)}
        top = max((i.rel_score for i in items), default=1.0) or 1.0
        self.rel = {i.doc_id: i.rel_score / top for i in items}
        self.queues = {
            c: sorted(
                (i for i in items if i.cluster_id == c),
                key=lambda i: (-i.rel_score, i.doc_id),
            )
            for c in self.clusters
        }

    def bin(self, remaining: int) -> int:
        if self.budget <= 0:
            return 0
        return min(BUDGET_BINS - 1, remaining * BUDGET_BINS // self.budget)

    def candidate(self, cluster: int, taken: set[str], remaining: int) -> PackItem | None:
        for it in self.queues[cluster]:
            if it.doc_id not in taken and it.bytes <= remaining:
                return it
        return None

    def reward(self, it: PackItem, mask: int, sources: set[str]) -> float:
        return (
            W_REL * self.rel[it.doc_id]
            + (W_TOPIC if not mask & self.bit[it.cluster_id] else 0.0)
            + (W_SOURCE if it.source not in sources else 0.0)
        )


def _run(env: _Env, q: dict, rng: random.Random | None, eps: float, learn: bool) -> list[PackItem]:
    taken: set[str] = set()
    sources: set[str] = set()
    picked: list[PackItem] = []
    mask, remaining = 0, env.budget
    while True:
        state = (mask, env.bin(remaining))
        options = {}
        for c in env.clusters:
            it = env.candidate(c, taken, remaining)
            if it is not None:
                options[c] = (it, env.reward(it, mask, sources))
        if not options:
            return picked
        if rng is not None and rng.random() < eps:
            action = rng.choice(sorted(options))
        else:
            action = max(options, key=lambda c: (q[state][c], options[c][1], -c))
        it, r = options[action]
        taken.add(it.doc_id)
        sources.add(it.source)
        picked.append(it)
        mask |= env.bit[it.cluster_id]
        remaining -= it.bytes
        if learn:
            nxt = (mask, env.bin(remaining))
            nxt_q = [q[nxt][c] for c in env.clusters if env.candidate(c, taken, remaining)]
            has_next = bool(nxt_q)
            future = max(nxt_q) if has_next else 0.0
            target = r + (GAMMA * future if has_next else 0.0)
            q[state][action] += ALPHA * (target - q[state][action])


def _utility(picked: list[PackItem], env: _Env) -> float:
    topics = len({i.cluster_id for i in picked})
    sources = len({i.source for i in picked})
    return W_REL * sum(env.rel[i.doc_id] for i in picked) + W_TOPIC * topics + W_SOURCE * sources


def plan_pack(items: list[PackItem], budget_bytes: int, seed: int = 42) -> PackPlan:
    """Learn a policy for ``budget_bytes`` and compare the resulting pack with Greedy."""
    items = _dedupe(items)
    by_id = {i.doc_id: i for i in items}
    greedy_ids = greedy_pack(items, budget_bytes)
    env = _Env(items, budget_bytes)

    q: dict = defaultdict(lambda: defaultdict(float))
    rng = random.Random(seed)
    for ep in range(EPISODES):
        eps = EPS_START + (EPS_END - EPS_START) * ep / max(1, EPISODES - 1)
        _run(env, q, rng, eps, learn=True)
    rl_items = _run(env, q, None, 0.0, learn=False)
    greedy_items = [by_id[d] for d in greedy_ids]

    fell_back = len({i.cluster_id for i in rl_items}) < len({i.cluster_id for i in greedy_items})
    if fell_back:
        rl_items = greedy_items

    rl_bytes = sum(i.bytes for i in rl_items)
    greedy_bytes = sum(i.bytes for i in greedy_items)
    comparison = {
        "rl_utility": _utility(rl_items, env),
        "greedy_utility": _utility(greedy_items, env),
        "topics_cov": {
            "rl": len({i.cluster_id for i in rl_items}),
            "greedy": len({i.cluster_id for i in greedy_items}),
        },
        "sources_cov": {
            "rl": len({i.source for i in rl_items}),
            "greedy": len({i.source for i in greedy_items}),
        },
        "bytes_saved": greedy_bytes - rl_bytes,
        "bytes_used": {"rl": rl_bytes, "greedy": greedy_bytes},
        "fell_back_to_greedy": fell_back,
    }
    return PackPlan([i.doc_id for i in rl_items], greedy_ids, comparison)
