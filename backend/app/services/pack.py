"""Pack planning (Q-Learning vs Greedy) and pack building with per-file SHA-256 (docs/06:162)."""

import hashlib
import json
import sqlite3
import uuid
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.api.deps import StrictModel
from app.db.registry_sqlite import SqliteRegistryRepository
from app.db.sqlite import WRITE_LOCK, transaction
from app.ml.packer import PackItem, plan_pack
from app.mlops.feature_store import FeatureStoreError, load_peru_guided_catalog
from app.services.doc_store import DocStore, ServedDoc
from app.settings import Settings

MAX_BUDGET_BYTES = 25_000_000
MAX_IDS = 200

DocId = Annotated[str, StringConstraints(min_length=1, max_length=200)]
DecisionId = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]

_write_lock = WRITE_LOCK  # single process-wide lock owned by app.db.sqlite


class NoActiveReleaseError(Exception):
    pass


class IneligibleDocsError(Exception):
    """IDs not served by this server for the given scope; deliberately carries no ID."""


class UnknownDecisionError(Exception):
    pass


class PackTooLargeError(Exception):
    pass


class PackPlanRequest(StrictModel):
    doc_ids: list[DocId] = Field(min_length=1, max_length=MAX_IDS)
    budget_bytes: int = Field(ge=1, le=MAX_BUDGET_BYTES)
    study_minutes: int = Field(ge=1, le=1440)
    pinned_ids: list[DocId] = Field(default_factory=list, max_length=MAX_IDS)
    removed_ids: list[DocId] = Field(default_factory=list, max_length=MAX_IDS)

    @model_validator(mode="after")
    def _sets_are_consistent(self) -> "PackPlanRequest":
        ids, pinned, removed = set(self.doc_ids), set(self.pinned_ids), set(self.removed_ids)
        if len(ids) != len(self.doc_ids) or len(pinned) != len(self.pinned_ids):
            raise ValueError("repeated ids")
        if len(removed) != len(self.removed_ids) or not (pinned | removed) <= ids or pinned & removed:
            raise ValueError("pins and removals must be disjoint subsets of doc_ids")
        return self


class PackDownloadRequest(StrictModel):
    decision_id: DecisionId
    doc_ids: list[DocId] = Field(min_length=1, max_length=MAX_IDS)
    include_arxiv_html: bool

    @model_validator(mode="after")
    def _unique(self) -> "PackDownloadRequest":
        if len(set(self.doc_ids)) != len(self.doc_ids):
            raise ValueError("repeated ids")
        return self


class PackSummary(BaseModel):
    doc_ids: list[str]
    bytes_used: int


class PackPlanResponse(BaseModel):
    decision_id: str
    release_id: str
    rl_pack: PackSummary
    greedy_baseline: PackSummary
    metrics_comparison: dict[str, Any]


class PackFile(BaseModel):
    doc_id: str
    title: str
    source: str
    lang: str
    content_md: str
    links: list[str]
    sha256: str
    bytes: int
    attribution_url: str


class PackDownloadResponse(BaseModel):
    pack_id: str
    manifest_sha256: str
    total_bytes: int
    files: list[PackFile]


class PackPlannerService:
    def __init__(self, db: sqlite3.Connection, store: DocStore, environment: str) -> None:
        self._db = db
        self._store = store
        self._env = environment

    def plan(self, request: PackPlanRequest) -> PackPlanResponse:
        release = SqliteRegistryRepository(self._db).get_active(self._env)
        if release is None:
            raise NoActiveReleaseError
        docs = self._store.get_all(request.doc_ids)
        if docs is None:
            raise IneligibleDocsError
        pinned = sorted(request.pinned_ids)
        pinned_bytes = sum(docs[i].bytes for i in pinned)
        if pinned_bytes > request.budget_bytes:
            raise PackTooLargeError
        removed = set(request.removed_ids)
        free = [
            PackItem(d.doc_id, d.rel_score, d.cluster_id, d.source, d.bytes)
            for d in docs.values()
            if d.doc_id not in removed and d.doc_id not in set(pinned)
        ]
        plan = plan_pack(free, request.budget_bytes - pinned_bytes)
        rl_ids = [*pinned, *plan.rl_pack_ids]
        greedy_ids = [*pinned, *plan.greedy_pack_ids]
        comparison = dict(plan.comparison)

        decision_id = uuid.uuid4().hex
        with _write_lock, transaction(self._db):
            self._db.execute(
                "INSERT INTO decisions (decision_id, environment, client_version, release_id,"
                " catalog_version, mode, budget_bytes, essential_doc_ids, recommended_doc_ids, strategy)"
                " VALUES (?, ?, ?, ?, ?, 'topic_search', ?, ?, ?, 'q_learning')",
                (
                    decision_id,
                    self._env,
                    "unknown",
                    release.release_id,
                    release.catalog_version,
                    request.budget_bytes,
                    json.dumps(pinned),
                    json.dumps(plan.rl_pack_ids),
                ),
            )
        self._store.remember_decision(decision_id, request.doc_ids)
        return PackPlanResponse(
            decision_id=decision_id,
            release_id=release.release_id,
            rl_pack=PackSummary(doc_ids=rl_ids, bytes_used=pinned_bytes + comparison["bytes_used"]["rl"]),
            greedy_baseline=PackSummary(
                doc_ids=greedy_ids, bytes_used=pinned_bytes + comparison["bytes_used"]["greedy"]
            ),
            metrics_comparison={
                k: comparison[k]
                for k in ("rl_utility", "greedy_utility", "topics_cov", "sources_cov", "bytes_saved")
            },
        )


class PackBuilderService:
    def __init__(self, db: sqlite3.Connection, store: DocStore, settings: Settings) -> None:
        self._db = db
        self._store = store
        self._env = settings.env
        self._settings = settings

    def _guided_files(self, ids: list[str], release_id: str, version: str) -> list[PackFile]:
        # Resolve only the authorized subset, never publish catalog entries to the search planner.
        release = SqliteRegistryRepository(self._db).get_active(self._env)
        if (
            release is None
            or release.release_id != release_id
            or release.catalog_version != version
            or self._settings.catalog_version != version
        ):
            raise UnknownDecisionError
        try:
            data = load_peru_guided_catalog(self._settings.data_dir / "feature_store")
        except FeatureStoreError:
            raise IneligibleDocsError from None
        if data["catalog_version"] != version:
            raise UnknownDecisionError
        catalog = {a["id"]: a for a in data["articles"]}
        files = []
        for doc_id in ids:
            article = catalog.get(doc_id)
            if not article or article["source"] != "Wikipedia_EN":
                raise IneligibleDocsError
            file = _pack_file(
                doc_id=doc_id,
                title=article["title"],
                source="wikipedia",
                lang="en",
                content_md=article["text"],
                links=[link for link in article["links_in_catalog"] if link in catalog],
                attribution_url=article["url"],
            )
            if file.sha256 != article["sha256"] or file.bytes != article["bytes"]:
                raise IneligibleDocsError
            files.append(file)
        return files

    def build(self, request: PackDownloadRequest) -> PackDownloadResponse:
        row = self._db.execute(
            "SELECT budget_bytes, essential_doc_ids, recommended_doc_ids, mode, release_id, catalog_version"
            " FROM decisions"
            " WHERE environment = ? AND decision_id = ?",
            (self._env, request.decision_id),
        ).fetchone()
        if row is None:
            raise UnknownDecisionError
        budget, essential_json, recommended_json, mode, release_id, version = row
        essentials = set(json.loads(essential_json))
        recommended = set(json.loads(recommended_json))
        eligible = essentials | recommended
        if mode == "topic_search":
            eligible |= self._store.decision_candidates(request.decision_id)
        if not set(request.doc_ids) <= eligible:
            raise IneligibleDocsError
        final_ids = sorted(set(request.doc_ids) | essentials)
        if mode == "guided_route":
            files = self._guided_files(final_ids, release_id, version)
        else:
            docs = self._store.get_all(final_ids)
            if docs is None:
                raise IneligibleDocsError
            files = [_to_file(docs[i]) for i in final_ids]
        total = sum(f.bytes for f in files)
        if total > min(budget, MAX_BUDGET_BYTES):
            raise PackTooLargeError
        manifest = json.dumps(
            [{"doc_id": f.doc_id, "sha256": f.sha256, "bytes": f.bytes} for f in files],
            separators=(",", ":"),
            sort_keys=True,
        )
        manifest_sha = hashlib.sha256(manifest.encode("utf-8")).hexdigest()
        pack_id = uuid.uuid4().hex
        with _write_lock, transaction(self._db):
            self._db.execute(
                "INSERT INTO packs (pack_id, decision_id, environment, final_doc_ids, manual_pins,"
                " manual_removals, total_bytes, manifest_sha256) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    pack_id,
                    request.decision_id,
                    self._env,
                    json.dumps(final_ids),
                    json.dumps(sorted(set(final_ids) - recommended - essentials)),
                    json.dumps(sorted(recommended - set(final_ids))),
                    total,
                    manifest_sha,
                ),
            )
        return PackDownloadResponse(
            pack_id=pack_id, manifest_sha256=manifest_sha, total_bytes=total, files=files
        )


def _to_file(doc: ServedDoc) -> PackFile:
    return _pack_file(
        doc_id=doc.doc_id,
        title=doc.title,
        source=doc.source,
        lang=doc.lang,
        content_md=doc.content_md,
        links=list(doc.links),
        attribution_url=doc.attribution_url,
    )


def _pack_file(*, content_md: str, **metadata: Any) -> PackFile:
    encoded = content_md.encode("utf-8")
    return PackFile(
        **metadata,
        content_md=content_md,
        sha256=hashlib.sha256(encoded).hexdigest(),
        bytes=len(encoded),
    )
