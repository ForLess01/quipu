"""Statistics behind the Champion-Challenger gate (docs/17:118-129, docs/15:56)."""

import math

import numpy as np
import pytest

from app.mlops import stats


def test_bootstrap_uses_2000_resamples_by_default() -> None:
    assert stats.N_RESAMPLES == 2000


def test_bootstrap_is_seeded_and_deterministic() -> None:
    rng = np.random.default_rng(0)
    champion = rng.integers(0, 2, 300)
    challenger = np.clip(champion + rng.integers(0, 2, 300), 0, 1)
    first = stats.paired_bootstrap_ci95(champion, challenger, seed=7)
    second = stats.paired_bootstrap_ci95(champion, challenger, seed=7)
    assert first == second
    assert first.lo <= first.mean_delta <= first.hi
    assert first.mean_delta == pytest.approx(float(np.mean(challenger - champion)))


def test_bootstrap_clear_improvement_has_positive_lower_bound() -> None:
    champion = np.zeros(400)
    challenger = np.concatenate([np.ones(100), np.zeros(300)])
    ci = stats.paired_bootstrap_ci95(champion, challenger)
    assert ci.lo > 0.0


def test_bootstrap_no_difference_is_degenerate_zero() -> None:
    same = np.array([1, 0, 1, 1, 0, 0, 1, 0])
    ci = stats.paired_bootstrap_ci95(same, same)
    assert (ci.lo, ci.mean_delta, ci.hi) == (0.0, 0.0, 0.0)


def test_bootstrap_rejects_unpaired_or_empty_inputs() -> None:
    with pytest.raises(ValueError):
        stats.paired_bootstrap_ci95([1, 0], [1])
    with pytest.raises(ValueError):
        stats.paired_bootstrap_ci95([], [])


def test_mcnemar_exact_two_sided_matches_binomial() -> None:
    champion = [0] * 10 + [1] * 5
    challenger = [1] * 10 + [1] * 5
    # b = 0 champion-only wins, c = 10 challenger-only wins -> 2 * 0.5**10
    assert stats.mcnemar_exact_p(champion, challenger) == pytest.approx(2 * 0.5**10)


def test_mcnemar_balanced_discordance_is_one() -> None:
    assert stats.mcnemar_exact_p([1, 0, 1, 0], [0, 1, 0, 1]) == 1.0


def test_mcnemar_without_discordant_pairs_is_one() -> None:
    assert stats.mcnemar_exact_p([1, 0, 1], [1, 0, 1]) == 1.0


def test_temporal_quartiles_follow_event_order() -> None:
    champion = np.zeros(8)
    challenger = np.array([1, 1, 0, 0, 0, 0, -1, -1])
    deltas = stats.temporal_quartile_deltas(champion, challenger)
    assert deltas == [1.0, 0.0, 0.0, -1.0]
    assert stats.worst_quartile_delta(champion, challenger) == -1.0


def test_temporal_quartiles_need_at_least_four_events() -> None:
    with pytest.raises(ValueError):
        stats.temporal_quartile_deltas([1, 0, 1], [1, 1, 1])


def test_compare_models_reports_percentage_points() -> None:
    champion = np.zeros(400, dtype=int)
    challenger = np.zeros(400, dtype=int)
    challenger[:40] = 1
    result = stats.compare_models(champion, challenger)
    assert result.n == 400
    assert result.delta_top5_pp == pytest.approx(10.0)
    assert result.bootstrap_ci95_lo_pp > 0.0
    assert result.mcnemar_p < 0.05
    assert math.isfinite(result.worst_quartile_delta_pp)
