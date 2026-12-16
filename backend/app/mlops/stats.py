"""Paired statistics for the Champion-Challenger gate (docs/17:118-129, docs/15:56).

Inputs are per-decision outcomes (1 = Top-5 hit) of both models on the *same*
cases, in event order. Deltas are `challenger - champion`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy.stats import binomtest

N_RESAMPLES = 2000
CONFIDENCE = 0.95
N_QUARTILES = 4


@dataclass(frozen=True)
class BootstrapCI:
    mean_delta: float
    lo: float
    hi: float


@dataclass(frozen=True)
class ComparisonStats:
    """Gate-ready summary; every `*_pp` field is in percentage points."""

    n: int
    delta_top5_pp: float
    bootstrap_ci95_lo_pp: float
    bootstrap_ci95_hi_pp: float
    mcnemar_p: float
    worst_quartile_delta_pp: float


def _paired(
    champion: Sequence[float] | np.ndarray, challenger: Sequence[float] | np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    a = np.asarray(champion, dtype=float)
    b = np.asarray(challenger, dtype=float)
    if a.ndim != 1 or a.shape != b.shape:
        raise ValueError("champion and challenger must be 1-D arrays of equal length")
    if a.size == 0:
        raise ValueError("paired comparison requires at least one case")
    return a, b


def paired_bootstrap_ci95(
    champion: Sequence[float] | np.ndarray,
    challenger: Sequence[float] | np.ndarray,
    *,
    n_resamples: int = N_RESAMPLES,
    seed: int = 42,
) -> BootstrapCI:
    """Percentile 95% CI of the mean paired delta, resampling cases jointly."""
    a, b = _paired(champion, challenger)
    deltas = b - a
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, deltas.size, size=(n_resamples, deltas.size))
    means = deltas[idx].mean(axis=1)
    tail = (1.0 - CONFIDENCE) / 2.0 * 100.0
    lo, hi = np.percentile(means, [tail, 100.0 - tail])
    return BootstrapCI(float(deltas.mean()), float(lo), float(hi))


def mcnemar_exact_p(
    champion: Sequence[float] | np.ndarray, challenger: Sequence[float] | np.ndarray
) -> float:
    """Exact two-sided binomial McNemar test on discordant pairs."""
    a, b = _paired(champion, challenger)
    a_only = int(np.sum((a > 0) & (b <= 0)))
    b_only = int(np.sum((a <= 0) & (b > 0)))
    discordant = a_only + b_only
    if discordant == 0:
        return 1.0
    return float(binomtest(min(a_only, b_only), discordant, 0.5, alternative="two-sided").pvalue)


def temporal_quartile_deltas(
    champion: Sequence[float] | np.ndarray, challenger: Sequence[float] | np.ndarray
) -> list[float]:
    """Mean paired delta per temporal quartile (4 contiguous blocks by event order)."""
    a, b = _paired(champion, challenger)
    if a.size < N_QUARTILES:
        raise ValueError("temporal quartiles need at least 4 events")
    return [float(np.mean(chunk)) for chunk in np.array_split(b - a, N_QUARTILES)]


def worst_quartile_delta(
    champion: Sequence[float] | np.ndarray, challenger: Sequence[float] | np.ndarray
) -> float:
    return min(temporal_quartile_deltas(champion, challenger))


def compare_models(
    champion: Sequence[float] | np.ndarray,
    challenger: Sequence[float] | np.ndarray,
    *,
    seed: int = 42,
) -> ComparisonStats:
    a, b = _paired(champion, challenger)
    ci = paired_bootstrap_ci95(a, b, seed=seed)
    return ComparisonStats(
        n=int(a.size),
        delta_top5_pp=ci.mean_delta * 100.0,
        bootstrap_ci95_lo_pp=ci.lo * 100.0,
        bootstrap_ci95_hi_pp=ci.hi * 100.0,
        mcnemar_p=mcnemar_exact_p(a, b),
        worst_quartile_delta_pp=worst_quartile_delta(a, b) * 100.0,
    )
