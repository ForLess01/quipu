"""T-10 / S10 — `ml_pipelines/train_candidate.py`: annex CT protocol on Wikispeedia (docs/15:50-70)."""

import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from ml_pipelines import train_candidate as tc

from app.settings import REPO_ROOT

SCRIPT = REPO_ROOT / "ml_pipelines" / "train_candidate.py"


@pytest.fixture(scope="module")
def runs(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for kind in ("clean", "poisoned"):
        base = tmp_path_factory.mktemp(kind)
        report = tc.run(
            batch_type=kind, db_path=base / "quipu.sqlite3", env="demo", artifacts_dir=base / "artifacts"
        )
        out[kind] = {"report": report, "base": base}
    return out


def _rows(base: Path, sql: str) -> list[tuple]:
    conn = sqlite3.connect(base / "quipu.sqlite3")
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_t_ml_07_clean_batch_reproduces_annex_counts_and_waits(runs: dict) -> None:
    report = runs["clean"]["report"]
    cmp = report["champion_vs_challenger"]
    assert (cmp["n"], cmp["champion_top5_hits"], cmp["challenger_top5_hits"]) == (7549, 4854, 4921)
    assert (cmp["wins"], cmp["losses"]) == (166, 99)
    assert round(cmp["delta_top5_pp"], 2) == 0.89
    assert report["gate"]["verdict"] == "WAIT"
    assert report["gate"]["rule"] == 7
    assert report["gate"]["promoted"] is False


def test_t_ml_08_poisoned_batch_is_rejected_by_quarantine(runs: dict) -> None:
    report = runs["poisoned"]["report"]
    assert report["gate"]["verdict"] == "REJECT"
    assert report["gate"]["rule"] == 2
    assert report["quarantine"]["contaminated_fraction"] == pytest.approx(19 / 20)
    cmp = report["champion_vs_challenger"]
    assert cmp["challenger_top5_hits"] < cmp["champion_top5_hits"]


def test_report_carries_every_gate_input_and_statistics(runs: dict) -> None:
    report = runs["clean"]["report"]
    cmp = report["champion_vs_challenger"]
    assert cmp["bootstrap_resamples"] == 2000
    assert len(cmp["temporal_quartile_deltas_pp"]) == 4
    for key in ("bootstrap_ci95_lo_pp", "bootstrap_ci95_hi_pp", "mcnemar_p", "worst_quartile_delta_pp"):
        assert isinstance(cmp[key], float)
    iso = report["isolation_forest"]
    assert {"roc_auc", "attack_recall", "human_fp_rate", "n_estimators", "contamination"} <= iso.keys()
    assert report["integrity"]["integrity"] == 1.0
    assert report["gate"]["inputs"]["evidence_complete"] is True
    assert report["gate"]["inputs"]["integrity"] == 1.0


def test_candidate_registered_and_champion_left_active(runs: dict) -> None:
    for kind, verdict, status in (("clean", "WAIT", "waiting"), ("poisoned", "REJECT", "rejected")):
        report, base = runs[kind]["report"], runs[kind]["base"]
        champion, candidate = report["champion_release_id"], report["release_id"]
        rows = dict(
            (r[0], r[1:])
            for r in _rows(base, "SELECT release_id, status, gate_decision, environment FROM model_releases")
        )
        assert rows[champion][0] == "active"
        assert rows[candidate][:2] == (status, verdict)
        assert {r[0] for r in _rows(base, "SELECT environment FROM model_releases")} == {"demo"}
        assert report["champion_bootstrapped"] is True
        parent = _rows(base, f"SELECT parent_release_id FROM model_releases WHERE release_id = '{candidate}'")
        assert parent == [(champion,)]
        actives = _rows(base, "SELECT COUNT(*) FROM model_releases WHERE status = 'active'")
        assert actives == [(1,)]


def test_artifacts_are_saved_with_sha256_in_report(runs: dict) -> None:
    for kind in ("clean", "poisoned"):
        report, base = runs[kind]["report"], runs[kind]["base"]
        release_dir = base / "artifacts" / "releases" / report["release_id"]
        names = {"route_model.joblib", "isolation_forest.joblib", "q_policy_config.json", "report.json"}
        assert names == {p.name for p in release_dir.iterdir()}
        for name in names - {"report.json"}:
            digest = hashlib.sha256((release_dir / name).read_bytes()).hexdigest()
            assert report["artifacts"][name] == digest
        on_disk = json.loads((release_dir / "report.json").read_text())
        assert on_disk["artifacts"] == report["artifacts"]
        assert on_disk["gate"]["verdict"] == report["gate"]["verdict"]


def test_q_policy_config_has_documented_hyperparameters(runs: dict) -> None:
    report, base = runs["clean"]["report"], runs["clean"]["base"]
    path = base / "artifacts" / "releases" / report["release_id"] / "q_policy_config.json"
    q = json.loads(path.read_text())
    assert (q["alpha"], q["gamma"], q["episodes"]) == (0.2, 0.9, 700)
    assert (q["w_rel"], q["w_topic"], q["w_source"]) == (1.0, 0.8, 0.6)


def test_second_candidate_reuses_existing_active_champion(runs: dict, tmp_path: Path) -> None:
    base = runs["clean"]["base"]
    report = tc.run(
        batch_type="poisoned",
        db_path=base / "quipu.sqlite3",
        env="demo",
        artifacts_dir=tmp_path / "artifacts",
    )
    assert report["champion_bootstrapped"] is False
    assert report["champion_release_id"] == runs["clean"]["report"]["champion_release_id"]


@pytest.mark.parametrize("env", ["pilot", "prod"])
def test_poisoned_batch_outside_demo_is_refused_without_writes(env: str, tmp_path: Path) -> None:
    db, artifacts = tmp_path / "q.sqlite3", tmp_path / "artifacts"
    with pytest.raises(tc.SyntheticBatchForbiddenError):
        tc.run(batch_type="poisoned", db_path=db, env=env, artifacts_dir=artifacts)
    assert not db.exists()
    assert not artifacts.exists()


def test_cli_refuses_poisoned_in_prod_with_non_zero_exit_and_no_writes(tmp_path: Path) -> None:
    db, artifacts = tmp_path / "q.sqlite3", tmp_path / "artifacts"
    done = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--batch-type",
            "poisoned",
            "--db",
            str(db),
            "--env",
            "prod",
            "--artifacts",
            str(artifacts),
        ],  # fmt: skip
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )
    assert done.returncode != 0
    assert not db.exists() and not artifacts.exists()


def test_clean_batch_in_pilot_never_activates(tmp_path: Path) -> None:
    report = tc.run(
        batch_type="clean", db_path=tmp_path / "q.sqlite3", env="pilot", artifacts_dir=tmp_path / "a"
    )
    conn = sqlite3.connect(tmp_path / "q.sqlite3")
    try:
        status = conn.execute(
            "SELECT status FROM model_releases WHERE release_id = ?", (report["release_id"],)
        ).fetchone()
    finally:
        conn.close()
    assert status != ("active",)
    assert report["gate"]["verdict"] in {"WAIT", "BLOCK", "REJECT", "PROPOSE_PILOT"}


def test_annex_kmeans_is_deterministic_and_uses_k_clusters() -> None:
    import numpy as np

    from app.ml.annex_kmeans import annex_kmeans

    rng = np.random.default_rng(0)
    X = (rng.random((60, 16)) > 0.8).astype(float)
    a, b = annex_kmeans(X, 5), annex_kmeans(X, 5)
    assert list(a) == list(b)
    assert set(a) <= set(range(5))
