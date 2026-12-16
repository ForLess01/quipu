"""T-DATA-01..06 (docs/17:29-34): Feature Store integrity and dataset quality."""

import json
import shutil

import pandas as pd
import pytest

from app.mlops import datasets, feature_store
from app.settings import REPO_ROOT

FS_DIR = REPO_ROOT / "data" / "feature_store"
DOMAINS = {
    "automation_peru",
    "lake_titicaca_water",
    "quinoa_frost_altiplano",
    "solar_andes",
    "offline_ml_education",
}


@pytest.fixture
def fs_copy(tmp_path):
    dst = tmp_path / "fs"
    shutil.copytree(FS_DIR, dst)
    return dst


def _rewrite_manifest(fs_dir, mutate):
    path = fs_dir / "manifest.json"
    manifest = json.loads(path.read_text())
    mutate(manifest)
    path.write_text(json.dumps(manifest))


# --- T-DATA-01 ---------------------------------------------------------------


def test_t_data_01_real_manifest_verifies():
    manifest = feature_store.verify_manifest(FS_DIR)
    assert set(manifest.files) == {
        "academic_seed_corpus.parquet",
        "clickstream_es_2026_11.parquet",
        "peru_guided_catalog.json",
    }


def test_t_data_01_rejects_empty_manifest(fs_copy):
    _rewrite_manifest(fs_copy, lambda m: m.update(files={}))
    with pytest.raises(feature_store.EmptyManifestError):
        feature_store.verify_manifest(fs_copy)


@pytest.mark.parametrize("bad_name", ["/etc/passwd", "../manifest.json", "sub/dir.json", "..", "a\\b.json"])
def test_t_data_01_rejects_external_path(fs_copy, bad_name):
    def mutate(m):
        m["files"][bad_name] = {"bytes": 1, "sha256": "0" * 64}

    _rewrite_manifest(fs_copy, mutate)
    with pytest.raises(feature_store.ExternalPathError):
        feature_store.verify_manifest(fs_copy)


def test_t_data_01_rejects_missing_file(fs_copy):
    (fs_copy / "peru_guided_catalog.json").unlink()
    with pytest.raises(feature_store.MissingFileError):
        feature_store.verify_manifest(fs_copy)


def test_t_data_01_rejects_one_byte_change(fs_copy):
    target = fs_copy / "peru_guided_catalog.json"
    data = bytearray(target.read_bytes())
    data[10] ^= 0x01  # same size, different content
    target.write_bytes(bytes(data))
    with pytest.raises(feature_store.IntegrityError, match="sha256"):
        feature_store.verify_manifest(fs_copy)


def test_t_data_01_rejects_size_mismatch(fs_copy):
    target = fs_copy / "peru_guided_catalog.json"
    target.write_bytes(target.read_bytes() + b" ")
    with pytest.raises(feature_store.IntegrityError, match="bytes"):
        feature_store.verify_manifest(fs_copy)


# --- T-DATA-02 ---------------------------------------------------------------


def test_t_data_02_academic_seed_corpus():
    df = feature_store.load_academic_seed_corpus(FS_DIR)
    assert len(df) >= 100
    assert (df["word_count"] >= 15).all()
    assert (df["text"].str.split().str.len() >= 15).all()
    keys = list(zip(df["domain"], df["title"].map(datasets.norm_title), strict=True))
    assert len(keys) == len(set(keys))
    assert df["lang"].isin(["en", "es"]).all()
    counts = df["domain"].value_counts()
    assert set(counts.index) == DOMAINS
    assert (counts >= 15).all()


def test_t_data_02_norm_title():
    assert datasets.norm_title("  Quínoa:  Frost, (Altiplano)! ") == "quinoa frost altiplano"
    assert datasets.norm_title("Perú") == datasets.norm_title("PERU")


# --- T-DATA-03 ---------------------------------------------------------------


def test_t_data_03_peru_guided_catalog():
    catalog = feature_store.load_peru_guided_catalog(FS_DIR)
    articles = catalog["articles"]
    assert len(articles) == 15
    assert min(a["word_count"] for a in articles) >= 400
    assert sum(len(a["links_in_catalog"]) for a in articles) / len(articles) >= 5.0
    assert feature_store.count_valid_catalog_hashes(articles) == 15


def test_t_data_03_detects_tampered_article_text():
    catalog = feature_store.load_peru_guided_catalog(FS_DIR)
    articles = [dict(a) for a in catalog["articles"]]
    articles[0]["text"] += "x"
    assert feature_store.count_valid_catalog_hashes(articles) == 14


# --- T-DATA-04 ---------------------------------------------------------------


def test_t_data_04_clickstream_coverage():
    df = feature_store.load_clickstream(FS_DIR)
    assert list(df.columns) == ["prev", "curr", "n"]
    assert len(df) >= 50_000
    assert int(feature_store.peru_altiplano_academic_mask(df).sum()) >= 10_000
    assert int(df.isna().sum().sum()) == 0
    assert int(df["n"].min()) >= 10


def test_t_data_04_edge_rule_matches_expected_edges():
    df = pd.DataFrame(
        {
            "prev": ["Perú", "Messi", "Lago_Titicaca", "Inteligencia_artificial"],
            "curr": ["Lima", "Argentina", "Puno", "Aprendizaje_automático"],
            "n": [10, 10, 10, 10],
        }
    )
    assert feature_store.peru_altiplano_academic_mask(df).tolist() == [True, False, True, True]


# --- T-DATA-05 ---------------------------------------------------------------


def test_t_data_05_scifact_clean():
    sf = datasets.load_scifact()
    assert not sf.corpus["text"].str.strip().eq("").any()
    assert not sf.queries["text"].str.strip().eq("").any()
    assert set(sf.qrels["query-id"]) <= set(sf.queries["_id"])  # no orphan qrels
    assert set(sf.qrels["corpus-id"]) <= set(sf.corpus["_id"])


SCIFACT_UNRECOVERABLE_IDS = {"12207167", "36271512"}


def _scifact_mojibake_ids(sf) -> set[str]:
    damaged = sf.corpus["title"].map(datasets.has_mojibake) | sf.corpus["text"].map(datasets.has_mojibake)
    return set(sf.corpus.loc[damaged, "_id"])


@pytest.mark.xfail(
    strict=True,
    reason="docs/17:33 requires 0 mojibake. 6/8 upstream-damaged SciFact docs are repaired by "
    "app/mlops/scifact_repairs.json; 12207167 and 36271512 are scanned-PDF OCR damage present in "
    "BEIR, the AllenAI release and Semantic Scholar (no abstract, no open-access PDF), not in qrels.",
)
def test_t_data_05_scifact_has_no_mojibake():
    sf = datasets.load_scifact()
    assert not sf.queries["text"].map(datasets.has_mojibake).any()
    assert _scifact_mojibake_ids(sf) == set()


def test_t_data_05_scifact_residual_mojibake_is_exactly_the_unrecoverable_docs():
    """Pins the residual so the strict xfail above can never hide a new defect."""
    sf = datasets.load_scifact()
    assert not sf.queries["text"].map(datasets.has_mojibake).any()
    assert _scifact_mojibake_ids(sf) == SCIFACT_UNRECOVERABLE_IDS
    assert SCIFACT_UNRECOVERABLE_IDS.isdisjoint(set(sf.qrels["corpus-id"]))


@pytest.mark.parametrize(
    ("doc_id", "field", "expected"),
    [
        ("17415081", "text", "the world’s largest"),
        ("154549459", "text", "changes—in land"),
        ("14615911", "title", "Nuclear Factor-κB Affects"),
        ("15319019", "text", "(p = 7.7 × 10−12)."),
        ("11616424", "title", "Copyright © 1996, American"),
    ],
)
def test_t_data_05_scifact_repairs_are_applied(doc_id: str, field: str, expected: str):
    corpus = datasets.load_scifact().corpus.set_index("_id")
    assert expected in corpus.loc[doc_id, field]


def test_t_data_05_scifact_repair_strips_trailing_junk_from_title():
    corpus = datasets.load_scifact().corpus.set_index("_id")
    assert corpus.loc["18447487", "title"].endswith("Gene in Erythroid Cells")


def test_t_data_05_scifact_repairs_leave_raw_corpus_untouched_and_are_audited():
    raw = datasets.RAW_DIR / "scifact" / "scifact" / "corpus.jsonl"
    before = datasets.sha256_file(raw)
    datasets.load_scifact()
    assert datasets.sha256_file(raw) == before
    repairs = datasets.load_scifact_repairs()
    assert repairs["corpus_sha256"] == before
    assert {r["doc_id"] for r in repairs["repairs"]} == {
        "17415081", "154549459", "14615911", "18447487", "15319019", "11616424",
    }  # fmt: skip
    assert all(r["source"] and r["find"] and r["field"] in {"title", "text"} for r in repairs["repairs"])


def test_t_data_05_scifact_repair_refuses_a_mismatched_corpus(tmp_path):
    import shutil

    src = datasets.RAW_DIR / "scifact" / "scifact"
    dst = tmp_path / "scifact"
    shutil.copytree(src, dst)
    corpus = dst / "corpus.jsonl"
    corpus.write_bytes(corpus.read_bytes() + b"\n")
    with pytest.raises(datasets.DatasetRepairError):
        datasets.load_scifact(dst)


@pytest.mark.parametrize("lang", ["en", "es"])
def test_t_data_05_nanoscidocs_clean(lang):
    nano = datasets.load_nanoscidocs(lang)
    for frame in (nano.corpus, nano.queries):
        assert not frame["text"].str.strip().eq("").any()
        assert not frame["text"].map(datasets.has_mojibake).any()
    assert set(nano.qrels["query-id"]) <= set(nano.queries["_id"])
    assert set(nano.qrels["corpus-id"]) <= set(nano.corpus["_id"])


def test_t_data_05_nanoscidocs_es_has_no_llm_refusals():
    nano = datasets.load_nanoscidocs("es")
    for frame in (nano.corpus, nano.queries):
        assert not frame["text"].map(datasets.contains_refusal).any()


def test_t_data_05_messirve_pe_clean():
    df = datasets.load_messirve_pe()
    assert len(df) == 5458
    assert not df["query"].map(datasets.has_mojibake).any()
    assert not df["docid_text"].map(datasets.has_mojibake).any()


def test_t_data_05_detectors():
    assert datasets.has_mojibake("canciÃ³n")
    assert datasets.has_mojibake("â€œquotedâ€")
    assert not datasets.has_mojibake("canción, Perú, niño")
    assert datasets.contains_refusal("Lo siento. Please provide the text to translate")
    assert datasets.contains_refusal("PLEASE PROVIDE more context")
    assert not datasets.contains_refusal("texto normal")


# --- T-DATA-06 ---------------------------------------------------------------


def test_t_data_06_wikispeedia_paths():
    paths = datasets.load_wikispeedia_paths()
    assert len(paths) == 51_318
    assert list(paths.columns) == ["ip", "ts", "dur", "path", "rating"]
    assert int(datasets.valid_path_mask(paths).sum()) >= 50_000


def test_t_data_06_loader_handles_comments_and_space_header(tmp_path):
    f = tmp_path / "p.tsv"
    f.write_text(
        "# comment\nhashedIpAddress timestamp durationInSec path rating\n"
        "abc\t1\t2\tA;B;C\t3\n# another\ndef\t4\t5\tA;<;B\tNULL\n"
    )
    df = datasets.load_wikispeedia_paths(f)
    assert list(df.columns) == ["ip", "ts", "dur", "path", "rating"]
    assert df["ip"].tolist() == ["abc", "def"]
    assert df["path"].tolist() == ["A;B;C", "A;<;B"]
