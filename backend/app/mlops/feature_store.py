"""Feature Store loaders and integrity verification (T-DATA-01..04, docs/17:29-32)."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from app.settings import REPO_ROOT

FEATURE_STORE_DIR = REPO_ROOT / "data" / "feature_store"

_CHUNK = 1 << 20


class FeatureStoreError(Exception):
    """Base class for every Feature Store integrity failure."""


class EmptyManifestError(FeatureStoreError):
    """The manifest lists no files."""


class ExternalPathError(FeatureStoreError):
    """A manifest entry is not a bare filename inside the feature-store directory."""


class MissingFileError(FeatureStoreError):
    """A manifest entry points to a file that does not exist."""


class IntegrityError(FeatureStoreError):
    """Byte size or SHA-256 differs from the manifest."""


@dataclass(frozen=True)
class ManifestEntry:
    name: str
    bytes: int
    sha256: str


@dataclass(frozen=True)
class Manifest:
    snapshot_id: str
    files: dict[str, ManifestEntry]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def _is_bare_filename(name: str) -> bool:
    return bool(name) and name not in {".", ".."} and not re.search(r"[/\\\x00]", name)


def _verify_entry(entry: ManifestEntry, directory: Path) -> Path:
    if not _is_bare_filename(entry.name):
        raise ExternalPathError(f"manifest entry is an external path: {entry.name!r}")
    path = directory / entry.name
    if not path.is_file():
        raise MissingFileError(f"manifest file is missing: {entry.name}")
    actual_bytes = path.stat().st_size
    if actual_bytes != entry.bytes:
        raise IntegrityError(f"{entry.name}: bytes {actual_bytes} != manifest {entry.bytes}")
    actual_hash = _sha256(path)
    if actual_hash != entry.sha256:
        raise IntegrityError(f"{entry.name}: sha256 {actual_hash} != manifest {entry.sha256}")
    return path


def load_manifest(directory: Path | None = None) -> Manifest:
    """Parse `manifest.json` and validate its shape (no file verification)."""
    directory = Path(directory or FEATURE_STORE_DIR)
    raw = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    files = raw.get("files") or {}
    if not files:
        raise EmptyManifestError("manifest lists no files")
    entries = {
        name: ManifestEntry(name=name, bytes=int(meta["bytes"]), sha256=str(meta["sha256"]))
        for name, meta in files.items()
    }
    return Manifest(snapshot_id=str(raw.get("snapshot_id", "")), files=entries)


def verify_manifest(directory: Path | None = None) -> Manifest:
    """Verify size and SHA-256 of every manifest entry; raise a typed error on failure."""
    directory = Path(directory or FEATURE_STORE_DIR)
    manifest = load_manifest(directory)
    for entry in manifest.files.values():
        _verify_entry(entry, directory)
    return manifest


def _verified_path(name: str, directory: Path | None) -> Path:
    directory = Path(directory or FEATURE_STORE_DIR)
    manifest = load_manifest(directory)
    entry = manifest.files.get(name)
    if entry is None:
        raise MissingFileError(f"{name} is not listed in the manifest")
    return _verify_entry(entry, directory)


def load_academic_seed_corpus(directory: Path | None = None) -> pd.DataFrame:
    return pd.read_parquet(_verified_path("academic_seed_corpus.parquet", directory))


def load_clickstream(directory: Path | None = None) -> pd.DataFrame:
    return pd.read_parquet(_verified_path("clickstream_es_2026_11.parquet", directory))


def load_peru_guided_catalog(directory: Path | None = None) -> dict[str, Any]:
    path = _verified_path("peru_guided_catalog.json", directory)
    return json.loads(path.read_text(encoding="utf-8"))


def count_valid_catalog_hashes(articles: list[dict[str, Any]]) -> int:
    """Number of catalog articles whose `sha256` matches the SHA-256 of their UTF-8 text."""
    return sum(hashlib.sha256(a["text"].encode("utf-8")).hexdigest() == a["sha256"] for a in articles)


# Peru / Altiplano / academic edge rule.
# docs/datasets/02_wikimedia_clickstream.md:31,38 and DATA_QUALITY_REPORT.json
# (`peru_and_academic_link_edges_found: 12209`) name the category but do not publish the
# exact filter. This is a reconstruction: an edge counts when either endpoint title
# (accent-stripped, lower-cased) contains one of these stems. On the stored snapshot it
# marks 12,425 edges (the documented count is 12,209) and covers 11,705 of the 11,707
# edges with n < 150 that the stratified pipeline preserved on top of the n >= 150 head.
_PERU_ALTIPLANO_ACADEMIC_STEMS = (
    "peru",
    "bolivia",
    "lima",
    "andes",
    "andin",
    "inca",
    "titicaca",
    "altiplano",
    "puno",
    "cusco",
    "cuzco",
    "arequipa",
    "callao",
    "cordillera",
    "quechua",
    "aymara",
    "quinua",
    "universidad",
    "inteligencia_artificial",
    "aprendizaje",
    "energia_solar",
    "machu",
)
_PERU_RX = re.compile("|".join(_PERU_ALTIPLANO_ACADEMIC_STEMS))


def _ascii_lower(title: str) -> str:
    return unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()


def peru_altiplano_academic_mask(edges: pd.DataFrame) -> pd.Series:
    """Boolean mask of Peru/Altiplano/academic edges (see rule comment above)."""
    prev = edges["prev"].map(_ascii_lower).str.contains(_PERU_RX)
    curr = edges["curr"].map(_ascii_lower).str.contains(_PERU_RX)
    return prev | curr
