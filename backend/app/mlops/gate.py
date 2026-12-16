"""Champion-Challenger decision gate (docs/17:118-129).

Ordered first-match evaluation of the 8 filters. Values are evaluated without
rounding; a missing or non-finite value never credits a filter, so that filter's
verdict fires. Differences are in percentage points (1.0 == one point); rates,
AUC and p-values are in [0, 1]. The automatic ceiling is `PROPOSE_PILOT`
(docs/15:68): `PROMOTE` is only reachable through an audited registry action.
"""

from __future__ import annotations

import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from enum import StrEnum


class Verdict(StrEnum):
    BLOCK = "BLOCK"
    WAIT = "WAIT"
    REJECT = "REJECT"
    PROPOSE_PILOT = "PROPOSE_PILOT"


MIN_SAMPLES = 500
MAX_CONTAMINATED_FRACTION = 0.25
MIN_ROC_AUC = 0.98
MIN_ATTACK_RECALL = 0.95
MAX_HUMAN_FP_RATE = 0.02
MIN_WORST_QUARTILE_DELTA_PP = -2.0
MAX_BYTES_WASTE_DELTA_PP = 1.0
MIN_DELTA_TOP5_PP = 1.0
MAX_MCNEMAR_P = 0.05


@dataclass(frozen=True)
class GateInputs:
    integrity: float | None = None  # 1.0 == 100% of artifacts/CI/schema checks valid
    evidence_complete: bool = False
    n_received: int | None = None  # entries received, before quarantine/dedup
    contaminated_fraction: float | None = None
    roc_auc: float | None = None
    attack_recall: float | None = None
    human_fp_rate: float | None = None
    n_samples: float | None = None  # valid new decisions after filtering
    worst_quartile_delta_pp: float | None = None
    bytes_waste_delta_pp: float | None = None
    delta_top5_pp: float | None = None
    bootstrap_ci95_lo_pp: float | None = None
    mcnemar_p: float | None = None


@dataclass(frozen=True)
class GateDecision:
    verdict: Verdict
    rule: int
    reason: str

    @property
    def promoted(self) -> bool:
        """The gate never promotes on its own (ceiling `PROPOSE_PILOT`)."""
        return False


def _finite(value: float | None) -> bool:
    return value is not None and math.isfinite(value)


def duplicate_fraction(entries: Sequence[Hashable]) -> float:
    """Fraction of received entries that repeat an earlier one (20x copies -> 19/20)."""
    if not entries:
        return 0.0
    return (len(entries) - len(set(entries))) / len(entries)


def evaluate_gate(inputs: GateInputs) -> GateDecision:
    i = inputs

    # 1. Integrity / incomplete evidence.
    if not i.evidence_complete or not _finite(i.integrity) or i.integrity < 1.0:  # type: ignore[operator]
        return GateDecision(Verdict.BLOCK, 1, "integrity_or_evidence_invalid")

    # 2. Quarantine. An empty batch has no observable contamination.
    empty = i.n_received == 0
    if empty:
        quarantine = (
            (i.roc_auc, lambda v: v >= MIN_ROC_AUC),
            (i.attack_recall, lambda v: v >= MIN_ATTACK_RECALL),
            (i.human_fp_rate, lambda v: v <= MAX_HUMAN_FP_RATE),
        )
        for value, ok in quarantine:
            if value is not None and not (_finite(value) and ok(value)):
                return GateDecision(Verdict.REJECT, 2, "quarantine_metrics_failed")
    else:
        fraction = i.contaminated_fraction
        if not _finite(fraction) or fraction > MAX_CONTAMINATED_FRACTION:  # type: ignore[operator]
            return GateDecision(Verdict.REJECT, 2, "contaminated_batch")
        if not (
            _finite(i.roc_auc)
            and i.roc_auc >= MIN_ROC_AUC  # type: ignore[operator]
            and _finite(i.attack_recall)
            and i.attack_recall >= MIN_ATTACK_RECALL  # type: ignore[operator]
            and _finite(i.human_fp_rate)
            and i.human_fp_rate <= MAX_HUMAN_FP_RATE  # type: ignore[operator]
        ):
            return GateDecision(Verdict.REJECT, 2, "quarantine_metrics_failed")

    # 3. Sample size.
    if empty:
        return GateDecision(Verdict.WAIT, 3, "empty_batch")
    if not _finite(i.n_samples) or i.n_samples < MIN_SAMPLES:  # type: ignore[operator]
        return GateDecision(Verdict.WAIT, 3, "insufficient_samples")

    # 4. Worst temporal quartile.
    w = i.worst_quartile_delta_pp
    if not _finite(w) or w < MIN_WORST_QUARTILE_DELTA_PP:  # type: ignore[operator]
        return GateDecision(Verdict.REJECT, 4, "segment_regression")

    # 5. Offline storage waste.
    b = i.bytes_waste_delta_pp
    if not _finite(b) or b > MAX_BYTES_WASTE_DELTA_PP:  # type: ignore[operator]
        return GateDecision(Verdict.REJECT, 5, "bytes_waste_regression")

    # 6. Global Top-5 regression.
    d = i.delta_top5_pp
    if not _finite(d) or d < 0:  # type: ignore[operator]
        return GateDecision(Verdict.REJECT, 6, "top5_regression")

    # 7. Minimum statistical evidence and practical gain.
    if (
        d < MIN_DELTA_TOP5_PP  # type: ignore[operator]
        or not _finite(i.bootstrap_ci95_lo_pp)
        or i.bootstrap_ci95_lo_pp <= 0  # type: ignore[operator]
        or not _finite(i.mcnemar_p)
        or i.mcnemar_p >= MAX_MCNEMAR_P  # type: ignore[operator]
    ):
        return GateDecision(Verdict.WAIT, 7, "insufficient_evidence")

    # 8. All filters passed.
    return GateDecision(Verdict.PROPOSE_PILOT, 8, "all_filters_passed")
