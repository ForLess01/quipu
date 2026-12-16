"""Offline Feature Store build step (docs/06:207, docs/15:3.1). No network, no harvest.

Default: verify every manifest entry (size + SHA-256) and summarise the T-DATA checks into a JSON
report; the exit code is non-zero when integrity fails. `--write-manifest --out DIR` reseals the store
after an intentional change: it recomputes the entries for the files the manifest already lists and
writes `DIR/manifest.json` even when the previous manifest no longer verifies (that verification is kept
under `previous_manifest` in the report; the source directory is never modified).

    cd backend && uv run python ../ml_pipelines/build_feature_store.py --report /tmp/report.json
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

from app.mlops import datasets, feature_store  # noqa: E402
from ml_pipelines import REPO_ROOT  # noqa: E402
from ml_pipelines.common import write_json  # noqa: E402

MANIFEST = "manifest.json"
_CHUNK = 1 << 20


def _digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            sha.update(chunk)
    return sha.hexdigest()


def _data_quality(directory: Path) -> dict[str, Any]:
    corpus = feature_store.load_academic_seed_corpus(directory)
    keys = list(zip(corpus["domain"], corpus["title"].map(datasets.norm_title), strict=True))
    catalog = feature_store.load_peru_guided_catalog(directory)["articles"]
    edges = feature_store.load_clickstream(directory)
    return {
        "academic_seed_corpus": {
            "n": int(len(corpus)),
            "empty": int((corpus["word_count"] < 15).sum()),
            "duplicates": len(keys) - len(set(keys)),
            "lang_ok_pct": float(corpus["lang"].isin(["en", "es"]).mean() * 100),
            "domains": {str(k): int(v) for k, v in corpus["domain"].value_counts().sort_index().items()},
        },
        "catalog": {
            "articles": len(catalog),
            "min_words": min(a["word_count"] for a in catalog),
            "mean_links_in_catalog": sum(len(a["links_in_catalog"]) for a in catalog) / len(catalog),
            "valid_sha256": feature_store.count_valid_catalog_hashes(catalog),
        },
        "clickstream": {
            "edges": int(len(edges)),
            "nulls": int(edges.isna().sum().sum()),
            "min_n": int(edges["n"].min()),
            "peru_altiplano_academic_edges": int(feature_store.peru_altiplano_academic_mask(edges).sum()),
        },
    }


def verify_store(directory: Path | None = None) -> dict[str, Any]:
    """Verify the manifest and summarise T-DATA-01..04; never raises on integrity failure."""
    directory = Path(directory or feature_store.FEATURE_STORE_DIR)
    try:
        manifest = feature_store.verify_manifest(directory)
    except (feature_store.FeatureStoreError, OSError, ValueError, KeyError) as exc:
        return {"status": "failed", "integrity": 0.0, "error": f"{type(exc).__name__}: {exc}"}
    return {
        "status": "ok",
        "integrity": 1.0,
        "snapshot_id": manifest.snapshot_id,
        "manifest_sha256": _digest(directory / MANIFEST),
        "files": {n: {"bytes": e.bytes, "sha256": e.sha256} for n, e in sorted(manifest.files.items())},
        "data_quality": _data_quality(directory),
    }


def write_manifest(source: Path, out: Path) -> Path:
    """Recompute entries for the files `source/manifest.json` lists; write only into `out`."""
    source, out = Path(source), Path(out)
    raw = json.loads((source / MANIFEST).read_text(encoding="utf-8"))
    files = {
        name: {"bytes": (source / name).stat().st_size, "sha256": _digest(source / name)}
        for name in raw["files"]
    }
    manifest = {"snapshot_id": raw["snapshot_id"], "created_at": raw["created_at"], "files": files}
    out.mkdir(parents=True, exist_ok=True)
    target = out / MANIFEST
    target.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--feature-store", type=Path, default=REPO_ROOT / "data" / "feature_store")
    parser.add_argument("--report", type=Path, default=Path("feature_store_report.json"))
    parser.add_argument(
        "--write-manifest",
        action="store_true",
        help="reseal: recompute manifest entries into --out, even if the old manifest fails",
    )
    parser.add_argument("--out", type=Path, help="output directory for --write-manifest")
    args = parser.parse_args(argv)
    if args.write_manifest and args.out is None:
        parser.error("--write-manifest requires --out (the feature store is never overwritten)")
    report = verify_store(args.feature_store)
    if args.write_manifest:
        # Resealing is an explicit operator action after an intentional change, so it must not
        # depend on the previous manifest still verifying; that result is kept in the report.
        previous = report
        written = write_manifest(args.feature_store, args.out)
        report = {
            "status": "ok",
            "integrity": 1.0,
            "manifest_written": str(written),
            "previous_manifest": previous,
        }
    write_json(args.report, report)
    print(f"feature store {report['status']} (integrity {report['integrity']})")
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
