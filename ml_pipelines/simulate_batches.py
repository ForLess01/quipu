"""Deterministic synthetic telemetry batches for `POST /api/telemetry/sync` (demo only, docs/06:134).

    cd backend && uv run python ../ml_pipelines/simulate_batches.py \\
        --env demo --kind poisoned --out batch.json

`clean`: human-paced sessions, every event unique. `poisoned`: a share of the events are bot-like
bursts (sub-second `elapsed_ms` steps, one document repeated) and replayed copies of earlier events.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(_ROOT), str(_ROOT / "backend")]

import numpy as np  # noqa: E402

import ml_pipelines  # noqa: E402,F401  (puts backend/ on sys.path)

CONSENT_VERSION = "2026.12"
SEEDS = {"clean": 20261215, "poisoned": 20261216}
CATALOG = [f"wikipedia:Peru_{i:03d}" for i in range(40)]
N_HUMAN_SESSIONS = 40
N_BOT_SESSIONS = 20
EVENT_TYPES = ("open_attempt", "pending_add", "pack_verified", "sync_retry")
ORIGINS = ("article_link", "suggested_list", "search_local", "pending_queue")
OUTCOMES = ("opened_local", "opened_network", "missing_offline", "integrity_error")
MAX_EVENTS = 500


class SimulationForbiddenError(Exception):
    """Synthetic/poisoned batches are admitted only in `demo` (docs/06:134)."""


def _event(token: str, seq: int, elapsed: int, doc: str, rng: np.random.Generator) -> dict[str, Any]:
    return {
        "event_id": f"{token}-e{seq}",
        "decision_id": f"{token}-d1",
        "session_token": token,
        "local_seq": seq,
        "elapsed_ms": elapsed,
        "event_type": EVENT_TYPES[int(rng.integers(0, len(EVENT_TYPES)))],
        "doc_id": doc,
        "interaction_origin": ORIGINS[int(rng.integers(0, len(ORIGINS)))],
        "is_online": bool(rng.random() < 0.5),
        "outcome": OUTCOMES[int(rng.integers(0, 2))],
    }


def _human(rng: np.random.Generator, index: int) -> list[dict[str, Any]]:
    token, elapsed, events = f"sim-human-{index:03d}", 0, []
    docs = [str(d) for d in rng.choice(CATALOG, size=int(rng.integers(3, 7)), replace=False)]
    for seq, doc in enumerate(docs, start=1):
        elapsed += int(rng.integers(4_000, 60_000))
        events.append(_event(token, seq, elapsed, doc, rng))
    return events


def _bot(rng: np.random.Generator, index: int) -> list[dict[str, Any]]:
    token, elapsed, events = f"sim-bot-{index:03d}", 0, []
    doc = str(rng.choice(CATALOG))
    for seq in range(1, int(rng.integers(8, 14)) + 1):
        elapsed += int(rng.integers(50, 700))
        events.append(_event(token, seq, elapsed, doc, rng))
    return events


def simulate_batch(env: str, kind: str) -> dict[str, Any]:
    """Request body accepted by `TelemetrySyncRequest`; byte-identical for the same arguments."""
    if env != "demo":
        raise SimulationForbiddenError(f"synthetic batches are only allowed in demo, not {env!r}")
    if kind not in SEEDS:
        raise ValueError(f"unknown batch kind: {kind!r}")
    rng = np.random.default_rng(SEEDS[kind])
    events: list[dict[str, Any]] = []
    for i in range(N_HUMAN_SESSIONS):
        events.extend(_human(rng, i))
    if kind == "poisoned":
        for i in range(N_BOT_SESSIONS):
            events.extend(_bot(rng, i))
        # Replays of earlier events under fresh event ids: same session, sequence, time and document.
        for n, original in enumerate(list(events[:60])):
            events.append({**original, "event_id": f"{original['event_id']}-replay{n}"})
    return {"consent_version": CONSENT_VERSION, "events": events[:MAX_EVENTS]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--env", required=True, choices=["demo", "pilot", "prod"])
    parser.add_argument("--kind", required=True, choices=sorted(SEEDS))
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        batch = simulate_batch(args.env, args.kind)
    except SimulationForbiddenError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(batch, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(batch['events'])} events to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
