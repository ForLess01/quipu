"""Loaders and cleanliness detectors for the raw benchmark datasets (T-DATA-02, -05, -06)."""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from app.settings import REPO_ROOT

RAW_DIR = REPO_ROOT / "data" / "raw"
WIKISPEEDIA_COLUMNS = ["ip", "ts", "dur", "path", "rating"]
SCIFACT_REPAIRS_PATH = Path(__file__).with_name("scifact_repairs.json")


class DatasetRepairError(ValueError):
    """The audited repair overlay does not match the corpus it is applied to."""


def norm_title(title: str) -> str:
    """NFKD, strip accents, casefold, drop punctuation, collapse whitespace."""
    decomposed = unicodedata.normalize("NFKD", title)
    no_marks = "".join(c for c in decomposed if not unicodedata.combining(c))
    folded = no_marks.casefold()
    no_punct = "".join(" " if unicodedata.category(c)[0] in "PSZC" else c for c in folded)
    return " ".join(no_punct.split())


# Mojibake: UTF-8 bytes decoded as Latin-1/cp1252 ("Ã©", "Ã±", "â€™", "Â ") or U+FFFD.
_MOJIBAKE_RX = re.compile("Ã[\u0080-¿]|â€|Â[ -¿]|ï¿½|�")
_REFUSAL_RX = re.compile("please provide", re.IGNORECASE)


def has_mojibake(text: str) -> bool:
    return bool(_MOJIBAKE_RX.search(text))


def contains_refusal(text: str) -> bool:
    """LLM refusal/hallucination marker (`"please provide"`, case-insensitive)."""
    return bool(_REFUSAL_RX.search(text))


def load_wikispeedia_paths(path: Path | None = None) -> pd.DataFrame:
    """Load `paths_finished.tsv`.

    The header line is space-separated while the rows are tab-separated, so it is
    skipped and replaced by `["ip","ts","dur","path","rating"]`. `#` comment lines
    are skipped. Every column stays a string.
    """
    path = Path(path or RAW_DIR / "wikispeedia" / "paths_finished.tsv")
    rows: list[list[str]] = []
    header_seen = False
    with path.open(encoding="utf-8", newline="") as fh:
        for line in fh:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#"):
                continue
            if not header_seen:
                header_seen = True
                continue
            rows.append(line.split("\t"))
    return pd.DataFrame(rows, columns=WIKISPEEDIA_COLUMNS)


def load_wikispeedia_categories(path: Path | None = None) -> pd.DataFrame:
    """Load `categories.tsv` as `["article", "category"]` (header and `#` lines skipped)."""
    path = Path(path or RAW_DIR / "wikispeedia" / "categories.tsv")
    return pd.read_csv(
        path, sep="\t", comment="#", skiprows=1, header=None,
        names=["article", "category"], dtype=str, quoting=3,
    )  # fmt: skip


def load_wikispeedia_links(path: Path | None = None) -> pd.DataFrame:
    path = Path(path or RAW_DIR / "wikispeedia" / "links.tsv")
    return pd.read_csv(
        path, sep="\t", comment="#", skiprows=1, header=None,
        names=["source", "destination"], dtype=str, quoting=3,
    )  # fmt: skip


def valid_path_mask(paths: pd.DataFrame, links: pd.DataFrame | None = None) -> pd.Series:
    """Valid path: at least 3 nodes and a first transition that exists in `links.tsv`.

    Reproduces `valid_first_edge_paths = 50490` of DATA_QUALITY_REPORT.json
    (docs/datasets/01_wikispeedia.md:30).
    """
    links = load_wikispeedia_links() if links is None else links
    edges = set(zip(links["source"], links["destination"], strict=True))

    def ok(raw: str) -> bool:
        nodes = raw.split(";")
        return len(nodes) >= 3 and (nodes[0], nodes[1]) in edges

    return paths["path"].map(ok)


@dataclass(frozen=True)
class IRDataset:
    corpus: pd.DataFrame  # columns: _id, text (+ title for SciFact)
    queries: pd.DataFrame  # columns: _id, text
    qrels: pd.DataFrame  # columns: query-id, corpus-id (+ score)


def load_scifact(root: Path | None = None) -> IRDataset:
    root = Path(root or RAW_DIR / "scifact" / "scifact")
    corpus = pd.read_json(root / "corpus.jsonl", lines=True, dtype=False)
    queries = pd.read_json(root / "queries.jsonl", lines=True, dtype=False)
    qrels = pd.read_csv(root / "qrels" / "test.tsv", sep="\t", dtype={"query-id": str, "corpus-id": str})
    corpus["_id"] = corpus["_id"].astype(str)
    queries["_id"] = queries["_id"].astype(str)
    _apply_repairs(corpus, root / "corpus.jsonl", load_scifact_repairs())
    return IRDataset(corpus=corpus, queries=queries[["_id", "text"]], qrels=qrels)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_scifact_repairs(path: Path | None = None) -> dict:
    """Audited overlay for upstream mojibake in SciFact (identical in BEIR and the AllenAI release)."""
    return json.loads(Path(path or SCIFACT_REPAIRS_PATH).read_text(encoding="utf-8"))


def _apply_repairs(corpus: pd.DataFrame, source: Path, overlay: dict) -> None:
    """Apply exact, single-occurrence replacements in memory; the raw file is never modified."""
    if sha256_file(source) != overlay["corpus_sha256"]:
        raise DatasetRepairError(f"{source.name} does not match the audited corpus SHA-256")
    index = {doc_id: i for i, doc_id in enumerate(corpus["_id"])}
    for repair in overlay["repairs"]:
        row, field = index.get(repair["doc_id"]), repair["field"]
        if row is None or field not in corpus.columns:
            raise DatasetRepairError(f"repair target missing: {repair['doc_id']}.{field}")
        text = corpus.at[row, field]
        if text.count(repair["find"]) != 1:
            raise DatasetRepairError(f"repair text not found exactly once: {repair['doc_id']}.{field}")
        corpus.at[row, field] = text.replace(repair["find"], repair["replace"])


def load_nanoscidocs(lang: str, root: Path | None = None) -> IRDataset:
    if lang not in {"en", "es"}:
        raise ValueError(f"unsupported language: {lang!r}")
    root = Path(root or RAW_DIR / "nanoscidocs")
    corpus = pd.read_parquet(root / f"corpus_{lang}.parquet")
    queries = pd.read_parquet(root / f"queries_{lang}.parquet")
    qrels = pd.read_parquet(root / "qrels.parquet")
    for frame, cols in ((corpus, ["_id"]), (queries, ["_id"]), (qrels, ["query-id", "corpus-id"])):
        for col in cols:
            frame[col] = frame[col].astype(str)
    return IRDataset(corpus=corpus, queries=queries, qrels=qrels)


def load_messirve_pe(path: Path | None = None) -> pd.DataFrame:
    path = Path(path or RAW_DIR / "messirve_pe" / "messirve_pe_test.parquet")
    return pd.read_parquet(path)
