# NetSentry — Deep Analysis Report & Recommended Next Steps

> **Historical analysis (2026-08-18):** The current supported frontend is the API-served vanilla `web/` implementation. Findings and recommendations are retained for traceability; live status is in `docs/progress.md`.

> **Generated:** 2026-08-18
> **Author:** DeepSeek V4 Flash (analysis agent)
> **Scope:** Full-codebase deep analysis of the India Fake News Detection Platform
> **Status:** Analysis-only — no source files were modified during this investigation

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Project Overview](#2-project-overview)
3. [System Architecture](#3-system-architecture)
4. [Component Deep Dive](#4-component-deep-dive)
5. [Research/ML Layer](#5-researchml-layer)
6. [Data Flow Trace](#6-data-flow-trace)
7. [Current State & Git Hygiene](#7-current-state--git-hygiene)
8. [Strengths](#8-strengths)
9. [Issues, Gaps & Risks](#9-issues-gaps--risks)
10. [Recommended Next Steps](#10-recommended-next-steps)
11. [Skill/MCP Utilization Map](#11-skillmcp-utilization-map)
12. [Appendix: Repository Inventory](#12-appendix-repository-inventory)

---

## 1. Executive Summary

**NetSentry** is a capstone project that unifies two streams into a single production platform:

1. **Research pipeline** — early virality forecasting from temporal diffusion graphs + coordinated amplification (CIB) detection on the PHEME dataset with leave-one-event-out (LOEO) evaluation.
2. **Production platform** — a FastAPI backend with RAG-backed fact-checking (Qdrant + Groq), multilingual scoring across 9 Indian languages, a source-credibility tier system, a Streamlit dashboard, a React frontend, and IT Rules 2021 audit compliance.

The codebase is **fully merged and validated**: 119 tests passing (superseded — current: 400), all 8 migration phases signed off in `docs/progress.md`, and a follow-up Nitin feature merge completed (120 tests, 0 failures).

**Overall assessment:** This is an unusually *defensive* and *well-architected* codebase for a capstone. Graceful degradation is everywhere — Postgres, Redis, Qdrant, Groq, and torch all fail-soft. The primary gap between *claims* and *reality* is the **ML layer**: live scoring uses hand-tuned heuristics, not the trained TGN/baseline models. The research ML and production scoring are not yet fully wired together.

**Top 3 immediate actions:**
1. Delete the duplicate nested `frontend/frontend/` and `web/web/` directories.
2. Decide the fate of the TGN research models vs. the live heuristic scorer (wire in, or rename honestly).
3. Commit or discard the large uncommitted change-set (24 modified files + 13+ untracked).

---

## 2. Project Overview

| Field | Value |
|---|---|
| **Name** | NetSentry — India Fake News Detection Platform |
| **Domain** | Misinformation early-warning system |
| **Core value prop** | Unify virality forecasting + coordinated amplification detection in one pipeline |
| **Languages** | Python 3.11+ (backend/ML), JavaScript/React (frontend), Streamlit (dashboard) |
| **Key services** | FastAPI, PostgreSQL (optional), Redis (optional), Qdrant (vector DB), Groq (LLM) |
| **Datasets** | PHEME (5-event figshare release), Indian fact-checker feeds (30K+ target) |
| **ML models** | `paraphrase-multilingual-MiniLM-L12-v2` (384-dim), TGN-style temporal encoder, centroid baseline |
| **Test suite** | 119–120 pytest tests at the time (0 failures; superseded — current: 400) |
| **Docs** | `docs/approach.md` (research design), `docs/progress.md` (status), `docs/report.md` (testing) |

---

## 3. System Architecture

### 3.1 High-Level Data Flow

```
                        ┌─────────────────────────────────────────────┐
                        │              RUN TIME ENTRY POINTS          │
                        │   run.py --seed-demo  /  --with-pipeline    │
                        └───────────────────┬─────────────────────────┘
                                            ▼
┌─────────────────────┐        ┌────────────────────────────────────┐
│ RSS SOURCES         │        │        PIPELINE (pipeline.py)      │
│ 35 sources, 4 tiers │───────►│ fetch_all_sources → deduplicate →  │
│ (fact-checkers,     │        │ annotate_language → detect → save  │
│  mainstream, social)│        └───────────────┬────────────────────┘
└─────────────────────┘                        │
                                    ┌──────────▼──────────┐
                                    │   FakeNewsDetector   │
                                    │   (models/detector)  │
                                    └──────────┬──────────┘
              ┌──────────────┬──────────────┬───┴───────────┬────────────────┐
              ▼              ▼              ▼               ▼                ▼
        ContentScorer  TemporalScorer  SourceScorer   CrossSourceScorer   detect_actors
        (RAG→Groq→     (TemporalInf-  (4-tier cred-  (tier-spread      (CIB clustering
         heuristic)     erence→heur.)  ibility)        disagreement)      suspicion)
              └──────────────┴──────────────┬───────────┴────────────────┘
                                            ▼
                 FUSION: 0.35·content + 0.20·temporal + 0.30·source + 0.15·cross
                                            ▼
              Tier-0 overrides → RAG floor/ceiling → SOURCE GATE → label
                                      (FAKE | REAL | UNVERIFIED)
                                            ▼
                              PostgresStore (in-memory fallback)
                                            ▼
                              api/serializers.py → PublicVerdict
                                            │
                  ┌─────────────────────────┼──────────────────────────┐
                  ▼                         ▼                          ▼
         Streamlit dashboard         React frontend             External API
         (pure client)               (served statically)        consumers/widget
```

### 3.2 Key Architectural Decisions

| Decision | Rationale |
|---|---|
| `shared_store` singleton | Pipeline and API MUST share the same instance so `/v1/check` results appear in `/v1/stories/top` (critical in degraded no-Postgres mode). |
| Pure-client frontends | Dashboard/React import **zero** business logic; they call only `/v1/*` endpoints. Swapping UIs later touches no backend. |
| Frozen score weights | `0.35/0.20/0.30/0.15` asserted to sum to 1.0; must not change without team approval. |
| Embedding-based dedup | TF-IDF is explicitly forbidden — it silently fails on Devanagari/Tamil/Telugu/Bengali scripts. |
| Weak-language honesty rule | `rag_language_coverage` (strong/partial/weak/none) penalizes confidence; public API surfaces a `coverage_warning`. |
| PIB Fact Check != Tier 0 | `is_government=True` blocks override elevation — signal only, never a hard override. |
| Graceful degradation mandate | Every external dependency (Postgres, Redis, Qdrant, Groq, torch) falls back to a heuristic/in-memory path and never crashes. |

---

## 4. Component Deep Dive

### 4.1 `config/settings.py` — Central Configuration

- All thresholds, model names, and service URLs centralized. Env vars override defaults.
- Detection weights, thresholds (`FAKE_THRESHOLD=0.60`, `REAL_THRESHOLD=0.35`), Tier-0 floors/ceilings, RAG similarity bands (0.92 high / 0.40 low), coverage multipliers, and high-risk topic keyword lists (bilingual EN/HI).
- Source-gate cadence: recheck every 30 min, archive as UNVERIFIED after 2 hours.

### 4.2 `config/sources.py` — Source Registry

- **4-tier credibility system:**
  - Tier 0: Fact-checkers (AltNews 0.97, BOOM 0.96, Factly 0.95, Vishvas 0.93, Fact Crescendo 0.94, Newschecker 0.93) — hard overrides *(resolved 2026-10-16: Newschecker en/hi added to Tier-0, ingester FeedSource keys and TIER0 keys verified identical 14=14 both directions)*
  - Tier 1: High-credibility news (The Hindu 0.92, PTI 0.90, Indian Express 0.88, NDTV 0.82, ANI 0.80)
  - Tier 1.5: PIB Fact Check (0.78, government, signal-only)
  - Tier 2: Moderate/regional (Hindustan Times, TOI, Dainik Bhaskar, + bn/ta/te/mr/gu/pa regional papers)
  - Tier 3: Social/unverified (WhatsApp Forward 0.15, FB 0.20, Twitter 0.30)
- Regional Tier-2 sources exist specifically to detect story **presence** and cross-source disagreement in weak-coverage languages.
- 35 total sources, 32 with RSS feeds.

### 4.3 `sources/fetcher.py` — RSS Ingestion

- Async concurrent fetch across all RSS sources (connection limit 20, `ssl=False`).
- `NewsItem` frozen data contract with language + coverage annotation.
- 30-item cap per feed per poll; content capped at 2000 chars.
- Parses RFC 2822 / ISO 8601 dates with `now()` fallback.

### 4.4 `core/deduplicator.py` — Story Clustering

- `SIMILARITY_THRESHOLD = 0.82` cosine on 384-dim multilingual embeddings.
- Greedy single-pass clustering; falls back to URL-identity clustering if embeddings unavailable.
- `StoryCluster.representative` = highest-credibility item (so verdicts lean on the most reliable source).

### 4.5 `models/detector.py` — The Core Detection Engine

**Four independent signals fused into `final_score`:**

1. **ContentScorer** (`0.35` weight) — RAG verdict primary → Tier-0 cluster content fallback → caps/exclamation heuristic last resort.
2. **TemporalScorer** (`0.20` weight) — `TemporalInference` (deterministic graph features) primary → burst-rate heuristic fallback (`spread_rate/500` normalized).
3. **SourceScorer** (`0.30` weight) — `1 − weighted_avg_credibility`.
4. **CrossSourceScorer** (`0.15` weight) — normalized tier spread `(max_tier − min_tier)/3`.

**Post-fusion logic:**
- **Tier-0 hard overrides:** FAKE → `max(final, 0.85)`; REAL → `min(final, 0.25)`. First Tier-0 verdict wins.
- **RAG verdict floor/ceiling:** when `rag_confidence >= 0.70`, FAKE → `max(final, 0.65)`; REAL → `min(final, 0.30)` (enables single-item `/v1/check` submissions to clear thresholds).
- **Source gate:** high-risk topic (score ≥ 0.60) + no Tier-1 source → downgrade to `UNVERIFIED` + schedule recheck.
- **Coverage multiplier** on confidence: strong 1.00 / partial 0.90 / weak 0.75 / none 0.60.
- **Coordination signals** best-effort via `actors.detector.detect_actors`; never fails detection.

**DetectionResult** is a frozen 20+ field contract including `tgnn_score`, `virality_score`, `cib_detected`, `actor_cluster_id`.

### 4.6 `pipeline.py` — Orchestrator

- `process_item` (single `/v1/check`): matches against existing cluster centroids (threshold 0.70) so paraphrases reuse cluster evidence instead of scoring in isolation.
- `process_batch` (polling): annotate → deduplicate → concurrent detect → persist.
- `recheck_pending`: re-evaluates `awaiting_tier1_confirmation` stories every 30 min; archives after 2h as UNVERIFIED.
- `run_pipeline`: two concurrent loops (fetch/process + recheck); every error caught, never dies.

### 4.7 `api/` — FastAPI Backend

- **`main.py`** — lifespan connects Postgres+Redis (degraded mode if down), mounts static React build, serves `/` and `/evaluator`, catches all unhandled exceptions to never leak stack traces.
- **`routes/check.py`** — `POST /v1/check` (claim verification, min 10 chars, auto language detection).
- **`routes/stories.py`** — `GET /v1/stories/top` (Redis-cached 60s) and `GET /v1/stories/{id}`.
- **`routes/stats.py`** — `GET /v1/stats` (KB count, fact-checker orgs, fusion weights, thresholds).
- **`serializers.py`** — the single public contract. Strips `[SOURCE GATE:...]` text, internal keys, embeddings; adds `coverage_warning` for weak/none languages; `debug=True` adds `score_breakdown` for evaluator mode only.
- **Middleware** — API-key auth, rate limiting (slowapi), audit log (IT Rules 2021).

### 4.8 `db/postgres_store.py` — Persistence

- Async SQLAlchemy + asyncpg; in-memory mirror dict fallback when Postgres is down.
- `shared_store` process-wide singleton.
- Upsert results + associated NewsItems; `get_pending_recheck` drives the source-gate loop.

### 4.9 `rag/` — Retrieval-Augmented Generation

- **`ingester.py`** — scrapes 14 fact-checker RSS feeds (AltNews, BOOM, Factly, Vishvas, Newschecker, Fact Crescendo) every 6h (Windows scheduled task). Browser-like User-Agent to bypass 403s.
- **`knowledge_base.py`** — Qdrant read client; returns `[]` on failure (callers treat as "no RAG signal").
- **`rag_scorer.py`** — 3 similarity bands:
  - `> 0.92` → direct verdict, no LLM
  - `0.40 – 0.92` → Groq LLM with top-3 context (graceful fallback to similarity-blended)
  - `< 0.40` → return `None` (heuristic takes over)
- **Verdict extraction** is keyword-signal based (`_FAKE_SIGNALS`/`_REAL_SIGNALS`), defaulting to "misleading".

### 4.10 `actors/` — Coordination Detection

- **`traces.py`** — per-user behavioral traces: hashtags, URLs, domains, mentions, retweeted IDs, active hours.
- **`cluster.py`** — sparse vectorize → cosine similarity → similarity edges → connected components → clusters with `suspicion_score` (`min(1.0, avg_sim × size_boost)`). An opt-in Louvain path (`method="louvain"` via `nx.community.greedy_modularity_communities`) is also implemented.

### 4.11 `graph/` — Temporal Graph Infrastructure

- `build_temporal_graph(thread)` → nodes (users + tweets), edges (authored, reply, reply_user, mention) with timestamps, deltas, depths. Sparse PHEME layouts fall back to star cascade.

### 4.12 Frontends

- **Streamlit** (`dashboard/streamlit_app.py`) — pure API client; Plotly gauges/donuts, virality badges, CIB alerts, evaluator/debug mode, system-overview tab.
- **React** (`frontend/`) — Vite build served statically by FastAPI; landing page + evaluator view.
- **Legacy** (`web/`) — plain HTML/JS prototype.

---

## 5. Research/ML Layer

### 5.1 Data (`ml/data/`)

- `loader.py` — PHEME 5-event figshare loader with nested-dir auto-detection, tweet JSON parsing, timestamp normalization, veracity extraction.
- `baseline_dataset.py` / `temporal_dataset.py` — example builders from early-window truncation.
- `features.py` — `extract_graph_features` (cascade size, depth, span, edge-type counts).

### 5.2 Eval (`ml/eval/`)

- `loeo.py` — leave-one-event-out splits (train on all but one event, test on held-out event).
- `virality.py` — per-event tertile thresholds → low/medium/high bins.
- `metrics.py` — Macro-F1, accuracy, expected calibration error (ECE), time-to-peak MAE.

### 5.3 Models (`ml/temporal/`)

- `baseline.py` — centroid classifier (per-class mean vectors, inverse-distance probabilities) + mean regressor; writes `baseline_metrics.json`.
- `tgn.py` — TGN-style encoder: node projection → TimeEncoder (cosine) → message MLP → GRUCell memory updates → readout; MultiTaskHead (3-class + time-to-peak regression); training loop with combined CE + MSE loss; writes `tgn_metrics.json`.
- `inference.py` — **production-safe path**: deterministic graph features → normalized `tgnn_score` / `virality_score`. **This is what the live API actually uses — NOT the trained TGN.**

### 5.4 Adapters (`ml/adapters.py`)

- `cluster_to_temporal_graph(cluster)` bridges `StoryCluster` → temporal graph dict for inference.

### 5.5 Model Selection Trade-offs

| Decision | Reality |
|---|---|
| `paraphrase-multilingual-MiniLM-L12-v2` (384-dim) | Chosen for multilingual support (9 Indian languages) + CPU-friendly size. |
| TGN-style encoder | "TGN-style" ≠ full PyG TGN. It is a purpose-built lightweight GRU-memory model — lighter than the reference TGN but suitable for LOEO experiments on CPU. |
| No GPU / 16GB RAM | Documented constraint in `TEAMMATES.md`; linear-probe classifier + frozen embeddings planned, not yet trained. |

---

## 6. Data Flow Trace (live `/v1/check`)

```
POST /v1/check {text, lang?}
  → rate_limited_key (auth + rate limit + audit)
  → pipeline.process_item(NewsItem{source_tier:3, credibility:0.30})
      → annotate_language() → sets language + rag_language_coverage
      → _find_matching_cluster()   (cosine >= 0.70 against stored centroids)
      → FakeNewsDetector.detect(cluster)
          → ContentScorer.score()       → RAG → (band1 direct | band2 Groq | band3 None → heuristic)
          → TemporalScorer.score_with_signals() → TemporalInference (deterministic) | heuristic
          → SourceScorer.score()        → 1 − avg_credibility
          → CrossSourceScorer.score()   → tier spread / 3
          → FUSE → overrides → source gate → label → confidence (coverage-weighted)
          → detect_actors()             → cib_detected, actor_cluster_id
      → store.save_result()
  → to_public_dict(result, debug=?)     → PublicVerdict JSON
```

---

## 7. Current State & Git Hygiene

### 7.1 Working Tree (uncommitted)

```
Modified (24):
  README.MD, actors/cluster.py, actors/traces.py, api/main.py, api/serializers.py,
  config/settings.py, config/sources.py, dashboard/streamlit_app.py, docs/PLAN.md,
  docs/progress.md, graph/builder.py, ml/data/loader.py,
  ml/eval/loeo.py, ml/eval/virality.py, models/detector.py, pipeline.py,
  rag/backfill.py, rag/ingester.py, rag/knowledge_base.py, rag/rag_scorer.py,
  scripts/train_baseline.py, tests/conftest.py, tests/test_api.py,
  tests/test_pipeline.py, tests/test_rag.py

Deleted (7):
  docs/TEAMMATES.md, docs/project_symbols.md, docs/schedule.md, docs/status.md,
  docs/steps.md, docs/todo.md

Untracked (12+):
  .continue/, TEAMMATES.md (root), api/routes/stats.py, docs/deployment.md,
  docs/merge.md, docs/todos.md, frontend/, node_modules/, package-lock.json,
  package.json, run.md, web/
```

### 7.2 Findings

- **`frontend/frontend/` and `web/web/` are duplicate nested copies** left over from the Nitin merge — dead weight, confusing, should be removed.
- **`node_modules/`, `package.json`, `package-lock.json` are untracked** at repo root — likely a stray `npm install` ran in the wrong directory (there's already a `frontend/package.json`).
- **`.coverage` (69 KB) and `coverage.xml` (168 KB) are tracked** — should be gitignored.
- `config/ml_default.yaml` exists and is loaded by `ml/temporal/baseline.py` and `tgn.py` (there is no `configs/default.yaml`); the early-window experiment config is therefore explicit, not a silent fallback.
- **`docs/TEAMMATES.md` deleted but `TEAMMATES.md` recreated at root** — doc drift between the two.

---

## 8. Strengths

1. **Graceful degradation everywhere** — the single most impressive quality. Postgres, Redis, Qdrant, Groq, and torch all fail-soft to in-memory or heuristic paths; the pipeline loop "never dies." This is unusual engineering discipline for a capstone.
2. **Single source of truth** — `shared_store` singleton shared between pipeline and API; all clients consume only the serialized `PublicVerdict`; **zero business logic in frontends**.
3. **India-specific honesty rules** — weak-language coverage multiplier (strong 1.0 → none 0.6) penalizes confidence for ta/mr/gu/pa; `coverage_warning` surfaced publicly; PIB Fact Check explicitly not treated as Tier-0 override.
4. **Source gate** — high-risk topics ≥ 0.60 with no Tier-1 source held at UNVERIFIED and rechecked every 30 min for 2h. Generalizes the "celebrity death" problem to electoral/communal/security/health/financial/disaster topics.
5. **Embedding-based dedup** (cosine, 0.82 threshold) — explicitly forbids TF-IDF because it breaks on Devanagari/Indic scripts. Smart, documented decision.
6. **Clean contracts** — `DetectionResult` and `NewsItem` are frozen schemas; serializers strip all internals (`[SOURCE GATE:...]` text, source keys, embeddings, debug strings).
7. **Defensive async code** — every external call is wrapped in try/except with fallbacks; concurrency via `asyncio.gather` with `return_exceptions=True`.
8. **Good documentation culture** — `docs/approach.md`, `docs/progress.md`, `docs/report.md`, `run.md`, and README form a coherent, up-to-date doc set.

---

## 9. Issues, Gaps & Risks

| Severity | Issue | Location |
|---|---|---|
| 🔴 High | **Live "TGNN score" is heuristic, not the trained TGN** — `TemporalInference` uses deterministic graph features (`0.35·rate + 0.40·cascade + 0.25·depth`). The trained TGN/baseline models are not wired into the production scorer. The dashboard label "TGNN Score" overstates what's running. | `ml/temporal/inference.py`, `dashboard/streamlit_app.py` |
| 🔴 High | **No trained content classifier** — `ContentScorer` falls back to caps/exclamation heuristic when RAG has no match. TEAMMATES.md planned a logistic-regression linear probe on frozen embeddings; not yet built. | `models/detector.py`, `models/train_classifier.py` (planned) |
| 🟠 Medium | **RAG verdict extraction is keyword heuristics** — `_FAKE_SIGNALS`/`_REAL_SIGNALS` default to "misleading"; real fact-checks may be miscategorized. | `rag/ingester.py` |
| 🟠 Medium | **ML config resolved** — `config/ml_default.yaml` exists (no `configs/default.yaml`); `baseline.py`/`tgn.py` load it as the committed config. | `ml/temporal/*.py`, `scripts/train_baseline.py` |
| 🟠 Medium | **Duplicate nested dirs** `frontend/frontend/`, `web/web/` + stray root `node_modules/`, `package*.json`. | repo root |
| 🟠 Medium | **`requests`-based dashboard is synchronous** — Streamlit blocks on each `requests.get`; no connection pooling. Acceptable for a demo, not for scale. | `dashboard/streamlit_app.py` |
| 🟡 Low | **`.coverage` and `coverage.xml` committed** (69 KB + 168 KB). | repo root |
| 🟡 Low | **Topic tags are keyword heuristics** — "replaced by MuRIL classifier in Phase 6" noted, never done. | `models/detector.py`, `rag/ingester.py` |
| 🟡 Low | **Twitter/Telegram/WhatsApp are blind spots** (documented) — paid API / no API / India ban. Honest but limiting for live social coverage. | `sources/` |
| 🟡 Low | **`extract_verdict` handles only EN/HI signals** — no Devanagari detection for other scripts in feed content. | `rag/ingester.py` |
| 🟡 Low | **`SourceScorer` normalizes by item count, not weighted** — `sum(cred)/len(items)` ignores that items may come from duplicate sources. | `models/detector.py` |
| 🟡 Low | **CIB detection uses connected components by default (Louvain resolved)** — connected components remain the deterministic default (Phase 0 baseline); an opt-in Louvain path (`method="louvain"`) is implemented. | `actors/cluster.py` |
| 🟡 Low | **Groq prompt sends full claim but caps context at 300 chars/doc** — long fact-checks may lose signal in band-2. | `rag/rag_scorer.py` |

---

## 10. Recommended Next Steps

### Phase A — Housekeeping (low risk, do first)

1. **Delete duplicate nested dirs**: `frontend/frontend/`, `web/web/`.
2. **Remove stray root npm artifacts** (`node_modules/`, root `package.json`, `package-lock.json`) — the real frontend package lives in `frontend/`.
3. **Add `.coverage` and `coverage.xml` to `.gitignore`.**
4. **Decide and commit the uncommitted change-set** — review the 24 modified files, either commit the merge work or discard it. Create a branch first if unsure.
5. **Reconcile TEAMMATES.md** — keep one canonical location (root, per the merge) and remove `docs/TEAMMATES.md` from history if desired.

### Phase B — Honesty & Accuracy (medium risk)

6. **Decide the TGN fate.** Either:
   - (a) Wire the trained TGN into `TemporalInference` (load `tgn_metrics.json` weights / re-train with `scripts/train_tgn.py` and serve), **or**
   - (b) Rename the public field/UI label from "TGNN Score" to "Temporal Risk Score" so the dashboard no longer overclaims.
   Recommended: (a) if time allows — it's the capstone's core novelty claim; otherwise (b) before the viva.
7. **Build the content classifier** (Task 2 from `TEAMMATES.md`): linear probe on frozen `paraphrase-multilingual-MiniLM-L12-v2` embeddings → `models/trained/content_classifier.joblib`; wire into `ContentScorer.score()` when RAG has no match.
8. **Improve RAG verdict extraction** — move from keyword heuristics to a small classifier or LLM-based verdict extraction at ingest time.

### Phase C — Hardening (as time permits)

9. ~~**Restore `configs/default.yaml`**~~ — DONE: `config/ml_default.yaml` exists and `ml/temporal/*.py` loads it explicitly (there is no `configs/default.yaml`).
10. ~~**Implement Louvain**~~ — DONE: `actors/cluster.py` supports `method="louvain"` (weighted greedy modularity) while connected components remain the default.
11. **Add MuRIL embeddings** as an optional path for Hindi/code-mixed (Phase 4 in approach.md).
12. **Add a benchmark script** comparing the live heuristic scorer vs. the research TGN on a held-out PHEME subset — gives evidence for the report/viva.

### Phase D — Delivery Polish

13. ~~**Dockerize** the full stack~~ — DONE: `Dockerfile` + `docker-compose.yml` ship a one-command demo (FastAPI + Qdrant + Postgres + Redis).
14. **Verify the React frontend** (`npm run build` regenerates `frontend/dist`) and confirm `/` and `/evaluator` serve correctly.
15. **Document the demo script** in `docs/deployment.md` — a single "run from a clean machine" path.
16. **Update README** with the current state (400 tests, feature list, known limitations) so it matches the codebase.

---

## 11. Skill/MCP Utilization Map

The following tools map to the recommended work:

| Task | Skill / MCP | Why |
|---|---|---|
| Wire TGN into `TemporalInference` | Serena MCP, Context7 (PyG/torch) | Cross-file symbol edits + exact API lookups |
| Content classifier (Task 2) | Context7 (sentence-transformers, scikit-learn) | API correctness for `SentenceTransformer`/`LogisticRegression` |
| Cleanup (nested dirs, gitignore) | Serena MCP (replace/delete symbols), gsd-fast | Fast, low-risk operations |
| Dashboard polish | design-taste-frontend, impeccable, ui-ux-pro-max, Refero, StitchMCP | UI critique + inspiration for React/Streamlit |
| Viva/report prep | gsd-progress, gsd-resume-work, gsd-code-review | Structured status + review before sign-off |
| Full-stack coding iterations | DeepSeek V4 Flash for generation; reasoning-heavy model for refactors | Cost-effective division of labor |

---

## 12. Appendix: Repository Inventory

```
.
├── AGENTS.md              ← agent instructions (iteration flow)
├── README.MD              ← project overview + setup
├── run.py                 ← main entry point (FastAPI + optional pipeline)
├── pipeline.py            ← scoring pipeline orchestrator
├── run.md                 ← detailed execution guide
├── TEAMMATES.md           ← team task assignments
├── pyproject.toml / requirements.txt / pytest.ini / .env.example
├── api/                   ← FastAPI routes, middleware, serializers
├── actors/                ← coordination detection (clusters, traces)
├── alerts/                ← alert infrastructure (placeholder)
├── config/                ← settings (env vars) + source registry
├── core/                  ← deduplication logic
├── dashboard/             ← Streamlit monitoring UI
├── db/                    ← Postgres store, Redis cache, models
├── graph/                 ← temporal graph builder + adapters
├── ml/                    ← research ML (data, eval, temporal models)
├── models/                ← detection engine (FakeNewsDetector, scorers)
├── nlp/                   ← language detection, multilingual embeddings
├── rag/                   ← RAG scorer, knowledge base, ingester, backfill
├── scripts/               ← CLI entry points (cache, training)
├── sources/               ← data source monitors (Twitter, Telegram, RSS)
├── tests/                 ← full pytest suite (119 tests; superseded — current: 400)
├── data/                  ← datasets, cache, metrics (gitignored)
├── deploy/                ← deployment configs
├── frontend/              ← React + Vite static site (built to dist/)
├── web/                   ← legacy static HTML prototype
├── docs/                  ← research docs, reports, planning artifacts
└── report_deepseek.md     ← this report
```