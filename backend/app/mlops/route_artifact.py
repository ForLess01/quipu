"""Deterministic JSON serialization for fitted guided-route models."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from app.ml.route import RouteModel


def encode_route_model(model: RouteModel, group: Mapping[str, int]) -> bytes:
    """Encode fitted counts as canonical JSON; tuple keys become JSON arrays."""
    payload: dict[str, Any] = {
        "counts": {
            name: [
                [list(key) if isinstance(key, tuple) else key, int(value)]
                for key, value in sorted(counter.items(), key=lambda item: repr(item[0]))
            ]
            for name, counter in model.counts().items()
        },
        "group": dict(sorted(group.items())),
        "beta_local": model.beta_local,
    }
    return (json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def route_artifact_sha256(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def load_route_model(
    path: Path, *, expected_sha256: str, graph: Mapping[str, set[str]]
) -> RouteModel:
    """Validate artifact digest and shape, then bind counts to the current graph."""
    blob = path.read_bytes()
    if route_artifact_sha256(blob) != expected_sha256:
        raise ValueError("route artifact SHA-256 mismatch")
    try:
        data = json.loads(blob)
        counts = {
            name: Counter(
                {
                    tuple(key) if isinstance(key, list) else key: int(value)
                    for key, value in entries
                }
            )
            for name, entries in data["counts"].items()
        }
        if set(counts) != {"h", "p", "m", "c", "f", "cl"}:
            raise ValueError
        group = {str(key): int(value) for key, value in data["group"].items()}
        beta = float(data["beta_local"])
        if beta != 0.0:
            raise ValueError
        return RouteModel(graph, group, counts, beta, None)
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("invalid route artifact") from exc
