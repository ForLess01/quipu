"""Continuous-training governance: simulate a batch, quarantine, compare, gate (docs/15:50-70).

The batch is a deterministic simulation (fixed seeds, no network, no stored user data). The
Isolation Forest is fitted on clean reference human sessions and scores the batch; the
champion/challenger comparison uses `app.mlops.stats`; `evaluate_gate` decides. The result is
registered as a candidate and gated, but never activated: the automatic ceiling is
`PROPOSE_PILOT` (docs/15:68) and activation is an audited, human-driven registry action.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from sklearn.metrics import roc_auc_score

from app.db.sqlite import DatabaseConnection, transaction
from app.ml.anomaly import DWELL_CAP_S, QuarantineGate, session_features
from app.mlops.gate import GateDecision, GateInputs, duplicate_fraction, evaluate_gate
from app.mlops.registry import ReleaseRegistry
from app.mlops.stats import compare_models
from app.services.telemetry import DB_WRITE_LOCK

Mode = Literal["clean_batch", "poisoned_batch"]

SEEDS: dict[str, int] = {"clean_batch": 20261215, "poisoned_batch": 20261216}
CATALOG = [f"doc-{i:03d}" for i in range(120)]
N_REFERENCE, N_HELDOUT, N_ATTACKS = 300, 200, 40
N_BATCH = 900
POISON_SHARE = 0.40
CHAMPION_HIT_RATE = 0.60
CHALLENGER_HIT_RATE = {"clean_batch": 0.64, "poisoned_batch": 0.52}
BYTES_WASTE_DELTA_PP = {"clean_batch": -0.5, "poisoned_batch": 2.5}
ACTOR = "admin"
ROUND = 6


class SimulatedBatchForbiddenError(Exception):
    """CT batches here are simulated; docs/06:134 admits synthetic/poisoned batches only in `demo`,
    never as evidence for `pilot` or `prod`."""


def _human(rng: np.random.Generator) -> tuple[list[str], float]:
    n = int(rng.integers(4, 21))
    pages = [str(p) for p in rng.choice(CATALOG, size=n, replace=False)]
    dwell = float(np.clip(rng.lognormal(mean=2.6, sigma=0.5, size=n), 2.0, DWELL_CAP_S).sum())
    return pages, dwell


def _bot(rng: np.random.Generator, index: int) -> tuple[list[str], float]:
    n = int(rng.integers(6, 25))
    pool = [str(p) for p in rng.choice(CATALOG, size=int(rng.integers(2, 6)), replace=False)]
    pages = [str(rng.choice(pool)) for _ in range(n)]
    for i in range(n):
        if rng.random() < 0.2:
            pages[i] = f"__off_catalog_{index}_{i}"
    return pages, float(rng.uniform(0.05, 0.79)) * n


def _features(sessions: list[tuple[list[str], float]]) -> np.ndarray:
    catalog = set(CATALOG)
    return np.array([session_features(pages, duration, catalog=catalog) for pages, duration in sessions])


@dataclass(frozen=True)
class CTResult:
    batch_summary: dict[str, Any]
    iforest_report: dict[str, Any]
    champion_vs_challenger: dict[str, Any]
    gate_decision: dict[str, Any]
    new_release_id: str


def _r(value: float) -> float:
    return round(float(value), ROUND)


class CTGovernanceService:
    def __init__(
        self,
        conn: DatabaseConnection,
        registry: ReleaseRegistry,
        environment: str,
        catalog_version: str,
    ) -> None:
        self._conn = conn
        self._registry = registry
        self._env = environment
        self._catalog_version = catalog_version

    def run(self, mode: Mode) -> CTResult:
        if self._env != "demo":
            raise SimulatedBatchForbiddenError(mode)
        rng = np.random.default_rng(SEEDS[mode])

        # Detector: fit on clean reference humans, evaluate on held-out humans + attacks.
        gate = QuarantineGate(random_state=42).fit(_features([_human(rng) for _ in range(N_REFERENCE)]))
        held = _features([_human(rng) for _ in range(N_HELDOUT)])
        attacks = _features([_bot(rng, i) for i in range(N_ATTACKS)])
        scores = np.concatenate([gate.score(held), gate.score(attacks)])
        labels = np.concatenate([np.zeros(len(held)), np.ones(len(attacks))])
        roc_auc = float(roc_auc_score(labels, scores))
        recall = float(np.mean(gate.is_quarantined(attacks)))
        fp_rate = float(np.mean(gate.is_quarantined(held)))

        # Batch: sessions are scored; flagged or repeated entries count once as contaminated.
        n_bots = int(round(N_BATCH * POISON_SHARE)) if mode == "poisoned_batch" else 0
        batch = [_bot(rng, i) for i in range(n_bots)] + [_human(rng) for _ in range(N_BATCH - n_bots)]
        flagged = gate.is_quarantined(_features(batch))
        keys = [tuple(pages) for pages, _ in batch]
        seen: set[tuple[str, ...]] = set()
        contaminated = 0
        for key, is_flagged in zip(keys, flagged, strict=True):
            repeated = key in seen
            seen.add(key)
            contaminated += int(bool(is_flagged) or repeated)
        contaminated_fraction = contaminated / len(batch)
        n_valid = len(batch) - contaminated

        # Champion vs challenger on the same valid decisions (coupled draws => paired outcomes).
        u = rng.random(n_valid)
        champion = (u < CHAMPION_HIT_RATE).astype(float)
        challenger = (u < CHALLENGER_HIT_RATE[mode]).astype(float)
        stats = compare_models(champion, challenger)

        decision = evaluate_gate(
            GateInputs(
                integrity=1.0,
                evidence_complete=True,
                n_received=len(batch),
                contaminated_fraction=contaminated_fraction,
                roc_auc=roc_auc,
                attack_recall=recall,
                human_fp_rate=fp_rate,
                n_samples=float(stats.n),
                worst_quartile_delta_pp=stats.worst_quartile_delta_pp,
                bytes_waste_delta_pp=BYTES_WASTE_DELTA_PP[mode],
                delta_top5_pp=stats.delta_top5_pp,
                bootstrap_ci95_lo_pp=stats.bootstrap_ci95_lo_pp,
                mcnemar_p=stats.mcnemar_p,
            )
        )

        batch_summary = {
            "mode": mode,
            "environment": self._env,
            "n_received": len(batch),
            "n_quarantined_or_duplicate": contaminated,
            "n_valid_decisions": n_valid,
            "seed": SEEDS[mode],
        }
        iforest_report = {
            "n_estimators": gate.model.n_estimators,
            "contamination": gate.model.contamination,
            "dwell_cap_s": DWELL_CAP_S,
            "roc_auc": _r(roc_auc),
            "attack_recall": _r(recall),
            "human_fp_rate": _r(fp_rate),
            "contaminated_fraction": _r(contaminated_fraction),
            "duplicate_fraction": _r(duplicate_fraction(keys)),
            "n_quarantined": int(flagged.sum()),
        }
        comparison = {
            "n": stats.n,
            "champion_top5": _r(champion.mean()),
            "challenger_top5": _r(challenger.mean()),
            "delta_top5_pp": _r(stats.delta_top5_pp),
            "bootstrap_ci95_lo_pp": _r(stats.bootstrap_ci95_lo_pp),
            "bootstrap_ci95_hi_pp": _r(stats.bootstrap_ci95_hi_pp),
            "mcnemar_p": _r(stats.mcnemar_p),
            "worst_quartile_delta_pp": _r(stats.worst_quartile_delta_pp),
            "bytes_waste_delta_pp": BYTES_WASTE_DELTA_PP[mode],
        }
        evidence = hashlib.sha256(
            json.dumps([batch_summary, iforest_report, comparison], sort_keys=True).encode()
        ).hexdigest()

        release_id = self._register(mode, evidence, iforest_report, comparison, decision)
        return CTResult(
            batch_summary=batch_summary,
            iforest_report=iforest_report,
            champion_vs_challenger=comparison,
            gate_decision={
                "verdict": decision.verdict.value,
                "rule": decision.rule,
                "reason": decision.reason,
                "promoted": decision.promoted,
            },
            new_release_id=release_id,
        )

    def _register(
        self,
        mode: Mode,
        evidence: str,
        iforest_report: dict[str, Any],
        comparison: dict[str, Any],
        decision: GateDecision,
    ) -> str:
        with DB_WRITE_LOCK, transaction(self._conn):
            active = self._conn.execute(
                "SELECT release_id FROM model_releases WHERE environment = ? AND status = 'active'",
                (self._env,),
            ).fetchone()
            n = self._conn.execute(
                "SELECT COUNT(*) FROM model_releases WHERE environment = ?", (self._env,)
            ).fetchone()[0]
            release_id = f"ct-{n + 1:04d}"
            while self._conn.execute(
                "SELECT 1 FROM model_releases WHERE environment = ? AND release_id = ?",
                (self._env, release_id),
            ).fetchone():
                n += 1
                release_id = f"ct-{n + 1:04d}"
            self._registry.register_candidate(
                environment=self._env,
                release_id=release_id,
                catalog_version=self._catalog_version,
                feature_store_sha=evidence,
                artifact_sha256=hashlib.sha256(f"{release_id}:{evidence}".encode()).hexdigest(),
                min_client_version="1.0.0",
                hyperparameters={"mode": mode, "seed": SEEDS[mode]},
                metrics={"iforest": iforest_report, "champion_vs_challenger": comparison},
                parent_release_id=active[0] if active else None,
            )
            self._registry.apply_gate(self._env, release_id, decision, actor=ACTOR)
            self._conn.execute(
                "INSERT INTO admin_audit_log "
                "(environment, actor, action, to_release_id, reason, evidence_sha256) "
                "VALUES (?, ?, 'trigger_ct', ?, ?, ?)",
                (
                    self._env,
                    ACTOR,
                    release_id,
                    f"{mode}: {decision.verdict.value} ({decision.reason})",
                    evidence,
                ),
            )
        return release_id
