# NetSentry — Ground Reality (2026-12-03 audit)

> Branch `arpan`, commit `c00fb04` plus the 2026-12-03 audit changes.
> This is the honest "what works / what is left" record against the original scope in
> `docs/approach.md`, `docs/PLAN.md`, `docs/TEAMMATES.md` and `README.MD`.
> Every status below is tied to code, a committed artifact, or a measured run.

## 1. Verification snapshot (run for this audit)

| Check | Result |
|---|---|
| Core tracked suite (`pytest tests/ --ignore=tests/e2e -q`) | **492 passed / 11 warnings in 703.87s** |
| Ingestion acceptance tests (`tests/e2e/test_ingestion_demo.py`) | **9 passed** |
| Smoke + unit + integration | **142 passed** |
| Blackbox/routes (`tests/blackbox`) | **12 passed** |
| Full tracked total | **501 passed / 0 failed** |
| Ruff / bandit (medium+) / compileall | clean |
| Frontend contract (`tests/test_frontend_static.py`) | **36 passed**; `node --check` OK |
| 169 uncommitted e2e tier tests (`tests/e2e/test_tier1..4`) | **128 passed / 41 failed** (not committed, not in CI; pre-existing M4 assertions on unimplemented features) |
| Last pushed CI run (`47118538862`) | **all 7 jobs green**, 500 passed on Python 3.11 and 3.12 |

The 41 failures are confined to the untracked tier suites. They cluster into expectation groups,
not regressions from the shipped ingestion work:

- **Missing features / validation (~12):** `Authorization: Bearer` support, `git_sha` in health,
  security response headers, `is_demo` provenance, stats org display names, 5001-character rejection,
  `javascript:` URL rejection, unknown `lang` hints, Qdrant language filtering.
- **Temporal-score expectations (~3):** tests expect a zero-spread single item to score `0.0`;
  the shipped heuristic returns `temporal 0.352` (rate saturates on a near-zero span).
- **Language-detection expectations (~6):** tests expect `en` where the detector returns `hi-Latn`
  or `ta`, and a wrong-valid-hint case.
- **Classifier/embedder boundaries (~5):** `0.689977 >= 0.69`, embedder unit-norm/None contract,
  classifier metrics JSON fields, Reuters-dateline and cross-language separation probes.
- **UI/parity/markup (~8):** strict-toggle class, monitoring slider/stats parity, feed-injection
  escaping, evaluator audit flows.
- **One real guard limitation:** negating a debunk that itself contains a negation still inherits
  the FAKE floor.
- **Combination cascades (~6):** tier-3/tier-4 journeys that aggregate the above.

They are deliberately out of scope until that e2e workstream is adopted (or the tests are revised
to the shipped contracts).

## 2. Original scope vs reality

| # | Original requirement | Status | Evidence | Honest gap |
|---|---|---|---|---|
| 1 | PHEME loader + early-window truncation (`docs/approach.md:50,85`) | **Done (5-event release)** | `ml/data/loader.py:38`, `ml/data/truncate.py:8,18`, `ml/data/baseline_dataset.py:23` | Only the 5-event figshare release; the 9-event veracity set was never added. Raw PHEME/cache are gitignored, so a clean clone cannot rerun without data. |
| 2 | TTT-style reproducible baseline (`docs/approach.md:19,86`) | **Not done** | No TTT code exists (only doc mentions); the implemented baseline is nearest-centroid + mean regressor (`ml/temporal/baseline.py:64-65`) | The baseline is not the cited TTT method; no tree encoder or TTT comparison. |
| 3 | LOEO evaluation on PHEME, six early windows (`docs/approach.md:73`) | **Done for the baseline** | `ml/eval/loeo.py:7`, `ml/eval/virality.py:34`, `data/processed/baseline_metrics.json` (5 events × 6 windows) | Covers 5 events and the centroid baseline only; the TGN run is a bounded 20-example, 1-epoch smoke. |
| 4 | Replace baseline with TGN/TGAT + multi-head (`docs/approach.md:95-96`) | **Not done / rejected** | TGN code exists (`ml/temporal/tgn.py`, `heads.py`); benchmark mean macro-F1 **0.180** vs baseline **0.489** (`data/processed/temporal_benchmark.json`) | The upgrade failed and was abandoned. Live `tgnn_score`/`virality_score` are deterministic heuristics (`ml/temporal/inference.py:31-32`). |
| 5 | Virality 3-class head (`docs/approach.md:56-57`) | **Partial — shipped as a separate research model** | Logistic model `ml/temporal/virality.py`; `POST /v1/virality`; best window macro-F1 **0.690** vs centroid **0.489** (`data/processed/virality_benchmark.json`) | Not a GNN; logistic on 14 handcrafted features. Forecasts spread, not veracity; not wired into `/v1/check`. |
| 6 | Time-to-peak regression head (`docs/approach.md:58`) | **Not done** | Target exists (`ml/eval/targets.py:8`); no `time_to_peak` field anywhere in `api/` or `web/`; MAE values are a constant/zero predictor (`data/processed/*benchmark*.json`) | No adopted model, no served output, and the target uses the full thread rather than the early window. |
| 7 | Coordination: similarity graph + Louvain + suspicion scores (`docs/approach.md:64-65`) | **Partial** | `actors/traces.py`, `actors/cluster.py` (Louvain opt-in), `actors/detector.py`; sanity run `data/processed/e2_coord_sanity.json` | Default remains connected components; no known-campaign precision/recall; the sanity run shows one giant component with suspicion pinned at 1.0. |
| 8 | Dashboard + early-window slider + cascade replay (`docs/approach.md:69,106`) | **Partial** | `/monitoring`, `/evaluator`; live-ingestion timeline/graph/replay (`api/routes/ingest.py`, `web/evaluator.html:266-420`) | No early-window slider; replay covers two shipped fictional scenarios, not an arbitrary cascade or a time-sliced rerun of both models. |
| 9 | MuRIL/IndicBERT for Hindi/code-mixed (`docs/approach.md:110`) | **Not done** | `config/settings.py:42` declares MuRIL but nothing imports it; the only embedder is MiniLM (`nlp/multilingual_embedder.py`) | MT classifier retrain was rejected (0.934 vs 0.940); Hindi training data remains blocked. |
| 10 | RAG-backed retrieval (`README.MD:28`) | **Partial** | `rag/rag_scorer.py`, `rag/knowledge_base.py`, `rag/ingester.py`; graceful fallback | KB is external Qdrant state (`qdrant_data` ignored); the 22,978-vector count is not reproducible from the repo. Verdict extraction is keyword heuristics. |
| 11 | Indian fact-check corpus / 30K target (`docs/TEAMMATES.md:143`) | **Partial / blocked** | 14 Tier-0 feeds registered (`config/sources.py`); ingester exists | No distributable corpus in the repo; only live scraping; count below target. |
| 12 | Live ingestion / real social feeds (`docs/approach.md:48-52`) | **Partial** | Real RSS loop (`pipeline.py:375-403`, `sources/fetcher.py`); demo ingest surface (`api/routes/ingest.py`) | X/Twitter and Telegram are parked/unwired; WhatsApp has no API. |
| 13 | One-command demo (`docs/PLAN.md:54`) | **Done with caveats** | `run.py --seed-demo` (50 stories), Docker Compose, demo script, screenshots | Degraded without Postgres/Redis/Qdrant; the content-classifier artifact is now tracked, but training data remains external. |
| 14 | Content classifier (`README.MD:201`) | **Done** | `models/trained/content_classifier.joblib` (now tracked), accuracy **0.940** / macro-F1 **0.940** (`data/processed/content_classifier_metrics.json`) | Trained on the GonzaloA/fake_news dataset; cross-domain and multilingual veracity remains unvalidated. |
| 15 | Verdict consistency + negation guard (evaluation concern) | **Done within measured bounds** | `nlp/contradiction.py`, `pipeline.py`, `models/detector.py`; 16 real-embedding regressions; live matrix 63/63 | Residual cutoff-sensitive wording cases (2/136 = 1.47% seeded) remain; no ≥95% claim. |
| 16 | Live-ingestion drip-feed demo (2026-12-03 request) | **Done** | `POST /v1/ingest` + timeline/graph/state/scenario/replay/reset/sources; `rumor_arc` 7 steps, `bill_arc` 20 steps; deterministic replay | In-process clusters; replay, not persisted state. This is a demo surface, not a public ingestion API. |

## 3. What is genuinely demo-ready

- `/v1/check` verdicts with the contradiction guard, seeded-story propagation, tier-0 floors/ceilings,
  no-evidence gate, and coverage warnings.
- The 50-story seeded demo plus the 7-step rumor and 20-step bill arcs with real graph growth,
  coordination clusters, stage trace and replay.
- The virality research endpoint and its committed LOEO benchmark (0.690 vs 0.489), clearly labelled
  as spread forecasting, not veracity.
- Docker/Compose bring-up, the six-job CI pipeline, and 501 tracked tests.

## 4. What is not done or not production-ready

1. **The research upgrade is absent in production**: no TTT, no usable TGN/TGAT; live temporal
   scores are hand-written formulas.
2. **Time-to-peak is effectively unimplemented**: no model, no API field, constant-predictor MAE.
3. **Coordination is unvalidated**: default connected components, no campaign-level precision/recall,
   saturated suspicion scores in the only sanity run.
4. **Multilingual ambition stopped at MiniLM**: MuRIL is a dead config constant; MT retrain rejected;
   Hindi training data blocked.
5. **Dashboard/replay is incomplete**: no early-window slider; replay is scenario-based, not arbitrary
   cascade/time-sliced replay.
6. **RAG and the fact-check corpus are not reproducible from the repo**: external Qdrant state,
   live-scraped feeds, keyword verdict extraction.
7. **169 e2e tier tests are uncommitted and 41 fail**; they are not in CI and should not be presented
   as passing coverage.
8. **Codecov upload is unconfigured** and action versions emit Node-20 deprecation warnings
   (non-blocking).

## 5. Test inventory (tracked)

| Area | Approx. tests |
|---|---|
| Root API/pipeline/RAG/virality/frontend/CI | 172 |
| `tests/unit` | 108 |
| `tests/ml` | 48 |
| `tests/rag` | 21 |
| `tests/blackbox` | 12 |
| `tests/smoke` | 10 |
| `tests/quality` | 4 |
| `tests/nlp` | 4 |
| `tests/integration` | 2 |
| `tests/e2e/test_ingestion_demo.py` | 9 |
| **Tracked total (collected)** | **501** |
| Untracked e2e tiers | 169 (128 pass / 41 fail) |

## 6. Recommendation

Present the system as an **honest early-warning prototype**: real pipeline, real guards, real
graph/coordination demo, measured benchmarks. Do not present the live temporal/virality numbers as
trained-GNN output, the coordination detector as validated, or the 169 untracked e2e failures as
green. The next engineering priorities are (1) adopt or delete the e2e tier suites, (2) build a real
time-to-peak evaluation or remove the claim, (3) validate coordination on known campaigns, and
(4) make the fact-check corpus reproducible.
