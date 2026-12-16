"""Prepare or explicitly register a train-only first guided-route champion.

Run from backend with ``uv run python ../ml_pipelines/bootstrap_champion.py``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]

from app.db.postgres import connect_postgres  # noqa: E402
from app.db.registry_sqlite import SqlRegistryRepository  # noqa: E402
from app.ml.route import RouteModel  # noqa: E402
from app.mlops.registry import ReleaseRegistry  # noqa: E402
from app.mlops.route_artifact import encode_route_model, load_route_model  # noqa: E402
from app.settings import Settings  # noqa: E402
from ml_pipelines import ct_protocol as ct  # noqa: E402
from ml_pipelines.build_feature_store import verify_store  # noqa: E402
from ml_pipelines.common import write_json  # noqa: E402


def _verified_store() -> tuple[str, str]:
    store = ROOT / "data" / "feature_store"
    integrity = verify_store(store)
    if integrity.get("status") != "ok":
        raise ValueError("Feature Store verification failed")
    catalog = json.loads((store / "peru_guided_catalog.json").read_text(encoding="utf-8"))
    return integrity["manifest_sha256"], catalog["catalog_version"]


def _artifact_path(release_id: str, artifacts_dir: Path) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", release_id):
        raise ValueError("Invalid release identifier")
    return artifacts_dir / release_id / "route_model.json"


def prepare(release_id: str, artifacts_dir: Path, settings: Settings) -> tuple[Path, dict[str, Any]]:
    target = _artifact_path(release_id, artifacts_dir)
    manifest_sha, catalog_version = _verified_store()
    if catalog_version != settings.catalog_version:
        raise ValueError("Bootstrap catalog does not match the deployed configuration")
    data = ct.load_route_data()
    model = RouteModel.fit(data.split.train, data.graph, data.group)
    hits = ct.top_k_hit_vector(model, data.split.test, data.graph)
    blob = encode_route_model(model, data.group)
    digest = hashlib.sha256(blob).hexdigest()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise ValueError("A different artifact already exists for this release ID")
    target.write_bytes(blob)
    # Re-open and validate the exact file before it can be registered.
    load_route_model(target, expected_sha256=digest, graph=data.graph)
    metadata = {
        "release_id": release_id,
        "environment": settings.env,
        "app_version": settings.app_version,
        "catalog_version": catalog_version,
        "feature_store_sha": manifest_sha,
        "artifact_sha256": digest,
        "metrics": {"route_top5_hits": int(hits.sum()), "n_test": len(hits)},
        "hyperparameters": {"training_rows": len(data.split.train), "beta_local": 0.0},
    }
    write_json(target.with_name("metadata.json"), metadata)
    return target, metadata


def register(release_id: str, artifacts_dir: Path, settings: Settings) -> None:
    """Register the exact prebuilt artifact, never silently rebuild it on the operator's machine."""
    if settings.database_url is None:
        raise ValueError("--register requires QUIPU_DATABASE_URL")
    path = _artifact_path(release_id, artifacts_dir)
    meta = json.loads(path.with_name("metadata.json").read_text(encoding="utf-8"))
    manifest_sha, catalog_version = _verified_store()
    expected = {
        "release_id": release_id,
        "environment": settings.env,
        "app_version": settings.app_version,
        "catalog_version": settings.catalog_version,
        "feature_store_sha": manifest_sha,
    }
    if catalog_version != settings.catalog_version or any(
        meta[key] != value for key, value in expected.items()
    ):
        raise ValueError("Prepared artifact does not match the active deployment configuration")
    data = ct.load_route_data()
    model = load_route_model(path, expected_sha256=meta["artifact_sha256"], graph=data.graph)
    hits = ct.top_k_hit_vector(model, data.split.test, data.graph)
    if meta["metrics"] != {"route_top5_hits": int(hits.sum()), "n_test": len(hits)}:
        raise ValueError("Prepared artifact does not match its evaluation evidence")
    conn = connect_postgres(settings.database_url.get_secret_value())
    try:
        repo = SqlRegistryRepository(conn)
        registry = ReleaseRegistry(repo)
        with conn.transaction():
            active = repo.get_active(settings.env)
            if active is not None:
                if (
                    active.release_id != release_id
                    or active.artifact_sha256 != meta["artifact_sha256"]
                    or active.feature_store_sha != manifest_sha
                    or active.catalog_version != catalog_version
                ):
                    raise ValueError("Environment already has a different active release")
                return
            registry.register_candidate(
                environment=settings.env, release_id=release_id, catalog_version=catalog_version,
                feature_store_sha=manifest_sha, artifact_sha256=meta["artifact_sha256"],
                min_client_version=settings.app_version,
                hyperparameters=meta["hyperparameters"], metrics=meta["metrics"],
            )
            registry.bootstrap_active(
                settings.env, release_id, actor="operator-bootstrap",
                reason="first train-only route champion",
            )
    finally:
        conn.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release-id", default="bootstrap-route-v1")
    parser.add_argument("--artifacts", type=Path, default=ROOT / "artifacts")
    parser.add_argument("--register", action="store_true")
    args = parser.parse_args()
    settings = Settings()
    if args.register:
        register(args.release_id, args.artifacts, settings)
        print(f"Active release: {args.release_id}")
    else:
        path, meta = prepare(args.release_id, args.artifacts, settings)
        print(json.dumps({"artifact": str(path), **meta}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
