# NetSentry — Progress Tracker

> Last updated: 2026-08-18  
> Status: ✅ Migration complete — all phases validated and signed off; frontend wiring pass complete; full project tests added (311 tests green); cleanup done.  
> Source of truth: [PLAN.md](PLAN.md)  
> Goal: verify the merged unified codebase and complete any remaining migration / validation tasks in a disciplined order

---

## Expansion pass: classifier, live analytics, extension (2026-11-29)

- **Content classifier + shortcut-aware benchmark:** `models/content_classifier.py` (hashed char n-grams + LR, language-gated, optional), `ml/eval/content_benchmark.py`, `scripts/fetch_datasets.py`, `scripts/train_content_classifier.py`, `docs/benchmark.md`, `data/processed/content_benchmark.json`. Wired into `ContentScorer` as a blended fallback (`CONTENT_CLASSIFIER_WEIGHT`), only when RAG/Tier-0 give no signal. Held-out-source macro-F1: Hindi 0.887 (random 0.964), English 0.933 (random 0.960). Headline metrics use pooled out-of-fold predictions after noticing per-fold averaging was inflated by single-class folds.
- **Live analytics:** `api/analytics.py`, `GET /v1/stats/analytics`, `PostgresStore.get_recent`; monitoring page now shows real counts, tier mentions, 24 h timeline, language and score distributions, coordination counts. Removed hard-coded placeholder numbers and the non-Indian language options.
- **Browser extension:** `extension/` (Manifest V3; context menu, popup, options, closed-shadow-root overlay). 10 Node unit tests + manifest/permission tests; verified in real Chromium against the API. Found and fixed a URL-normalisation bug via the tests.
- Validation: `pytest tests/` -> 357 passed (with and without a trained model present); `node --test extension/tests/*.test.mjs` -> 10 passed; `ruff check .` clean.

---

## Project polish & packaging pass (2026-11-29)

- **Frontend is now self-contained:** replaced the runtime Tailwind CDN script and anime.js CDN with a prebuilt `web/assets/css/tailwind.css` (built from `tailwind.config.js` + `web/assets/js/tailwind-config.js`, `npm run build:css`) and a vendored `anime.min.js`. Pages work offline; guard tests added in `tests/test_pages.py`. Fixed `theme()` calls in `style.css` that never resolved as plain CSS.
- **Fixed broken CLI scripts:** `scripts/build_cache.py`, `run_coordination.py` and `train_tgn.py` still imported the deleted legacy `netsentry.*` package; `train_baseline.py` resolved the wrong repo root and a non-existent `configs/default.yaml` (now `config/ml_default.yaml`). New `tests/test_scripts.py`.
- **Bug fixes:** undefined `NewsItem` / `TemporalData` annotations, unreferenced background pipeline task in `run.py` (now held and cancelled on shutdown), stale Streamlit banner, 40+ unused imports.
- **Tooling:** `Dockerfile`, `docker-compose.yml` (API + Qdrant + Postgres + Redis), `Makefile`, ruff config (correctness rules), CI jobs for lint / frontend build freshness / docker build, Dependabot, PR + issue templates, `LICENSE` (MIT), `CONTRIBUTING.md`.
- **Docs:** README rewritten (screenshots, architecture diagram, quick start, honest limitations); removed stale Streamlit instructions from `docs/run.md` and `docs/deployment.md`; dropped unused `streamlit`/`plotly` from `requirements.txt`.
- Validation: `python -m pytest tests/ -q` -> **320 passed**; `ruff check .` clean.

---

## Extensive Testing & Project Cleanup (2026-08-18)

- **Comprehensive Testing Suite:** Analyzed the entire project and wrote extensive tests covering all components. 
  - Added smoke tests for API endpoints, static pages, and core module imports.
  - Added unit tests for `config`, `nlp`, `deduplicator`, `graph`, `actors`, `db`, and `serializers`.
  - Added quality tests to enforce package structure, imports, and essential file presence.
  - Added blackbox tests for auth enforcement, error format, and CORS.
  - Validation: `python -m pytest tests/ -q` → **311 passed, 0 failed** (up from 133).
- **Project Structure Cleanup:**
  - Removed redundant root files and directories (`configs/`, `deploy/`, `.coverage`, `coverage.xml`).
  - Consolidated documentation: Moved `TEAMMATES.md`, `project.md`, `report_deepseek.md`, and `run.md` into `docs/`.
  - Merged `deploy/schedule.md` into `docs/deployment.md`.
  - Moved HTML exports to `docs/design/` and deleted the empty `design/` folder.
  - Removed duplicate entries and properly grouped `.gitignore`.
- **Updated README:** Rewrote `README.MD` to reflect the new unified repository tree, updated test counts (311 tests), fixed documentation paths, and removed references to legacy React and Streamlit frontends since the app now uses the vanilla HTML/JS frontend served by the API.

---

## Latest: Backend evaluation overrides + final control wiring (2026-08-18)

- Added evaluator what-if overrides to `POST /v1/check` (`api/routes/check.py`):
  - `heuristic=DEFAULT_FUSION|STRICT_SOURCE|TEMPORAL_ONLY` — re-fuse final score from sub-scores (source-dominant or temporal-only views). Honored only when `debug=true`.
  - `threshold=<0..1>` — override `FAKE_THRESHOLD` for label assignment. Honored only when `debug=true`.
  - `strict=true` — request-level mode lowering the FAKE threshold to 0.45 (stricter flagging). Works **with or without** debug so the live monitoring toggle functions.
  - Production path (`debug=false` without strict) is unchanged; overrides never leak into the public payload (only `score_breakdown`, which is debug-gated, shows the override note).
- Wired the last three previously-unwired controls in `web/assets/js/main.js`:
  - Evaluator injection form now sends `heuristic` + `threshold` query params (was passing them but dropping them).
  - Monitoring "Strict Mode" toggle now sends `strict=true` on Deep Scan (was visual-only).
  - Monitoring "Ingest_Vol" slider now drives the `n` param of `/v1/stories/top` for the FLAGGED tab (live reload on change).
- Added `tests/test_api.py::TestCheckDebugOverrides` (8 tests): temporal-only, strict-source fusion, threshold flip, strict lowering, default-fusion passthrough, debug-gating, strict-without-debug, override note in breakdown.
- Validation: `node --check` on `main.js` passes; `python -m pytest tests/ -q` → **133 passed, 0 failed** (was 125).

## Analysis verification + wiring bug fixes (2026-08-18)

- Verified an updated third-party analysis of the repo claim-by-claim against the live tree:
  - **Accurate:** frontend consolidation (`frontend/`+`dashboard/` deleted, unified static `web/`), "Weaverine" design spec (`design.md`), fusion weights 35/20/30/15 (`models/detector.py:7-10`), Tier-0 overrides + source gate (`detector.py:12-17`), weak-language `coverage_warning` (`api/serializers.py`), TGN not wired + "Temporal Dec" UI label (`evaluator.html:265`), missing content classifier (`models/detector.py:95`).
  - **Stale:** claims that main.js was still mockups (wiring already done), that `.coverage` was tracked (already gitignored/untracked), and root `package.json` exists (does not).
  - **Bottom line for the roadmap:** Phase 1 (housekeeping) and Phase 2 (frontend wiring) from that analysis are already satisfied — the remaining real work is Phase 3 (ML/scoring alignment).
- Fixed two latent bugs found during verification:
  - Duplicate `#mobile-nav` block in `web/index.html` (two elements shared the id; only the first was toggled) — removed the redundant block.
  - Duplicate `@app.get("/soon")` route in `api/main.py` (dead code; FastAPI matched the first) — removed the second definition.
- Re-validated after fixes: `tests/test_pages.py` + blackbox → 7 passed; live uvicorn smoke test → `/soon` returns HTTP 200; full suite **125 passed, 0 failed**.

## Deep-analysis report (2026-08-18)

- Produced `report_deepseek.md` — a full deep analysis of the merged codebase with component-by-component breakdown, strengths, issues/risks, and a phased next-steps roadmap.
- Key finding: live `tgnn_score`/`virality_score` come from deterministic heuristics (`ml/temporal/inference.py`), **not** the trained TGN. Decide: wire in the TGN or rename the public field before the viva.
- Key finding: no trained content classifier exists yet — `ContentScorer` still falls back to the caps/exclamation heuristic (Task 2 in TEAMMATES.md).
- Housekeeping flagged: duplicate nested `frontend/frontend/` + `web/web/`, stray root `node_modules/` + `package*.json`, tracked `.coverage`/`coverage.xml`, uncommitted 24-file change-set.

## Frontend button-wiring pass (2026-08-18)

The redesigned `web/` frontend (Static `index.html`/`evaluator.html`/`monitoring.html` served from FastAPI) had ~25 dead buttons/links. Executed a full wiring pass:

- Added placeholder page `web/soon.html` + `GET /soon` route — exact centered copy: "Way too eager for our product ? You will have to wait as it is in active developement !!" — used by buttons with no real backend/page (ARCHIVE, DATA_POLICIES, FEEDBACK, COLLECTIONS, SYSTEM_LOGS).
- Wired real flows: nav links across all 3 pages, mobile nav toggle + FAB focus (index), `LIVE_STATUS`→`/v1/health` + stat cards→`/v1/stats` + `EXECUTE_INJECTION`→`/v1/check?debug=true` + live execution logs (evaluator), sidebar + 3 tabs (FLAGGED→`/v1/stories/top`, OVERVIEW→`/v1/stats`) + `Initiate Deep Scan`→`/v1/check` + Strict-Mode toggle (monitoring).
- Added `tests/test_pages.py` (page routing + placeholder copy) + blackbox `/soon` test.
- Validation: `python -m pytest tests/ -q` → **125 passed, 0 failed** (was 121). `node --check` on `main.js` passes; no `href="#"` remains; HTML balanced.
- **Note:** the whole redesign change-set (deleted `frontend/` + `dashboard/`, new `web/` structure, `api/main.py` FRONTEND_DIST→`web`) is still uncommitted in the working tree — commit before continuing.

---

## 1. Executive summary

The unification of the research ML pipeline (`src/netsentry`) into the production platform is **complete**. All 8 phases of [PLAN.md](PLAN.md) have been executed and validated:

- The live production app path is working in demo mode.
- The API is responding at runtime with ML-scored fields populated.
- The dashboard is rendering successfully.
- The full test suite passes: **119 tests, 0 failures**.
- Legacy code (`src/netsentry/`, root `tests/`, root `configs/`) has been removed.
- All research docs are archived under `docs/`.
- The `post-merge` tag has been applied.

---

## 2. Evidence from validation sessions

The following checks were run and succeeded in the live local environment:

1. **API health check**
   - `GET /v1/health` → returned `status: ok`

2. **Stories endpoint**
   - `GET /v1/stories/top?n=5` → returned scored stories payload

3. **Dashboard smoke check**
   - `streamlit run dashboard/streamlit_app.py` → rendered on `127.0.0.1:8501`

4. **Dependency validation**
   - `plotly`, `streamlit`, `torch`, `fastapi` all import successfully

5. **Full test suite**
   - `python -m pytest tests/ -q` → **119 passed, 12 warnings, 0 failures**

6. **API field verification**
   - `tgnn_score` present and non-None
   - `virality_score` present and non-None
   - `cib_detected` present and non-None

7. **Baseline training**
   - `python scripts/train_baseline.py` → completed and wrote `data/processed/baseline_metrics.json`

---

## 3. Status by plan phase

### Phase 0: Pre-Flight Checks — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P0.1 | Git commit all current work | ✅ |
| P0.2 | Run root tests | ✅ |
| P0.3 | Run capstone tests | ✅ |
| P0.4 | Verify `baseline_metrics.json` exists and is valid JSON | ✅ |
| P0.5 | Verify `pheme_cache.pkl` exists | ✅ |
| P0.6 | Create a `pre-merge` git tag | ✅ |

---

### Phase 1: Dependency Unification — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P1.1 | Audit root `pyproject.toml` deps | ✅ |
| P1.2 | Audit capstone deps | ✅ |
| P1.3 | Create unified requirements | ✅ |
| P1.4 | Install unified deps | ✅ |
| P1.5 | Smoke-test imports | ✅ |
| P1.6 | Re-run tests with new deps | ✅ |

---

### Phase 2: Code Relocation — ✅ Complete

All files relocated from `src/netsentry/` into the unified package structure. All `netsentry.*` imports rewritten. Zero stale references confirmed via grep.

---

### Phase 3: Test Consolidation — ✅ Complete

All root tests ported into the unified `tests/` suite. No `sys.path` hacks remain. Combined pass count: 119.

---

### Phase 4: Scoring Pipeline Integration — ✅ Complete

`TemporalScorer` wired with lazy-load ML model and fallback heuristic. `DetectionResult` fields populated.

---

### Phase 5: Coordination Detection Wiring — ✅ Complete

Coordination pipeline wired into detection flow. `cib_detected` and `actor_cluster_id` fields populated.

---

### Phase 6: Graph Infrastructure Bridge — ✅ Complete

`graph/` package populated with builder and adapters. Graph dict ↔ Node/Edge conversion functional.

---

### Phase 7: Dashboard & UI Updates — ✅ Complete

TGNN score, virality badge, coordination alert, and cluster details are exposed in the Streamlit dashboard. API serializer includes all new fields.

---

### Phase 8: End-to-End Validation — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P8.1 | Run all tests | ✅ 119 passed |
| P8.2 | Start server with `--seed-demo` | ✅ |
| P8.3 | `GET /v1/health` | ✅ |
| P8.4 | `GET /v1/stories/top` | ✅ |
| P8.5 | Dashboard renders | ✅ |
| P8.6 | Detection fields non-None | ✅ |
| P8.7 | Baseline training runs | ✅ |
| P8.8a | Docs moved to `docs/` | ✅ |
| P8.8b | `src/netsentry/` deleted | ✅ |
| P8.8c | Root `tests/` deleted | ✅ |
| P8.8d | Root `configs/` deleted | ✅ |
| P8.8e | Root docs kept | ✅ |
| P8.9 | Documentation updated | ✅ |
| P8.10 | Final commit and `post-merge` tag | ✅ |

### Final Cleanup
- [x] Merged nested `.git` histories into a single repository
- [x] Relaxed `.gitignore` to preserve environments and documentation
- [x] Verified full backup of the source code on GitHub (capstone_priv)

---

## 4. Summary

All phases in [PLAN.md](PLAN.md) are complete. The project migration is a success.

### Key metrics
| Metric | Value |
|--------|-------|
| Tests passing | 119/119 |
| API payload fields verified | 3/3 (`tgnn_score`, `virality_score`, `cib_detected`) |
| Baseline training entrypoint | ✅ |
| Legacy code removed | ✅ (`src/netsentry/`, root `tests/`, root `configs/`) |
| Post-merge tag | ✅ Applied |

### Non-blocking follow-ups
- Minor dependency cleanup after the app is live
- Cosmetic UI refinements if not required by the plan

---

## 5. Master Merge Plan: Nitin → Root
The Nitin feature merge (Phase 2) is **complete**:
- **Frontend Migration**: `nitin/frontend/` and `nitin/web/` successfully copied to root and built using Vite.
- **Backend Enhancements**: 22 modified backend files successfully copied, including new stats API (`api/routes/stats.py`) and RAG/Pipeline enhancements.
- **Fact Crescendo Integration**: New Fact Crescendo sources added into `config/sources.py`.
- **Validation**: Full unified test suite passed (120 tests, 0 failures). `/v1/stats` endpoint is live and returning correct metrics.
- **Cleanup**: The legacy `nitin/` directory has been removed to maintain a unified repository structure.

---

## 6. Improvement & Viva-Readiness Plan (PLAN v2) — 2026-08-18

> Source of truth: `docs/PLAN.md` (v2). Task tracker: `docs/todos.md`. Deep analysis: `report_deepseek.md`.

### Overview
The platform is merged and green (120 tests at Phase A; 125 after the frontend wiring pass). PLAN v2 fixes the gaps identified in the deep analysis — heuristic temporal scores, missing content classifier, repo housekeeping — in a disciplined, test-first order.

### Phase progress bar

```
Phase A (Housekeeping)   ██████████  100%
Phase B (Honesty)        ███░░░░░░░  33%   (B-1, B-2 done; B-3 in progress)
Phase C (ML Hardening)   ░░░░░░░░░░  0%
Phase D (Delivery)       ░░░░░░░░░░  0%
```

### Log

- **2026-08-18 (frontend wiring pass)** — Executed the full button-wiring pass on the redesigned `web/` frontend (see "Frontend button-wiring pass" above): every button/link now works or routes to the `/soon` placeholder; all real flows hit `/v1/*` APIs. Added `tests/test_pages.py` + a blackbox `/soon` test. **Suite: 125 passed.** Later fixed two latent bugs (duplicate `#mobile-nav` id, duplicate `/soon` route) found while verifying a third-party analysis. **Still uncommitted** — the whole redesign change-set (`frontend/`+`dashboard/` deletions, new `web/`, `api/main.py` FRONTEND_DIST→`web`, docs) awaits a commit.
- **2026-08-18** — Produced `report_deepseek.md` (full deep analysis) and authored `docs/PLAN.md` v2 (4-phase roadmap, ~22 tasks), rewrote `docs/todos.md` as the active tracker, and created this section.
- **2026-08-18 (Phase A committed)** — Executed and committed Phase A. Findings & actions:
  - A-1 ✅ Deleted duplicate nested dirs `frontend/frontend/` and `web/web/` via `git rm -r` (byte-identity verified vs parents; only `frontend/frontend/package-lock.json` differed, regeneratable).
  - A-2 ✅ Removed root `node_modules/` (animejs only, unused — no references anywhere), root `package.json`, `package-lock.json` via `git rm -r`; added `node_modules/` to root `.gitignore`.
  - A-3 ✅ Already satisfied — `.coverage`/`.coverage.*`/`coverage.xml` already gitignored (lines 23-27, 76-77) and untracked.
  - A-4 ✅ Already satisfied — the Nitin merge change-set is already committed (`merge done`, `Resolve merge conflicts`, CI fixes in `git log`). No action needed.
  - A-5 ✅ Already satisfied — single canonical `TEAMMATES.md` at root, tracked; no `docs/TEAMMATES.md` references remain.
  - A-6 ✅ Already satisfied — README line 195 references `.github/copilot-instructions.md` (file exists).
  - Validation: `python -m pytest tests/ -q` → **120 passed, 0 failed** after deletions.
  - **Commit:** Phase A committed as `cleanup: remove duplicate frontends and stray npm files` (`0be4f10`), including the deletions, `.gitignore` change, `docs/PLAN.md`/`docs/progress.md`/`docs/todos.md` updates, and `design.md`. Working tree clean after commit.
  - **Next:** Phase B-1 (TGN decision gate) — done below.
- **2026-08-18 (design.md)** — Created `design.md` (418 lines, 14 sections) as the single source of truth for a Stitch MCP / reference-image redesign of all frontend surfaces. Contents: product/brand overview, design read + dials, full page/route inventory (public `/`, evaluator `/evaluator`, Streamlit dashboard, REST API), complete screen-by-screen specs for all three surfaces, shared component specs (verdict badge/card, story card, DebugBlock, buttons, tables), the full API data contract (every field of `/v1/health`, `/v1/stats`, `/v1/check`, `/v1/stories/*`, PublicVerdict, score_breakdown), verdict-label semantics, loading/empty/error/analyzing states, a recommended premium design-token system, layout/responsive/motion rules, banned anti-patterns, and a reference-image application protocol. Committed with Phase A (`0be4f10`).
- **2026-08-18 (Phase B-1 + B-2)** — **B-1 decision: B-1b (rename label).** Rationale: no trained TGN exists (`models/trained/` absent, no `data/processed/tgn_metrics.json`); wiring the model would risk an unvalidated training run near the viva. Renaming is low-risk and honest. Executed B-2:
  - `dashboard/streamlit_app.py` — "TGNN Score"/"TGNN" metric labels → "Temporal Risk" (2 places: Tab 1 result row, Tab 2 story row).
  - `api/serializers.py` — docstring now documents the B-1b honesty contract (fields are deterministic heuristic signals, consumers should label "Temporal Risk").
  - `README.MD` — Known Limitations updated: dashboard labels the signal "Temporal Risk".
  - `design.md` — data-contract + dashboard specs updated to "Temporal Risk".
  - `tests/ml/test_phase_signals.py` — added `test_temporal_inference_is_deterministic_heuristic` (determinism + `temporal_score == tgnn_score` alias).
  - **Validation:** full suite now **125 passed, 0 failed** (validated during the later frontend wiring pass).
  - **Next:** Phase B-3 (content classifier).

### Phase A status
| ID | Task | Status |
|----|------|--------|
| A-1 | Remove duplicate nested dirs | ✅ done |
| A-2 | Remove stray root npm artifacts | ✅ done |
| A-3 | Gitignore coverage artifacts | ✅ already satisfied |
| A-4 | Commit the Nitin merge change-set | ✅ already committed |
| A-5 | Reconcile TEAMMATES.md | ✅ already satisfied |
| A-6 | README copilot-instructions reference | ✅ already satisfied |

### Phase B status
| ID | Task | Status |
|----|------|--------|
| B-1 | TGN decision gate — chose B-1b (rename label) | ✅ done |
| B-2 | Implement chosen temporal-score path (labels + docs + test) | ✅ done |
| B-3 | Content classifier + wiring | ⬜ |
| B-4 | RAG verdict extraction improvement | ⬜ |

### Phase C status
| ID | Task | Status |
|----|------|--------|
| C-1 | Explicit ML config | ⬜ |
| C-2 | Louvain clustering option | ⬜ |
| C-3 | Temporal benchmark script + evidence | ⬜ |
| C-4 | (optional) MuRIL embedding path | ⬜ |
| C-5 | (optional, approval needed) weighted SourceScorer | ⬜ |

### Phase D status
| ID | Task | Status |
|----|------|--------|
| D-1 | Dockerize stack | ⬜ |
| D-2 | Verify React build pipeline | ⬜ |
| D-3 | Full demo smoke test + screenshots | ⬜ |
| D-4 | Update deployment + demo docs | ⬜ |
| D-5 | Final doc consistency sweep | ⬜ |

### Known blockers
- None yet. B-3 depends on a labelled dataset (`data/datasets/combined_train.csv`) per `TEAMMATES.md` Task 1 — start collection early to avoid a Phase B stall.
