"""Minimal reader for the Wikispeedia ``paths_finished.tsv`` file (test support only)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.settings import REPO_ROOT

PATHS_FINISHED = REPO_ROOT / "data" / "raw" / "wikispeedia" / "paths_finished.tsv"


@dataclass(frozen=True)
class HumanSession:
    session_id: str
    duration_s: float
    pages: tuple[str, ...]


def read_finished_sessions(path: Path = PATHS_FINISHED) -> list[HumanSession]:
    """Read finished paths: skip ``#`` comments and the space-separated header line.

    Data rows are tab-separated: ip, timestamp, durationInSec, path, rating.
    Back-clicks (``<``) are kept as page tokens like any other click.
    """
    sessions: list[HumanSession] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line or line.startswith("#") or line.startswith("hashedIpAddress"):
                continue
            parts = line.split("\t")
            if len(parts) != 5:
                continue
            ip, ts, dur, route, _rating = parts
            pages = tuple(route.split(";"))
            sessions.append(HumanSession(f"{ip}:{ts}", float(dur), pages))
    return sessions
