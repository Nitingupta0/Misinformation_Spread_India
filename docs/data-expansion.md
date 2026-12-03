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

## If verdicts change after an import

More knowledge-base points means more chances that a claim has *some* related match. Whether that changes a verdict depends on how the scorer treats related-but-different matches, which you can see directly:

```bash
python scripts/explain_match.py "Supreme Court upholds electoral bonds judgment"
```

It is **read-only** and prints the nearest KB entries (similarity, verdict, whether each is live-ingested or imported), the scoring band, and the RAG verdict **with** and **without** imported points, so you can see which entry caused a change without deleting anything.

**Why verdicts can move (how the scorer works).** Similarity 0.40-0.92 is the "ambiguous band". There the scorer asks the Groq LLM to arbitrate. If Groq is not configured or fails (for example a 404 for an unknown model name), it falls back to `0.5 + (verdict_score - 0.5) x similarity`. For any similarity above 0.25 that expression lands outside the "unverified" range, so **in the whole ambiguous band the fallback just copies the top match's verdict**. Fact-check corpora are almost entirely debunks, so a credible claim that is merely *related* to a debunk (similarity >= 0.40) is pulled toward FAKE/UNVERIFIED. This is a property of the scorer, not of the imported data; a larger KB just exposes it more often. Two things reduce it: keep the LLM arbitration working, and (a scoring change that should be agreed with the team) require a higher similarity before the no-LLM fallback may act.

**Check the Groq setup.** A 404 from Groq means the model name is not available to your key; list the valid ids and set `GROQ_MODEL` in `.env`:

```bash
curl -s https://api.groq.com/openai/v1/models -H "Authorization: Bearer $GROQ_API_KEY"
```

Prefer a non-reasoning model. **Reasoning models** (for example `openai/gpt-oss-120b`) spend part of `max_tokens` on hidden reasoning; with the original budget of 100 (40 in the ingester) they answer HTTP 200 with *empty content* (`finish_reason: length`), so the scorer silently falls back. `rag/groq_options.py` now gives such models a 1000-token budget and `reasoning_effort=low` automatically, `GROQ_MAX_TOKENS` / `GROQ_REASONING_EFFORT` override it, and an empty reply is now logged with its `finish_reason` and the fix instead of a generic parse error.

**Prove Groq works, and what happens at the rate limit.** `python scripts/check_groq.py` sends one request with exactly the app's settings and reports the HTTP status, latency, `finish_reason`, token usage, the parsed verdict and your remaining rate-limit headroom (never the key); on failure it names the fix. Seeding the demo asks the LLM about many claims at once, which a free or low tier key answers with HTTP 429. The app now **pauses** LLM calls for `Retry-After` seconds after a 429 (one warning, not one per call; callers use the fallback meanwhile), and `GROQ_MAX_RPM` spaces calls out so the limit is not reached at all. A successful LLM answer is not logged by the scorer, so use `check_groq.py` rather than the server log to confirm it works.

**Is high similarity trustworthy in your language?** `python scripts/probe_similarity.py` reads the vectors already stored in Qdrant (no model needed), samples random pairs of *different* entries per language and reports how similar they look (mean, p95, p99, and the share of pairs at or above 0.80 / 0.90 / 0.95). If unrelated Telugu or Tamil entries often score above 0.90, the embedding cannot tell short texts in that language apart and a 0.95 match there proves nothing; the tool flags such languages (`COLLAPSE RISK`) or ones noticeably above English (`inflated`). Entries are all fact-checks, so the numbers are an upper bound on "unrelated". Use them to decide whether low-resource languages need their own similarity floor.

**Is the LLM actually deciding?** A successful Groq answer is logged as `Groq arbitrated: verdict=... confidence=... model=...` at INFO level; failures and pauses are logged as warnings. Absence of the INFO line during a check means the verdict came from the fallback.

**Choose the no-LLM fallback gate from data.** `RAG_FALLBACK_MIN_SIM` (default 0.40 = unchanged behaviour) makes the no-LLM fallback ignore matches below that similarity instead of copying their verdict. Measure instead of guessing:

```bash
python scripts/sweep_fallback.py
```

It queries the KB for the labelled demo stories (25 fake, 15 real) plus the regression-test claims, then prints, per candidate gate, how many real stories the fallback would wrongly call FAKE and how many fake ones it still catches, and recommends the gate with the best catch rate within a false-alarm budget (`--max-false-alarm`, default 5 %). The labelled set is small and the LLM is assumed off, so treat the result as a starting point and set the value in `.env`. When no gate keeps false alarms inside the budget the tool falls back to the *highest* gate it tested; read the table instead of following that default. It also lists stories that are wrong at **every** gate, with the KB entry that decides them: those are not gate problems but wrong or genuinely related stored entries (for example a fact-check stored with the wrong verdict by the ingester's keyword heuristic) and are worth inspecting with `explain_match.py`.

**Why the regression tests do not depend on your KB.** `tests/test_negation_regression.py` and `tests/test_consistency_regression.py` test clustering, negation and consistency logic with the real embedding model. They used to query whatever Qdrant was running and use whatever `GROQ_API_KEY` the environment held, so their verdicts depended on the machine (they passed in CI, where neither exists, and failed on a machine with a filled KB; and `config/settings.py` does not load `.env`, so whether a key was visible depended on import order). The `hermetic_rag` fixture now pins both to CI conditions: no KB hits, no LLM key.

**Undo the import (reversible).** Only points written by this importer carry the `dataset` field, so they can be removed without touching live-ingested points, and re-imported any time:

```bash
python scripts/ingest_datasets.py --remove-imported --dry-run     # count what would be removed
python scripts/ingest_datasets.py --remove-imported               # remove it
python scripts/ingest_datasets.py                                 # put it back
```

## Licences and attribution

* FakeCovid: Shahi, G. K. and Nandini, D. *FakeCovid — A Multilingual Cross-domain Fact Check News Dataset for COVID-19.* ICWSM Workshop on Cyber Social Threats, 2020. CC0-1.0.
* Hindi Fake News Detection Dataset: Akash, B. S., Badam, J., Raju, K. V. L. N., Chakraborty, D. *A poster on learnings from an attempt to build an NLP-based fake news classification system for Hindi.* ACM COMPASS 2021. MIT.

Datasets are downloaded on demand and never committed.
