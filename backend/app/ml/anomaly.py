"""Isolation Forest quarantine gate over per-session features (docs/15:52,102)."""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Collection, Sequence

import numpy as np
from sklearn.ensemble import IsolationForest

FEATURE_NAMES: tuple[str, ...] = (
    "event_rate",
    "dup_ratio",
    "entropy",
    "inter_click_s",
    "off_catalog_ratio",
)
DWELL_CAP_S = 180.0
N_ESTIMATORS = 200
CONTAMINATION = 0.01


def session_features(
    items: Sequence[str],
    duration_s: float,
    catalog: Collection[str] | None = None,
) -> np.ndarray:
    """Aggregate one session into the 5 features of FEATURE_NAMES.

    - event_rate: events per second.
    - dup_ratio: share of events that repeat an already seen item.
    - entropy: Shannon entropy (bits) of the item distribution.
    - inter_click_s: mean seconds per click, capped at DWELL_CAP_S, then log1p.
    - off_catalog_ratio: share of events outside ``catalog`` (0 when no catalog given).
    """
    n = len(items)
    if n == 0:
        raise ValueError("a session needs at least one event")
    duration = max(float(duration_s), 1e-9)
    counts = Counter(items)
    entropy = -sum((c / n) * math.log2(c / n) for c in counts.values())
    dwell = min(duration / n, DWELL_CAP_S)
    off = 0 if catalog is None else sum(1 for i in items if i not in catalog)
    return np.array(
        [n / duration, 1.0 - len(counts) / n, entropy, math.log1p(dwell), off / n],
        dtype=float,
    )


class QuarantineGate:
    """IsolationForest(n_estimators=200, contamination=0.01) with a quarantine decision."""

    def __init__(self, random_state: int = 42) -> None:
        self.model = IsolationForest(
            n_estimators=N_ESTIMATORS,
            contamination=CONTAMINATION,
            random_state=random_state,
        )

    def fit(self, features: np.ndarray) -> QuarantineGate:
        self.model.fit(features)
        return self

    def score(self, features: np.ndarray) -> np.ndarray:
        """Anomaly score: higher means more anomalous."""
        return -self.model.score_samples(features)

    def is_quarantined(self, features: np.ndarray) -> np.ndarray:
        return self.model.predict(features) == -1
