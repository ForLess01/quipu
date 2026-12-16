"""T-10 / S10 — `ml_pipelines/build_feature_store.py` (offline verify + manifest rewrite)."""

import json
import subprocess
import sys
from pathlib import Path

from ml_pipelines import build_feature_store as bfs

from app.settings import REPO_ROOT

FEATURE_STORE = REPO_ROOT / "data" / "feature_store"
SCRIPT = REPO_ROOT / "ml_pipelines" / "build_feature_store.py"


def test_t_data_01_pipeline_verifies_committed_manifest() -> None:
    report = bfs.verify_store(FEATURE_STORE)
    assert report["integrity"] == 1.0
    assert report["status"] == "ok"
    assert sorted(report["files"]) == sorted(
        json.loads((FEATURE_STORE / "manifest.json").read_text())["files"]
    )
    assert report["data_quality"]["catalog"]["articles"] == 15
    assert report["data_quality"]["academic_seed_corpus"]["n"] >= 100


def test_t_data_01_pipeline_flags_one_byte_change(store_copy: Path) -> None:
    target = store_copy / "peru_guided_catalog.json"
    raw = bytearray(target.read_bytes())
    raw[10] ^= 0x01
    target.write_bytes(bytes(raw))
    report = bfs.verify_store(store_copy)
    assert report["integrity"] == 0.0
    assert report["status"] == "failed"
    assert "peru_guided_catalog.json" in report["error"]


def test_t_data_01_write_manifest_reproduces_committed_bytes(tmp_path: Path) -> None:
    out = tmp_path / "out"
    bfs.write_manifest(FEATURE_STORE, out)
    assert (out / "manifest.json").read_bytes() == (FEATURE_STORE / "manifest.json").read_bytes()


def test_t_data_01_write_manifest_never_touches_source(store_copy: Path, tmp_path: Path) -> None:
    before = (store_copy / "manifest.json").read_bytes()
    bfs.write_manifest(store_copy, tmp_path / "out")
    assert (store_copy / "manifest.json").read_bytes() == before


def test_t_data_01_cli_verify_writes_report_and_exit_zero(tmp_path: Path) -> None:
    report_path = tmp_path / "report.json"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--feature-store", str(FEATURE_STORE), "--report", str(report_path)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )
    assert done.returncode == 0, done.stderr
    assert json.loads(report_path.read_text())["integrity"] == 1.0


def test_t_data_01_cli_exits_non_zero_on_corruption(store_copy: Path, tmp_path: Path) -> None:
    (store_copy / "peru_guided_catalog.json").write_bytes(b"{}")
    report_path = tmp_path / "report.json"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--feature-store", str(store_copy), "--report", str(report_path)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )
    assert done.returncode != 0
    assert json.loads(report_path.read_text())["status"] == "failed"


def test_t_data_01_cli_write_manifest_requires_out(tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--write-manifest", "--report", str(tmp_path / "r.json")],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )
    assert done.returncode != 0
    assert not (tmp_path / "r.json").exists()


def test_t_data_01_cli_write_manifest_reseals_an_intentional_change(store_copy: Path, tmp_path: Path) -> None:
    """Regenerating the manifest is needed exactly when the old one no longer verifies."""
    changed = store_copy / "peru_guided_catalog.json"
    changed.write_bytes(changed.read_bytes() + b"\n")
    out, report_path = tmp_path / "out", tmp_path / "report.json"
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--feature-store", str(store_copy), "--write-manifest",
         "--out", str(out), "--report", str(report_path)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )  # fmt: skip
    assert done.returncode == 0, done.stdout + done.stderr
    report = json.loads(report_path.read_text())
    assert report["previous_manifest"]["status"] == "failed"
    entry = json.loads((out / "manifest.json").read_text())["files"]["peru_guided_catalog.json"]
    assert entry["bytes"] == changed.stat().st_size
    assert entry["sha256"] == bfs._digest(changed)
