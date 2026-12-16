"""Ordered first-match gate, docs/17:118-129 (T-ML-07..09 + one test per rule)."""

import dataclasses
import math

import pytest

from app.mlops.gate import GateDecision, GateInputs, Verdict, duplicate_fraction, evaluate_gate


def eligible(**overrides: object) -> GateInputs:
    """A candidate that clears all 8 rules; overrides break individual rules."""
    base = GateInputs(
        integrity=1.0,
        evidence_complete=True,
        n_received=1000,
        contaminated_fraction=0.0,
        roc_auc=0.99,
        attack_recall=0.97,
        human_fp_rate=0.01,
        n_samples=1000,
        worst_quartile_delta_pp=0.5,
        bytes_waste_delta_pp=0.0,
        delta_top5_pp=2.0,
        bootstrap_ci95_lo_pp=0.4,
        mcnemar_p=0.01,
    )
    return dataclasses.replace(base, **overrides)  # type: ignore[arg-type]


def test_eligible_candidate_proposes_pilot_never_promote() -> None:
    decision = evaluate_gate(eligible())
    assert decision.verdict is Verdict.PROPOSE_PILOT
    assert decision.rule == 8
    assert decision.promoted is False
    assert "PROMOTE" not in {v.value for v in Verdict}


def test_rule1_integrity_below_100_percent_blocks() -> None:
    decision = evaluate_gate(eligible(integrity=0.999))
    assert (decision.verdict, decision.rule) == (Verdict.BLOCK, 1)


def test_rule1_incomplete_evidence_blocks_even_when_later_rules_fail() -> None:
    decision = evaluate_gate(eligible(evidence_complete=False, n_samples=10))
    assert (decision.verdict, decision.rule) == (Verdict.BLOCK, 1)


def test_rule2_contaminated_fraction_boundary() -> None:
    assert evaluate_gate(eligible(contaminated_fraction=0.25)).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(contaminated_fraction=0.2500001))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 2)


@pytest.mark.parametrize(
    ("field", "ok", "bad"),
    [
        ("roc_auc", 0.98, 0.9799999),
        ("attack_recall", 0.95, 0.9499999),
        ("human_fp_rate", 0.02, 0.0200001),
    ],
)
def test_rule2_quarantine_metric_boundaries(field: str, ok: float, bad: float) -> None:
    assert evaluate_gate(eligible(**{field: ok})).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(**{field: bad}))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 2)


def test_rule3_n_below_500_waits_with_machine_reason() -> None:
    assert evaluate_gate(eligible(n_samples=500)).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(n_samples=499))
    assert (decision.verdict, decision.rule) == (Verdict.WAIT, 3)
    assert decision.reason == "insufficient_samples"


def test_rule4_worst_quartile_regression_rejects() -> None:
    assert evaluate_gate(eligible(worst_quartile_delta_pp=-2.0)).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(worst_quartile_delta_pp=-2.0000001))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 4)


def test_rule5_bytes_waste_regression_rejects() -> None:
    assert evaluate_gate(eligible(bytes_waste_delta_pp=1.0)).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(bytes_waste_delta_pp=1.0000001))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 5)


def test_rule6_negative_global_delta_rejects() -> None:
    decision = evaluate_gate(eligible(delta_top5_pp=-0.0001))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 6)


def test_rule7_delta_exactly_one_point_passes_first_clause() -> None:
    assert evaluate_gate(eligible(delta_top5_pp=1.0)).verdict is Verdict.PROPOSE_PILOT
    decision = evaluate_gate(eligible(delta_top5_pp=0.9999999))
    assert (decision.verdict, decision.rule) == (Verdict.WAIT, 7)


def test_rule7_ci_lower_bound_must_be_strictly_positive() -> None:
    decision = evaluate_gate(eligible(bootstrap_ci95_lo_pp=0.0))
    assert (decision.verdict, decision.rule) == (Verdict.WAIT, 7)
    assert evaluate_gate(eligible(bootstrap_ci95_lo_pp=1e-9)).verdict is Verdict.PROPOSE_PILOT


def test_rule7_mcnemar_p_must_be_strictly_below_005() -> None:
    decision = evaluate_gate(eligible(mcnemar_p=0.05))
    assert (decision.verdict, decision.rule) == (Verdict.WAIT, 7)
    assert evaluate_gate(eligible(mcnemar_p=0.0499999)).verdict is Verdict.PROPOSE_PILOT


def test_rule8_all_boundaries_together_propose_pilot() -> None:
    boundary = eligible(
        contaminated_fraction=0.25,
        roc_auc=0.98,
        attack_recall=0.95,
        human_fp_rate=0.02,
        n_samples=500,
        worst_quartile_delta_pp=-2.0,
        bytes_waste_delta_pp=1.0,
        delta_top5_pp=1.0,
        bootstrap_ci95_lo_pp=1e-12,
        mcnemar_p=0.0499999999,
    )
    decision = evaluate_gate(boundary)
    assert decision.verdict is Verdict.PROPOSE_PILOT
    assert decision.promoted is False


def test_first_match_order_with_simultaneous_failures() -> None:
    worst = eligible(
        contaminated_fraction=0.9,
        n_samples=10,
        worst_quartile_delta_pp=-9.0,
        bytes_waste_delta_pp=9.0,
        delta_top5_pp=-3.0,
        mcnemar_p=0.9,
    )
    assert evaluate_gate(worst).rule == 2
    assert evaluate_gate(dataclasses.replace(worst, contaminated_fraction=0.0)).rule == 3
    assert evaluate_gate(dataclasses.replace(worst, contaminated_fraction=0.0, n_samples=900)).rule == 4


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf, None])
@pytest.mark.parametrize(
    ("field", "rule", "verdict"),
    [
        ("integrity", 1, Verdict.BLOCK),
        ("contaminated_fraction", 2, Verdict.REJECT),
        ("roc_auc", 2, Verdict.REJECT),
        ("attack_recall", 2, Verdict.REJECT),
        ("human_fp_rate", 2, Verdict.REJECT),
        ("n_samples", 3, Verdict.WAIT),
        ("worst_quartile_delta_pp", 4, Verdict.REJECT),
        ("bytes_waste_delta_pp", 5, Verdict.REJECT),
        ("delta_top5_pp", 6, Verdict.REJECT),
        ("bootstrap_ci95_lo_pp", 7, Verdict.WAIT),
        ("mcnemar_p", 7, Verdict.WAIT),
    ],
)
def test_missing_or_non_finite_values_never_pass_a_rule(
    field: str, rule: int, verdict: Verdict, bad: float | None
) -> None:
    decision = evaluate_gate(eligible(**{field: bad}))
    assert (decision.verdict, decision.rule) == (verdict, rule)
    assert decision.verdict is not Verdict.PROPOSE_PILOT


def test_empty_valid_batch_waits() -> None:
    empty = eligible(
        n_received=0,
        n_samples=0,
        contaminated_fraction=None,
        roc_auc=None,
        attack_recall=None,
        human_fp_rate=None,
        worst_quartile_delta_pp=None,
        bytes_waste_delta_pp=None,
        delta_top5_pp=None,
        bootstrap_ci95_lo_pp=None,
        mcnemar_p=None,
    )
    decision = evaluate_gate(empty)
    assert decision.verdict is Verdict.WAIT
    assert decision.reason == "empty_batch"


def test_t_ml_07_insufficient_batch_of_250_waits_without_promotion() -> None:
    decision = evaluate_gate(eligible(n_received=250, n_samples=250))
    assert decision.verdict is Verdict.WAIT
    assert decision.verdict.value == "WAIT"
    assert decision.promoted is False
    assert decision.reason == "insufficient_samples"


def test_t_ml_08_twentyfold_copies_are_rejected_for_contamination() -> None:
    batch = [f"decision-{i}" for i in range(50)] * 20
    fraction = duplicate_fraction(batch)
    assert fraction == pytest.approx(19 / 20)
    decision = evaluate_gate(eligible(n_received=len(batch), contaminated_fraction=fraction))
    assert (decision.verdict, decision.rule) == (Verdict.REJECT, 2)
    assert decision.reason == "contaminated_batch"
    assert decision.promoted is False


def test_duplicate_fraction_of_empty_batch_is_zero() -> None:
    assert duplicate_fraction([]) == 0.0


def test_t_ml_09_boundary_values_propose_pilot_without_promoting() -> None:
    decision = evaluate_gate(eligible(delta_top5_pp=1.0, n_samples=500, mcnemar_p=0.0499))
    assert isinstance(decision, GateDecision)
    assert decision.verdict is Verdict.PROPOSE_PILOT
    assert decision.promoted is False
