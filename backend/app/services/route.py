"""Guided-route suggestions over the curated Peru catalog (docs/06:148, docs/15:38-42)."""

import hashlib
import json
import re
import threading
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.db.registry_sqlite import SqlRegistryRepository
from app.db.sqlite import DatabaseConnection, transaction
from app.ml.route import (
    RouteModel,
    build_graph,
    category_matrix,
    cluster_articles,
    parse_paths,
    temporal_split,
)
from app.mlops.datasets import (
    load_wikispeedia_categories,
    load_wikispeedia_links,
    load_wikispeedia_paths,
)
from app.mlops.feature_store import load_peru_guided_catalog
from app.mlops.route_artifact import load_route_model

_build_lock = threading.Lock()


class NoActiveReleaseError(Exception):
    pass


class InvalidRouteError(Exception):
    """Start/goal outside the curated catalog, start == goal, or no candidate links."""


@dataclass(frozen=True)
class Suggestion:
    id: str
    reason: str
    score_norm: float
    bytes: int


@dataclass(frozen=True)
class RouteModelBundle:
    model: RouteModel
    graph: dict[str, set[str]]
    catalog: dict[str, dict[str, Any]]


@lru_cache(maxsize=2)
def load_published_route_bundle(
    data_dir: Path, release_id: str, artifact_sha: str, feature_store_sha: str
) -> RouteModelBundle:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", release_id):
        raise ValueError("Invalid route release ID")
    store = data_dir / "feature_store"
    if hashlib.sha256((store / "manifest.json").read_bytes()).hexdigest() != feature_store_sha:
        raise ValueError("Route release references a different Feature Store")
    catalog = {a["id"]: a for a in load_peru_guided_catalog(store)["articles"]}
    wiki_links = data_dir / "raw" / "wikispeedia" / "links.tsv"
    graph = build_graph(load_wikispeedia_links(wiki_links).itertuples(index=False, name=None))
    artifact = store / "route_releases" / release_id / "route_model.json"
    model = load_route_model(artifact, expected_sha256=artifact_sha, graph=graph)
    return RouteModelBundle(model, graph, catalog)


@lru_cache(maxsize=2)
def load_route_bundle(raw_dir: Path | None = None, feature_store_dir: Path | None = None) -> RouteModelBundle:
    """Fit once per process on every valid historical path (train + val + test of the annex split)."""
    with _build_lock:
        wiki = raw_dir / "wikispeedia" if raw_dir else None
        graph = build_graph(
            load_wikispeedia_links(wiki / "links.tsv" if wiki else None).itertuples(index=False, name=None)
        )
        paths = load_wikispeedia_paths(wiki / "paths_finished.tsv" if wiki else None)
        split = temporal_split(parse_paths(zip(paths["ts"], paths["path"], strict=True)), graph)
        categories = load_wikispeedia_categories(wiki / "categories.tsv" if wiki else None)
        articles, X = category_matrix(categories.itertuples(index=False, name=None))
        model = RouteModel.fit(
            [*split.train, *split.val, *split.test], graph, cluster_articles(articles, X, k=20)
        )
        catalog = {a["id"]: a for a in load_peru_guided_catalog(feature_store_dir)["articles"]}
        return RouteModelBundle(model, graph, catalog)


class RouteService:
    def __init__(
        self, db: DatabaseConnection, env: str, catalog_version: str, bundle: RouteModelBundle,
        *, bound_release_id: str | None = None,
    ):
        self._db = db
        self._env = env
        self._catalog_version = catalog_version
        self._bundle = bundle
        self._bound_release_id = bound_release_id

    def suggest(self, start: str, goal: str, k: int) -> dict[str, Any]:
        catalog, graph, model = self._bundle.catalog, self._bundle.graph, self._bundle.model
        if start not in catalog or goal not in catalog or start == goal:
            raise InvalidRouteError
        repo = SqlRegistryRepository(self._db)
        release = repo.get_active(self._env)
        if release is None or (
            self._bound_release_id is not None and release.release_id != self._bound_release_id
        ):
            raise NoActiveReleaseError
        candidates = [v for v in graph.get(start, ()) if v in catalog]
        ranked = model.rank(start, goal, candidates)[:k]
        if not ranked:
            raise InvalidRouteError
        scores = [model.score(start, goal, v) for v in ranked]
        top = scores[0] if scores[0] > 0 else 1.0
        suggestions = []
        for v, score in zip(ranked, scores, strict=True):
            terms = model.explain(start, goal, v)
            suggestions.append(
                Suggestion(
                    id=v,
                    reason=max(terms, key=lambda name: (terms[name], name)),
                    score_norm=min(1.0, max(0.0, score / top)),
                    bytes=int(catalog[v]["bytes"]),
                )
            )
        essentials = [start, goal]
        budget = sum(int(catalog[x]["bytes"]) for x in essentials) + sum(s.bytes for s in suggestions)
        decision_id = uuid.uuid4().hex
        with transaction(self._db):
            if self._bound_release_id is not None and repo.get_active(self._env) != release:
                raise NoActiveReleaseError
            self._db.execute(
                "INSERT INTO decisions (decision_id, environment, client_version, release_id,"
                " catalog_version, mode, budget_bytes, essential_doc_ids, recommended_doc_ids, strategy)"
                " VALUES (?, ?, 'unknown', ?, ?, 'guided_route', ?, ?, ?, 'wikispeedia_hybrid')",
                (
                    decision_id,
                    self._env,
                    release.release_id,
                    self._catalog_version,
                    budget,
                    json.dumps(essentials),
                    json.dumps([s.id for s in suggestions]),
                ),
            )
        return {
            "decision_id": decision_id,
            "release_id": release.release_id,
            "essentials": essentials,
            "suggestions": suggestions,
        }
