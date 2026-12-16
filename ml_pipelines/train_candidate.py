"""Candidate training + Champion-Challenger gate (docs/15:50-70, docs/17:118-129, annex 345-379).

    cd backend && uv run python ../ml_pipelines/train_candidate.py \\
        --batch-type clean --db var/quipu.sqlite3 --env demo --artifacts ../artifacts

Champion = route model fitted on `train`; challenger = `train + val` (clean) or `train + 20 x val`
(poisoned, contaminated fraction 19/20). Per-test-step top-5 hits feed the paired bootstrap (2,000),
exact McNemar and 4 temporal quartiles; `evaluate_gate` decides. The candidate is registered in the
SQLite registry of `--env` and gated, never activated (automatic ceiling `PROPOSE_PILOT`). Poisoned
(synthetic) batches are only admitted in `demo` (docs/06:134); otherwise the run exits non-zero
without writing anything.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(_ROOT), str(_ROOT / "backend")]


import ml_pipelines  # noqa: E402,F401  (puts backend/ on sys.path)
from app.db.registry_sqlite import SqliteRegistryRepository  # noqa: E402
from app.db.sqlite import connect  # noqa: E402
from app.ml.route import RouteModel  # noqa: E402
from app.mlops import datasets, feature_store  # noqa: E402
from app.mlops.gate import GateInputs, Verdict, duplicate_fraction, evaluate_gate  # noqa: E402
from app.mlops.registry import ENVIRONMENTS, ReleaseRegistry  # noqa: E402
from app.mlops.stats import N_RESAMPLES, compare_models, temporal_quartile_deltas  # noqa: E402
from ml_pipelines import ct_protocol as ct  # noqa: E402
from ml_pipelines.build_feature_store import verify_store  # noqa: E402
from ml_pipelines.common import sha256_file, write_json  # noqa: E402

ACTOR = "ct-pipeline"
MIN_CLIENT_VERSION = "1.0.0"
BATCH_TYPES = ("clean", "poisoned")
# Route suggestions do not change which bytes a pack stores, and the annex protocol measures no
# storage waste (docs/07:25). The gate input is therefore recorded as an explicit zero with its basis.
BYTES_WASTE_DELTA_PP = 0.0
BYTES_WASTE_BASIS = "not measured by the annex route protocol; route suggestions do not change pack bytes"


class SyntheticBatchForbiddenError(Exception):
    """Poisoned batches are synthetic: admitted only in `demo` (docs/06:134)."""


class ReleaseExistsError(Exception):
    """Candidate release (or its artifact directory) already exists; releases are immutable."""


def _digest_of(artifacts: dict[str, str]) -> str:
    lines = "\n".join(f"{name}:{sha}" for name, sha in sorted(artifacts.items()))
    return hashlib.sha256(lines.encode()).hexdigest()


def run(
    *,
    batch_type: str,
    db_path: Path,
    env: str,
    artifacts_dir: Path,
    feature_store_dir: Path | None = None,
    raw_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute one CT run and return the full report (also saved as `report.json`)."""
    if batch_type not in BATCH_TYPES:
        raise ValueError(f"unknown batch type: {batch_type!r}")
    if env not in ENVIRONMENTS:
        raise ValueError(f"unknown environment: {env!r}")
    if batch_type == "poisoned" and env != "demo":
        raise SyntheticBatchForbiddenError("poisoned (synthetic) batches are only admitted in demo")
    db_path, artifacts_dir = Path(db_path), Path(artifacts_dir)
    store_dir = Path(feature_store_dir or feature_store.FEATURE_STORE_DIR)

    # 1. Evidence: integrity of the Feature Store, route data, detector.
    integrity = verify_store(store_dir)
    try:
        manifest_sha = sha256_file(store_dir / "manifest.json")
        catalog_version = json.loads((store_dir / "peru_guided_catalog.json").read_text())["catalog_version"]
    except (OSError, ValueError, KeyError):
        manifest_sha, catalog_version = "unverified", "unknown"
    data = ct.load_route_data(raw_dir)
    paths = datasets.load_wikispeedia_paths(
        Path(raw_dir) / "wikispeedia" / "paths_finished.tsv" if raw_dir else None
    )
    iso = ct.evaluate_isolation_forest(paths)

    # 2. Champion vs challenger on the same temporal test steps.
    test = data.split.test
    champion = RouteModel.fit(data.split.train, data.graph, data.group)
    challenger = RouteModel.fit(ct.challenger_steps(data.split, batch_type), data.graph, data.group)
    champion_hits = ct.top_k_hit_vector(champion, test, data.graph)
    challenger_hits = ct.top_k_hit_vector(challenger, test, data.graph)
    stats = compare_models(champion_hits, challenger_hits)
    wins, losses = ct.count_wins_losses(champion_hits, challenger_hits)
    quartiles = [d * 100.0 for d in temporal_quartile_deltas(champion_hits, challenger_hits)]

    entries = ct.batch_entries(data.split, batch_type)
    duplicates = duplicate_fraction(entries)
    gate_inputs = GateInputs(
        integrity=float(integrity["integrity"]),
        evidence_complete=integrity["status"] == "ok",
        n_received=len(entries),
        contaminated_fraction=duplicates,
        roc_auc=iso.metrics["roc_auc"],
        attack_recall=iso.metrics["attack_recall"],
        human_fp_rate=iso.metrics["human_fp_rate"],
        n_samples=float(stats.n),
        worst_quartile_delta_pp=stats.worst_quartile_delta_pp,
        bytes_waste_delta_pp=BYTES_WASTE_DELTA_PP,
        delta_top5_pp=stats.delta_top5_pp,
        bootstrap_ci95_lo_pp=stats.bootstrap_ci95_lo_pp,
        mcnemar_p=stats.mcnemar_p,
    )
    decision = evaluate_gate(gate_inputs)

    comparison = {
        "n": stats.n,
        "champion_top5_hits": int(champion_hits.sum()),
        "challenger_top5_hits": int(challenger_hits.sum()),
        "wins": wins,
        "losses": losses,
        "delta_top5_pp": stats.delta_top5_pp,
        "bootstrap_ci95_lo_pp": stats.bootstrap_ci95_lo_pp,
        "bootstrap_ci95_hi_pp": stats.bootstrap_ci95_hi_pp,
        "bootstrap_resamples": N_RESAMPLES,
        "mcnemar_p": stats.mcnemar_p,
        "worst_quartile_delta_pp": stats.worst_quartile_delta_pp,
        "temporal_quartile_deltas_pp": quartiles,
        "bytes_waste_delta_pp": BYTES_WASTE_DELTA_PP,
        "bytes_waste_basis": BYTES_WASTE_BASIS,
        "split": [len(data.split.train), len(data.split.val), len(data.split.test)],
        "challenger_training_rows": len(ct.challenger_steps(data.split, batch_type)),
    }
    quarantine = {
        "n_received": len(entries),
        "duplicate_fraction": duplicates,
        "contaminated_fraction": duplicates,
        "basis": "entries repeating an earlier batch entry; the annex batch rows carry no session durations",
    }
    hyperparameters = {
        "batch_type": batch_type,
        "kmeans_wikispeedia_k": ct.K_CLUSTERS,
        "clustering": "annex_kmeans",
        "isolation_forest": {
            "n_estimators": iso.metrics["n_estimators"],
            "contamination": iso.metrics["contamination"],
            "dwell_cap_s": iso.metrics["dwell_cap_s"],
            "dwell_transform": "log1p",
        },
        "q_learning": ct.q_policy_config(),
    }

    # 3. Artifact bytes and identifiers (nothing written yet).
    champion_blob = ct.joblib_bytes(ct.fitted_counts(champion, data.group))
    short = manifest_sha[:8]
    champion_id = f"ct-champion-{short}"
    challenger_state = ct.fitted_counts(challenger, data.group)
    blobs = {
        "route_model.joblib": ct.joblib_bytes(challenger_state),
        "isolation_forest.joblib": ct.joblib_bytes(iso.gate.model),
        "q_policy_config.json": (json.dumps(ct.q_policy_config(), indent=2, sort_keys=True) + "\n").encode(),
    }
    artifacts = {name: hashlib.sha256(blob).hexdigest() for name, blob in blobs.items()}
    evidence = hashlib.sha256(
        json.dumps([comparison, iso.metrics, quarantine, batch_type], sort_keys=True).encode()
    ).hexdigest()
    release_id = f"ct-{batch_type}-{evidence[:8]}"
    release_dir = artifacts_dir / "releases" / release_id
    if release_dir.exists():
        raise ReleaseExistsError(f"artifact directory already exists: {release_dir}")

    conn = connect(db_path)
    registry = ReleaseRegistry(SqliteRegistryRepository(conn))
    repo = SqliteRegistryRepository(conn)
    if repo.get_release(env, release_id) is not None:
        raise ReleaseExistsError(f"release already exists: {env}/{release_id}")

    # 4. Registry: bootstrap a champion when the environment has none, then register + gate.
    active = repo.get_active(env)
    bootstrapped = active is None
    if bootstrapped:
        registry.register_candidate(
            environment=env,
            release_id=champion_id,
            catalog_version=catalog_version,
            feature_store_sha=manifest_sha,
            artifact_sha256=hashlib.sha256(champion_blob).hexdigest(),
            min_client_version=MIN_CLIENT_VERSION,
            hyperparameters={**hyperparameters, "batch_type": "train_only"},
            metrics={"route_top5_hits": comparison["champion_top5_hits"], "n_test": stats.n},
        )
        registry.bootstrap_active(
            env, champion_id, actor=ACTOR, reason="bootstrap champion: route model fitted on train"
        )
        champion_release = champion_id
    else:
        champion_release = active.release_id

    report = {
        "release_id": release_id,
        "batch_type": batch_type,
        "environment": env,
        "champion_release_id": champion_release,
        "champion_bootstrapped": bootstrapped,
        "feature_store_sha": manifest_sha,
        "integrity": integrity,
        "champion_vs_challenger": comparison,
        "isolation_forest": iso.metrics,
        "quarantine": quarantine,
        "hyperparameters": hyperparameters,
        "clustering_note": "annex K-Means port (sklearn KMeans yields 4,918 hits / 166 wins / 102 losses)",
        "gate": {
            "verdict": decision.verdict.value,
            "rule": decision.rule,
            "reason": decision.reason,
            "promoted": decision.promoted,
            "inputs": {k: v for k, v in gate_inputs.__dict__.items()},
        },
        "artifacts": artifacts,
    }

    registry.register_candidate(
        environment=env,
        release_id=release_id,
        catalog_version=catalog_version,
        feature_store_sha=manifest_sha,
        artifact_sha256=_digest_of(artifacts),
        min_client_version=MIN_CLIENT_VERSION,
        hyperparameters=hyperparameters,
        metrics={
            "champion_vs_challenger": comparison,
            "isolation_forest": iso.metrics,
            "quarantine": quarantine,
        },
        parent_release_id=champion_release,
    )
    registry.apply_gate(env, release_id, decision, actor=ACTOR)

    release_dir.mkdir(parents=True)
    for name, blob in blobs.items():
        (release_dir / name).write_bytes(blob)
    if bootstrapped:
        champion_dir = artifacts_dir / "releases" / champion_id
        champion_dir.mkdir(parents=True, exist_ok=True)
        (champion_dir / "route_model.joblib").write_bytes(champion_blob)
    write_json(release_dir / "report.json", report)
    conn.close()
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--batch-type", required=True, choices=BATCH_TYPES)
    parser.add_argument("--db", required=True, type=Path, help="SQLite registry file")
    parser.add_argument("--env", required=True, choices=ENVIRONMENTS)
    parser.add_argument("--artifacts", required=True, type=Path, help="root of artifacts/releases/")
    parser.add_argument("--report", type=Path, help="also copy report.json here (CI artifact)")
    args = parser.parse_args(argv)
    try:
        report = run(batch_type=args.batch_type, db_path=args.db, env=args.env, artifacts_dir=args.artifacts)
    except SyntheticBatchForbiddenError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    except (ReleaseExistsError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.report:
        write_json(args.report, report)
    gate = report["gate"]
    print(f"{report['release_id']}: {gate['verdict']} (rule {gate['rule']}: {gate['reason']})")
    return 1 if gate["verdict"] == Verdict.BLOCK.value else 0


if __name__ == "__main__":
    raise SystemExit(main())
