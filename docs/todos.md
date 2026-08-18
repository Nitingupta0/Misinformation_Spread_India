# Active Task Tracker (todos.md)

> **Last updated:** 2026-08-18
> **Source of truth:** `docs/PLAN.md` (v2 improvement roadmap)
> **Status legend:** `[ ]` open · `[x]` done · `[~]` in progress · `[!]` blocked
> **Live status:** `docs/progress.md`
> **Rule:** update this file immediately after completing a task. Never leave a finished task unchecked.

---

## Currently working on

- [ ] Phase B-3: Build content classifier (dataset collection + model path)
- [x] Frontend wiring pass + last-control wiring (all redesigned `web/` pages fully wired) — **complete 2026-08-18**, see sections below

---

## Last-control wiring: evaluator overrides + monitoring (2026-08-18)

**Goal:** wire the last three previously-unwired frontend controls to real backend params (`/v1/check` overrides + `/v1/stories/top`).

- [x] Backend: `heuristic` + `threshold` query params on `POST /v1/check` (evaluator what-if; honored only with `debug=true`)
- [x] Backend: `strict=true` query param on `POST /v1/check` (request-level, lowers FAKE threshold to 0.45; works without debug)
- [x] `web/evaluator.html` + `main.js`: injection form sends `heuristic` + `threshold`
- [x] `web/monitoring.html` + `main.js`: Strict Mode toggle sends `strict=true` on Deep Scan (was visual-only)
- [x] `web/monitoring.html` + `main.js`: `Ingest_Vol` slider → `n` param of `/v1/stories/top` (FLAGGED tab, live reload)
- [x] Tests: `tests/test_api.py::TestCheckDebugOverrides` (8 tests)
- [x] Validation: `node --check` passes; `python -m pytest tests/ -q` → **133 passed, 0 failed** (was 125)

---

## Frontend button-wiring pass (2026-08-18)

**Goal:** make every button/link on the redesigned `web/` frontend (`/`, `/evaluator`, `/monitoring`) functional; buttons with no real backend/page route to the `/soon` placeholder page (exact copy: "Way too eager for our product ? You will have to wait as it is in active developement !!").

- [x] Created `web/soon.html` placeholder page (brutalist-styled, exact centered copy) + `GET /soon` route in `api/main.py`
- [x] Tests: `tests/test_pages.py` (all 4 pages serve 200 HTML, `/soon` copy present, unknown page 404) + blackbox `/soon` test
- [x] `web/index.html`: nav links wired (CLAIMS→/, BREAKDOWN→/evaluator, MONITOR→/monitoring, ARCHIVE→/soon), mobile nav dropdown (`#menu-btn`/`#mobile-nav`), `VIEW_ALL_RECORDS`→/monitoring, footer (DATA_POLICIES→/soon, API_DOCS→/docs, NODE_STATUS→/monitoring, FEEDBACK→/soon), FAB→focus claim input (`#fab-search`), recent story cards now link to /evaluator
- [x] `web/evaluator.html`: nav + mobile bottom nav wired, `LIVE_STATUS`→refresh `/v1/health`, 4 stat cards→`/v1/stats`, Manual Injection `EXECUTE_INJECTION`→`/v1/check?debug=true` (renders score breakdown), execution logs→`/v1/stories/top` (top 5, live), footer links wired
- [x] `web/monitoring.html`: sidebar (EVALUATOR→/evaluator, COLLECTIONS→/soon, SYSTEM_LOGS→/soon), Strict-Mode toggle visual, tabs (CLAIM CHECKER/FLAGGED STORIES→/v1/stories/top, SYSTEM OVERVIEW→/v1/stats), `Initiate Deep Scan`→`/v1/check` (renders verdict into results panel)
- [x] `web/assets/js/main.js`: added `initMobileNav`, `initFabSearch`, `initEvaluatorStatus`, `loadEvaluatorStats`, `initInjection`, `loadExecutionLogs`, `initMonitoringDashboard`, `renderMonitorVerdict`, `loadFlaggedStories`, `loadSystemOverview`; `node --check` passes
- [x] Verified: no `href="#"` remains; all `<button>` elements have id/class wiring; HTML div/section balance OK across all 4 pages
- [x] Validation: `python -m pytest tests/ -q` → **125 passed, 0 failed** (was 121)
- [x] Post-pass bug fixes (found during analysis verification): removed duplicate `#mobile-nav` block in `web/index.html` (two elements shared the id) and duplicate `@app.get("/soon")` route in `api/main.py`; re-ran page tests + live uvicorn smoke test (`/soon` → 200) + full suite → 125 passed
- [x] Last three unwired controls closed out (see section above): evaluator `heuristic`/`threshold`, monitoring Strict toggle, `Ingest_Vol` slider — **133 passed, 0 failed**

**Exit check:** all buttons functional or routed to `/soon`; page tests green; docs updated

---

## Phase A — Housekeeping (target: clean tree + committed baseline)

- [x] A-1: Inspect `frontend/frontend/` and `web/web/`; diff vs parent copies; delete the duplicates (`git rm -r`)
- [x] A-2: Remove stray root npm artifacts (`node_modules/`, root `package.json`, `package-lock.json`) + gitignore `node_modules/`
- [x] A-3: Coverage artifacts — already gitignored (lines 23-27, 76-77) and untracked; no action needed
- [x] A-4: Merge change-set — already committed (git log: `merge done`, CI fixes, `arpan` branch). No action needed
- [x] A-5: Reconcile `TEAMMATES.md` — single canonical copy at root, tracked, no `docs/TEAMMATES.md` refs. Done
- [x] A-6: README references `.github/copilot-instructions.md` (line 195). Done
- [x] A-COMMIT: **Committed 2026-08-18** as `cleanup: remove duplicate frontends and stray npm files` (`0be4f10`) — includes deletions, `.gitignore`, PLAN/progress/todos updates, and `design.md`

**Exit check:** `git status` — clean after commit · `pytest -q` → 120 pass · progress.md updated

---

## Phase B — Honesty & Accuracy (decision gate B-1 first)

- [x] B-1: Decide TGN fate — **chose B-1b (rename label)** on 2026-08-18 (no trained TGN exists; rename is low-risk and honest). Reasoning recorded in progress.md
- [x] B-2: Implement chosen temporal-score path — renamed "TGNN Score"/"TGNN" → "Temporal Risk" in `dashboard/streamlit_app.py`; serializer docstring + README + design.md updated; test added (`test_temporal_inference_is_deterministic_heuristic`)
- [ ] B-3: Build content classifier (`models/train_classifier.py` → `models/trained/content_classifier.joblib`) + wire into `ContentScorer` with fallback
- [ ] B-4: Improve RAG verdict extraction (rules + optional Groq) + tests

**Exit check:** no overclaims in UI/API · classifier path ready (model or graceful fallback) · tests pass

---

## Phase C — ML Hardening

- [ ] C-1: Restore explicit ML config (`configs/ml_default.yaml`) + loaders
- [ ] C-2: Add Louvain clustering option in `actors/cluster.py` (networkx) + tests
- [ ] C-3: Write `scripts/benchmark_temporal.py` → `data/processed/temporal_benchmark.json`
- [ ] C-4: (optional) MuRIL embedding path behind feature flag
- [ ] C-5: (optional, needs approval) weighted SourceScorer

**Exit check:** explicit config · Louvain available (or deferred decision) · benchmark evidence exists

---

## Phase D — Delivery Polish

- [ ] D-1: Dockerize stack (`docker-compose.yml` + `Dockerfile` + `.dockerignore`)
- [ ] D-2: Verify React build pipeline (`npm install && npm run build` → fresh `dist/`)
- [ ] D-3: Full demo smoke test + screenshots under `docs/screenshots/`
- [ ] D-4: Update `docs/deployment.md` + README with the clean-machine runbook
- [ ] D-5: Final doc consistency sweep (counts, refs, paths)

**Exit check:** one-command demo · fresh React build served · docs consistent

---

## Final viva checklist (Phase D exit + §14 of PLAN.md)

- [ ] `git status` clean
- [ ] `pytest -q` ≥ 120 pass, 0 fail
- [ ] B-1 decision recorded; no overclaims
- [ ] Classifier ready or blocker documented
- [ ] Benchmark evidence citable
- [ ] Demo reproducible; screenshots captured
- [ ] All docs consistent
- [ ] `report_deepseek.md` findings fixed or accepted as known limitations

---

## Changelog

- **2026-08-18** — Added "Last-control wiring" section: backend `heuristic`/`threshold`/`strict` overrides on `/v1/check` + tests, evaluator + monitoring controls wired; suite at 133 passed.
- **2026-08-18** — Replaced the old Nitin-merge checklist (completed 2026-08-17) with the PLAN v2 active task tracker. Old checklist is preserved in git history and `docs/merge.md`.