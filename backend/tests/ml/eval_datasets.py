"""Read-only dataset helpers for the ML evaluation tests (T-ML-01..04).

Everything is resolved from ``app.settings.REPO_ROOT`` and never written to.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass

import pandas as pd

from app.settings import REPO_ROOT

DATA = REPO_ROOT / "data"
SAMPLE_SEED = 20261215


@dataclass(frozen=True)
class RetrievalDataset:
    doc_ids: list[str]
    doc_texts: list[str]
    query_ids: list[str]
    query_texts: list[str]
    qrels: dict[str, dict[str, int]]


def load_scifact() -> RetrievalDataset:
    root = DATA / "raw" / "scifact" / "scifact"
    ids, texts = [], []
    with open(root / "corpus.jsonl", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            ids.append(str(row["_id"]))
            texts.append(f"{row.get('title', '')}. {row['text']}".strip())
    queries = {}
    with open(root / "queries.jsonl", encoding="utf-8") as handle:
        for line in handle:
            row = json.loads(line)
            queries[str(row["_id"])] = row["text"]
    qrels: dict[str, dict[str, int]] = {}
    frame = pd.read_csv(root / "qrels" / "test.tsv", sep="\t", dtype=str)
    for qid, did, score in frame.itertuples(index=False):
        if int(score) > 0:
            qrels.setdefault(qid, {})[did] = int(score)
    qids = [q for q in queries if q in qrels]
    return RetrievalDataset(ids, texts, qids, [queries[q] for q in qids], qrels)


def load_nanoscidocs_es() -> RetrievalDataset:
    root = DATA / "raw" / "nanoscidocs"
    corpus = pd.read_parquet(root / "corpus_es.parquet")
    queries = pd.read_parquet(root / "queries_es.parquet")
    qrels_frame = pd.read_parquet(root / "qrels.parquet")
    qrels: dict[str, dict[str, int]] = {}
    for qid, did in qrels_frame[["query-id", "corpus-id"]].itertuples(index=False):
        qrels.setdefault(qid, {})[did] = 1
    queries = queries[queries["_id"].isin(qrels)]
    return RetrievalDataset(
        list(corpus["_id"]),
        list(corpus["text"]),
        list(queries["_id"]),
        list(queries["text"]),
        qrels,
    )


def load_messirve_pe(sample_size: int = 500, seed: int = SAMPLE_SEED) -> RetrievalDataset:
    """MESSIRVE/pe with a fixed random sample of queries; corpus = all passages."""
    frame = pd.read_parquet(DATA / "raw" / "messirve_pe" / "messirve_pe_test.parquet")
    frame = frame.drop_duplicates("query").reset_index(drop=True)
    passages = frame.drop_duplicates("docid")
    rng = random.Random(seed)
    chosen = sorted(rng.sample(range(len(frame)), sample_size))
    sample = frame.iloc[chosen]
    qids = [str(i) for i in sample["id"]]
    qrels = {str(r.id): {str(r.docid): 1} for r in sample.itertuples()}
    return RetrievalDataset(
        [str(d) for d in passages["docid"]],
        list(passages["docid_text"]),
        qids,
        list(sample["query"]),
        qrels,
    )


def load_academic_seed_corpus() -> pd.DataFrame:
    return pd.read_parquet(DATA / "feature_store" / "academic_seed_corpus.parquet")
