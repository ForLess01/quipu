"""Ranking metrics over graded relevance judgements (qrels)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence


def ndcg_at_k(ranked_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """NDCG@k with linear gain ``rel / log2(rank + 1)``; 0.0 when nothing is relevant."""
    gains = [max(relevance.get(d, 0), 0) for d in ranked_ids[:k]]
    dcg = sum(g / math.log2(i + 2) for i, g in enumerate(gains))
    ideal = sorted((max(r, 0) for r in relevance.values()), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg > 0 else 0.0


def mrr_at_k(ranked_ids: Sequence[str], relevance: Mapping[str, int], k: int) -> float:
    """Reciprocal rank of the first relevant document within the top k."""
    for i, doc_id in enumerate(ranked_ids[:k]):
        if relevance.get(doc_id, 0) > 0:
            return 1.0 / (i + 1)
    return 0.0
