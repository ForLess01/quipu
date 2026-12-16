"""T-10 / S10 — `ml_pipelines/simulate_batches.py` produces `/api/telemetry/sync` payloads."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from ml_pipelines import simulate_batches as sim

from app.api.telemetry import TelemetrySyncRequest
from app.settings import REPO_ROOT

SCRIPT = REPO_ROOT / "ml_pipelines" / "simulate_batches.py"


@pytest.mark.parametrize("kind", ["clean", "poisoned"])
def test_t_api_07_simulated_batch_is_accepted_by_telemetry_model(kind: str) -> None:
    batch = sim.simulate_batch("demo", kind)
    request = TelemetrySyncRequest.model_validate(batch)
    assert 0 < len(request.events) <= 500


def test_simulated_batches_are_deterministic() -> None:
    assert sim.simulate_batch("demo", "clean") == sim.simulate_batch("demo", "clean")
    assert sim.simulate_batch("demo", "clean") != sim.simulate_batch("demo", "poisoned")


def test_poisoned_batch_repeats_events_and_clean_does_not() -> None:
    def payloads(kind: str) -> list[tuple]:
        events = sim.simulate_batch("demo", kind)["events"]
        return [(e["session_token"], e["doc_id"], e["elapsed_ms"], e["event_type"]) for e in events]

    clean, poisoned = payloads("clean"), payloads("poisoned")
    assert len(set(clean)) == len(clean)
    assert len(set(poisoned)) < len(poisoned)


@pytest.mark.parametrize("env", ["pilot", "prod"])
def test_simulation_refused_outside_demo(env: str) -> None:
    with pytest.raises(sim.SimulationForbiddenError):
        sim.simulate_batch(env, "clean")


def test_cli_writes_file_in_demo_and_refuses_prod(tmp_path: Path) -> None:
    out = tmp_path / "batch.json"
    run = lambda env: subprocess.run(  # noqa: E731
        [sys.executable, str(SCRIPT), "--env", env, "--kind", "poisoned", "--out", str(out)],
        capture_output=True,
        text=True,
        cwd=REPO_ROOT / "backend",
    )
    assert run("prod").returncode != 0
    assert not out.exists()
    assert run("demo").returncode == 0
    TelemetrySyncRequest.model_validate(json.loads(out.read_text()))
