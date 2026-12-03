# Expanding the knowledge base with public fact-check datasets

The RAG knowledge base (Qdrant collection `indian_fakenews_kb`) is what lets a claim be matched to a
published fact-check. Live RSS ingestion keeps it growing slowly; this importer adds published,
labelled fact-check corpora in one go.

## What gets imported (and what does not)

| Dataset | Licence | What is imported | Items |
|---|---|---|---|
| **FakeCovid** (Shahi & Nandini, 2020) | CC0-1.0 | Fact-checked claims from IFCN fact-checkers: the English claim, the rating, the fact-check link and the article's own headline. Default scope **India** (1,482 items; `--scope indic` adds Indian-language articles tagged elsewhere; `--scope all` is all 40 languages, 7,457 items). | 1,482 |
| **Hindi Fake News Detection Dataset** (Bonagiri et al., 2021) | MIT | `fake.xlsx` only: Hindi fact-check articles from BOOM, Vishvas News, Aaj Tak, Asianet, OneIndia, Amar Ujala, Live Hindustan, India.com, **after de-duplication** (6,487 rows are 3,503 distinct articles). | 3,503 |
| **Total (default)** | | | **4,936** (4,073 in Indian languages) |

Language mix of the default import: Hindi 3,659 · English 846 · Telugu 120 · Malayalam 66 · Marathi 52 · Tamil 51 · Bengali 44 · Gujarati 34 · Punjabi 16 · Urdu 16 · others. The non-Hindi Indian languages are exactly where the live KB is thinnest, so this directly improves the weak-language coverage that the project reports honestly.

Verdicts are normalised to what the scorer understands: `fake`, `misleading`, `unverified`, `real`. Ratings that are not truth verdicts (explainers, "news", satire, "organisation doesn't apply rating") and anything unrecognised are **skipped and counted**, never guessed.

### Deliberately not imported

* **The Hindi dataset's `authentic.xlsx` and IFND's "TRUE" rows.** They are ordinary news headlines, not fact-checks. Storing thousands of them with verdict `real` would let a *negated* claim ("X did **not** happen") match a "real" headline and inherit its label — the very failure the consistency work fixed.
* **IFND "Fake" rows.** The licence is not stated, and about 20 % of them come from an `augment` source that looks like synthetic augmentation. IFND stays a benchmark-only dataset.

## Run it

```bash
python scripts/fetch_datasets.py fakecovid hindi          # download into data/external/ (git-ignored)
python scripts/ingest_datasets.py --dry-run               # report only: counts, languages, verdicts, skips
python scripts/ingest_datasets.py --dry-run --export kb_preview.jsonl   # inspect the exact records
python scripts/ingest_datasets.py                         # embed + upsert into Qdrant
```

Needs a running Qdrant (`docker compose up qdrant`) and the MiniLM model (~120 MB, downloaded on first use) for the last step. The dry run needs neither. The import is **idempotent**: ids hash source + URL, so re-running overwrites instead of duplicating. Each stored point carries a `dataset` field naming its origin and licence.

`rag/dataset_import.py` reuses `rag.ingester.ensure_collection` / `upsert_items`, so imported points have exactly the schema and embedding text (`title + content[:200]`) of live-ingested ones.

## Things to know

* **COVID-era.** FakeCovid covers claims from Jan–Jun 2020. It will not help with 2024-26 events; it is breadth for languages and claim styles, not recency. Live feeds (`python -m rag.ingester`, `python -m rag.backfill`) remain the source of fresh items.
* **Claim vs article language.** FakeCovid's claim text is English even for Hindi/Tamil articles; the article's own headline (stored in `content`) is native-language. The embedding sees both, which suits the multilingual model.
* **Language labels are repaired, not trusted.** The dataset marks 143 Indian-English articles as Tagalog and the project's script detector cannot see Malayalam or Urdu, so the importer combines script evidence with the dataset's label (see `resolve_language`).
* **Source tiers.** Organisations already in the source registry (BOOM, Factly, Vishvas News, Newschecker, FactCrescendo) keep their registry credibility/tier. Other IFCN fact-checkers in FakeCovid get tier 1, credibility 0.8; mainstream outlets' fact-check sections in the Hindi dataset get tier 2, credibility 0.6.
* **More matches also means more chances for wrong matches.** After a large import, re-run the consistency and negation checks on a machine with the model (`tests/test_consistency_regression.py`, `tests/test_negation_regression.py`, `scripts/eval_consistency.py`) before relying on it. This importer was verified with fakes and dry runs; it has **not** been run against a live Qdrant with the real model in the build environment.

## Licences and attribution

* FakeCovid: Shahi, G. K. and Nandini, D. *FakeCovid — A Multilingual Cross-domain Fact Check News Dataset for COVID-19.* ICWSM Workshop on Cyber Social Threats, 2020. CC0-1.0.
* Hindi Fake News Detection Dataset: Akash, B. S., Badam, J., Raju, K. V. L. N., Chakraborty, D. *A poster on learnings from an attempt to build an NLP-based fake news classification system for Hindi.* ACM COMPASS 2021. MIT.

Datasets are downloaded on demand and never committed.
