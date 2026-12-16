"""T-ML-05 — Isolation Forest quarantine gate (docs/15:52,102; docs/17:46)."""

from __future__ import annotations

import math

import numpy as np
from sklearn.metrics import roc_auc_score

from app.ml.anomaly import (
    DWELL_CAP_S,
    FEATURE_NAMES,
    QuarantineGate,
    session_features,
)
from tests.ml.wikispeedia_sessions import read_finished_sessions

SEED = 42
N_TRAIN, N_HELDOUT, N_ATTACKS = 300, 200, 40


def _human_features(sessions) -> np.ndarray:
    # Every Wikispeedia page belongs to the Wikispeedia catalog => off_catalog_ratio == 0.
    return np.array([session_features(s.pages, s.duration_s) for s in sessions])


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


def _protocol():
    # No length filter: every finished path with a positive duration is a human session.
    sessions = [s for s in read_finished_sessions() if s.duration_s > 0]
    rng = np.random.default_rng(SEED)
    order = rng.permutation(len(sessions))
    train = [sessions[i] for i in order[:N_TRAIN]]
    held = [sessions[i] for i in order[N_TRAIN : N_TRAIN + N_HELDOUT]]
    catalog = sorted({p for s in sessions for p in s.pages if p != "<"})
    return train, held, _attacks(rng, catalog)


def test_t_ml_05_feature_vector_has_five_documented_features() -> None:
    assert FEATURE_NAMES == (
        "event_rate",
        "dup_ratio",
        "entropy",
        "inter_click_s",
        "off_catalog_ratio",
    )
    f = session_features(["a", "b", "a", "x"], 8.0, catalog={"a", "b"})
    assert f.shape == (5,)
    assert f[0] == 4 / 8.0  # event_rate
    assert f[1] == 0.25  # dup_ratio: 1 repeated of 4
    assert math.isclose(f[2], -(0.5 * math.log2(0.5) + 2 * 0.25 * math.log2(0.25)))
    assert math.isclose(f[3], math.log1p(2.0))  # 8s / 4 clicks, log1p transform
    assert f[4] == 0.25  # "x" is off catalog


def test_t_ml_05_dwell_is_capped_before_log1p() -> None:
    f = session_features(["a", "b"], 2000.0)
    assert DWELL_CAP_S == 180.0
    assert math.isclose(f[3], math.log1p(180.0))


def test_t_ml_05_isolation_forest_gate_meets_thresholds() -> None:
    train, held, attacks = _protocol()
    gate = QuarantineGate(random_state=SEED).fit(_human_features(train))
    assert gate.model.n_estimators == 200
    assert gate.model.contamination == 0.01

    human_x = _human_features(held)
    scores = np.concatenate([gate.score(human_x), gate.score(attacks)])
    labels = np.concatenate([np.zeros(len(human_x)), np.ones(len(attacks))])
    auc = roc_auc_score(labels, scores)
    recall = float(gate.is_quarantined(attacks).mean())
    fp = float(gate.is_quarantined(human_x).mean())
    print(f"T-ML-05 ROC-AUC={auc:.4f} recall={recall:.4f} FP={fp:.4f}")

    assert auc >= 0.98
    assert recall >= 0.95
    assert fp <= 0.02


def test_t_ml_05_gate_is_deterministic() -> None:
    train, held, _ = _protocol()
    x = _human_features(train)
    a = QuarantineGate(random_state=SEED).fit(x).score(_human_features(held))
    b = QuarantineGate(random_state=SEED).fit(x).score(_human_features(held))
    assert np.array_equal(a, b)
