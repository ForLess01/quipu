"""Build the per-(topic, lang, source) Snapshot Fallback files from the live connectors.

Calls each of the seven connectors once per curated topic and language through the same
connector classes and per-source rate limiters the API uses (docs/14:40, docs/12:24-60), and
writes `<out>/<topic_id>__<lang>__<source>.json`. A source that fails or returns nothing keeps
its previous snapshot file untouched and is reported as `unavailable` or `empty`.

The contact address for CrossRef `mailto=` and the Wikimedia User-Agent comes from
`QUIPU_CONTACT_EMAIL`; it is never written to the snapshots or to the report.

Usage (network access required):
  cd backend && QUIPU_CONTACT_EMAIL=... uv run python ../ml_pipelines/build_snapshots.py \\
      --out ../data/snapshots --report ../data/snapshots/SNAPSHOT_REPORT.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.connectors.base import make_client  # noqa: E402
from app.connectors.clock import SystemClock  # noqa: E402
from app.connectors.errors import SourceUnavailableError  # noqa: E402
from app.connectors.factory import build_connectors  # noqa: E402
from app.connectors.models import ALL_SOURCES  # noqa: E402
from app.connectors.snapshot import SnapshotStore  # noqa: E402
from app.connectors.topics import TOPICS  # noqa: E402

LANGUAGES = ("en", "es")
PER_CALL_TIMEOUT_S = 30.0


async def build_snapshots(
    connectors: Mapping[str, Any], out: Path, *, max_results: int = 20, timeout_s: float = PER_CALL_TIMEOUT_S
) -> dict[str, Any]:
    """Fetch every (topic, lang, source) once and write the non-empty results as snapshots."""
    store = SnapshotStore(out)
    results: list[dict[str, Any]] = []
    written = 0
    for topic_id, topic in TOPICS.items():
        for lang in LANGUAGES:
            for source in ALL_SOURCES:
                connector = connectors[source]
                try:
                    raw = await asyncio.wait_for(
                        connector.search(topic=topic, languages=[lang], max_results=max_results), timeout_s
                    )
                except (SourceUnavailableError, TimeoutError):
                    results.append(
                        {
                            "topic_id": topic_id,
                            "lang": lang,
                            "source": source,
                            "status": "unavailable",
                            "docs": 0,
                        }
                    )
                    continue
                docs = [d for d in raw if d.lang == lang and d.source == source][:max_results]
                if not docs:
                    results.append(
                        {"topic_id": topic_id, "lang": lang, "source": source, "status": "empty", "docs": 0}
                    )
                    continue
                store.save(topic_id, lang, source, docs)
                written += 1
                results.append(
                    {
                        "topic_id": topic_id,
                        "lang": lang,
                        "source": source,
                        "status": "live",
                        "docs": len(docs),
                    }
                )
    return {"max_results": max_results, "files_written": written, "results": results}


def write_report(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")


async def _run(out: Path, report_path: Path, max_results: int) -> int:
    from app.settings import Settings

    contact = Settings().contact_email
    if not contact:
        print("QUIPU_CONTACT_EMAIL is required (CrossRef mailto and Wikimedia User-Agent).", file=sys.stderr)
        return 2
    async with make_client() as client:
        report = await build_snapshots(
            build_connectors(client, SystemClock(), contact), out, max_results=max_results
        )
    write_report(report, report_path)
    print(f"files written: {report['files_written']}; report: {report_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--out", required=True, type=Path, help="snapshot directory (data/snapshots)")
    parser.add_argument("--report", required=True, type=Path, help="JSON report path")
    parser.add_argument("--max-results", type=int, default=20, help="docs per (topic, lang, source), 1-40")
    args = parser.parse_args(argv)
    if not 1 <= args.max_results <= 40:
        parser.error("--max-results must be between 1 and 40")
    return asyncio.run(_run(args.out, args.report, args.max_results))


if __name__ == "__main__":
    raise SystemExit(main())
