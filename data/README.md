# Quipu data: sources, licenses and attribution

Every file here is used for academic, non-commercial research and evaluation (SIS320, UNA Puno).
Integrity of `feature_store/` is enforced by `feature_store/manifest.json` (size + SHA-256, test T-DATA-01).

| Path | Source | License (as recorded in `docs/datasets/`) |
|---|---|---|
| `raw/wikispeedia/` | Wikispeedia (West & Leskovec, SNAP; Wikipedia for Schools) | Public academic research data |
| `raw/scifact/` | BEIR/SciFact (Wadden et al., EMNLP 2020; Thakur et al., NeurIPS 2021) | CC BY-NC (academic research) |
| `raw/nanoscidocs/` | `lightonai/nanobeir-multilingual` (NanoSCIDOCS EN/ES), cleaned | Apache-2.0 |
| `raw/messirve_pe/` | `spanish-ir/messirve`, config `pe`, split `test` | CC BY-NC 4.0 |
| `feature_store/clickstream_es_2026_11.parquet` | Wikimedia Clickstream (eswiki, 2026-11) | CC0 1.0 |
| `feature_store/academic_seed_corpus.parquet` | Wikipedia/Wikibooks, arXiv, DOAJ, CrossRef, LA Referencia (116 docs) | Per document in the `license` column; CrossRef and LA Referencia items verified against their APIs and kept only with an explicit CC license (`feature_store/LICENSE_AUDIT.json`) |
| `feature_store/peru_guided_catalog.json` | Wikipedia (EN), URL per article | CC BY-SA 4.0 — attribution: Wikipedia contributors, linked article URL |
| `snapshots/` | Snapshot Fallback per topic × language × source, built by `ml_pipelines/build_snapshots.py` from Wikipedia, Wikibooks, arXiv, CrossRef and LA Referencia (each document keeps its original `url`) | Wikipedia/Wikibooks CC BY-SA 4.0; arXiv metadata CC0 1.0; CrossRef and LA Referencia only records with an explicit Creative Commons license (`snapshots/LICENSE_AUDIT.json`) |

## Derived corrections

`raw/scifact/scifact/corpus.jsonl` is kept byte-identical to the BEIR release. Upstream text damage
(present identically in the AllenAI SciFact release) is corrected in memory at load time by the audited
overlay `backend/app/mlops/scifact_repairs.json`; two scanned-PDF documents remain unrecoverable.
