"""T-ML-01 / T-ML-02: hybrid ranking quality (docs/17:42-43, docs/15:30)."""

import numpy as np
import pytest

from app.ml.metrics import mrr_at_k, ndcg_at_k
from app.ml.ranking import (
    BM25,
    HybridRanker,
    RawDoc,
    TfidfRanker,
    normalize_documents,
)
from tests.ml.eval_datasets import (
    RetrievalDataset,
    load_messirve_pe,
    load_nanoscidocs_es,
    load_scifact,
)

K = 5


def _evaluate(dataset: RetrievalDataset) -> dict[str, dict[str, float]]:
    hybrid = HybridRanker().fit(dataset.doc_texts)
    scores = {
        "hybrid": hybrid.score_many(dataset.query_texts),
        "bm25": hybrid.bm25.score_many(dataset.query_texts),
        "tfidf": hybrid.tfidf.score_many(dataset.query_texts),
    }
    result: dict[str, dict[str, float]] = {}
    for name, matrix in scores.items():
        nd, mr = [], []
        for row, qid in zip(matrix, dataset.query_ids, strict=True):
            top = np.argsort(-row, kind="stable")[:K]
            ranked = [dataset.doc_ids[i] for i in top]
            nd.append(ndcg_at_k(ranked, dataset.qrels[qid], K))
            mr.append(mrr_at_k(ranked, dataset.qrels[qid], K))
        result[name] = {"ndcg": float(np.mean(nd)), "mrr": float(np.mean(mr))}
    return result


@pytest.fixture(scope="module")
def scifact_scores():
    return _evaluate(load_scifact())


def test_t_ml_01_scifact_ndcg5_threshold_and_hybrid_beats_tfidf(scifact_scores):
    data = load_scifact()
    assert len(data.doc_ids) == 5183
    assert len(data.query_ids) == 300
    print("T-ML-01 SciFact", scifact_scores)
    assert scifact_scores["hybrid"]["ndcg"] >= 0.55
    assert scifact_scores["hybrid"]["ndcg"] > scifact_scores["tfidf"]["ndcg"]


def test_t_ml_02_nanoscidocs_es_hybrid_beats_tfidf_and_mrr_not_below_bm25():
    scores = _evaluate(load_nanoscidocs_es())
    print("T-ML-02 NanoSCIDOCS_es", scores)
    assert scores["hybrid"]["ndcg"] > scores["tfidf"]["ndcg"]
    assert scores["hybrid"]["mrr"] >= scores["bm25"]["mrr"]


def test_t_ml_02_messirve_pe_hybrid_beats_tfidf_on_fixed_500_sample():
    data = load_messirve_pe(sample_size=500)
    assert len(data.query_ids) == 500
    scores = _evaluate(data)
    print("T-ML-02 MESSIRVE/pe", scores)
    assert scores["hybrid"]["ndcg"] > scores["tfidf"]["ndcg"]


# --- unit rules -----------------------------------------------------------


def test_bm25_uses_k1_1_5_and_b_0_75_and_prefers_rarer_term_match():
    bm25 = BM25().fit(["gato negro", "perro blanco", "gato perro casa", "casa azul"])
    assert (bm25.k1, bm25.b) == (1.5, 0.75)
    scores = bm25.score_many(["negro"])[0]
    assert int(np.argmax(scores)) == 0
    expected_idf = np.log(1 + (4 - 1 + 0.5) / (1 + 0.5))
    tf_part = 1 * 2.5 / (1 + 1.5 * (1 - 0.75 + 0.75 * 2 / 2.25))
    assert scores[0] == pytest.approx(expected_idf * tf_part)


def test_hybrid_scores_are_in_unit_interval_with_frozen_weights():
    ranker = HybridRanker().fit(
        ["climate change crops", "cambio climático cultivos", "deep learning vision", "heladas quinua"]
    )
    assert ranker.weights == {"bm25": 0.80, "tfidf": 0.15, "svd": 0.05}
    scores = ranker.score("climate change")
    assert scores.shape == (4,)
    assert scores.min() >= 0.0 and scores.max() <= 1.0
    assert int(np.argmax(scores)) == 0


def test_tfidf_ranker_ignores_english_and_spanish_stopwords_and_accents():
    ranker = TfidfRanker().fit(["el cultivo de la quinua", "the frost of the night"])
    vocab = set(ranker.vectorizer.get_feature_names_out())
    assert not {"el", "de", "la", "the", "of"} & vocab
    assert "quinua" in vocab


def test_normalizer_dedups_by_normalized_title_and_strips_html():
    raw = [
        RawDoc("a", "Quinoa  Frost!", "<p>Texto &amp; datos</p>", "wiki", "es"),
        RawDoc("b", "quinoa frost", "otro", "arxiv", "en"),
        RawDoc("c", "Otro título", "x", "doaj", "es"),
    ]
    clean = normalize_documents(raw)
    assert [d.doc_id for d in clean] == ["a", "c"]
    assert clean[0].text == "Texto & datos"
