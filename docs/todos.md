# Active Task Tracker (todos.md)

> **Last updated:** 2026-10-15
> **Source of truth:** `docs/PLAN.md` (v2 improvement roadmap)
> **Status legend:** `[ ]` open · `[x]` done · `[~]` in progress · `[!]` blocked
> **Live status:** `docs/progress.md`
> **Rule:** update this file immediately after completing a task. Never leave a finished task unchecked.

---

## Currently working on

- [x] **Commit the Phase B-3 → D-5 work-set** — committed as `d88b408`, tagged `phase-d-complete`, and pushed. Current `arpan` tip is `92f20ad` (matches `origin/arpan` in the local refs); full suite now 384 passed and CI coverage is 64.26%.
- [x] D-3: Full demo smoke test + screenshots — **complete 2026-09-26**. All four Compose services healthy; live smoke passed for every page, asset, and API route; screenshots captured in `docs/screenshots/` (`01-public-site.png`, `02-evaluator.png`, `03-monitoring-dashboard.png`).
- [!] External-source architecture: X connector and WhatsApp Business channel remain explicitly deferred until credentials, consent text, and budget ownership are provided; no private-message monitoring is claimed.
- [!] AWS showcase: deferred until the local Compose demo is proven and deployment ownership/budget approval is provided.
- [x] B-3: English content classifier trained on 40,383 rows (real 21,724 / fake 18,659); local artifact and CSV are Git-ignored. The local model loads, but `.dockerignore` excludes `models/trained`, so a clean Compose image falls back without the classifier. No clean Hindi claim-label training set is recorded; BharatFakeNewsKosh titles were unsuitable.
- [x] Classifier evaluation: held-out **accuracy 0.940 / macro-F1 0.940** (`data/processed/content_classifier_metrics.json`); the full suite now passes 384 tests.
- [x] CI upgrade: `.github/workflows/ci.yml` has Ruff lint, Python 3.11/3.12 tests with CPU torch and a 60% coverage gate, plus Compose configuration validation; pinned by `tests/test_ci_workflow.py`.
- [x] Coverage: raised **59% → 64.26%** via baseline, fetcher, and backfill tests; parked Twitter/Telegram modules remain untested by design.

### Immediate deliverable: mentor demo (2026-10-15)

Verified: the public page has a claim textbox and language selector; `/`, `/evaluator`, `/monitoring`, and `/v1/health` returned 200 through the in-process API test client. `/v1/check` accepts arbitrary text in its schema range (10–5,000 chars), not just seeded headlines. In a RAG-disabled smoke check, a fictional new claim was labelled `REAL` with no fact-check match; present the output as an experimental risk/verdict estimate, not ground-truth verification.

Step-by-step before the mentor session:
1. [ ] Start the local demo with `python run.py --seed-demo`; verify the printed URL/key and `/v1/health`.
2. [ ] Open `/` and check `/evaluator`; confirm the form submits and the returned explanation, confidence, and fact-check match (if any) are visible.
3. [ ] Pre-check two claims against an independently known source. Use one known fact-check match and one genuinely unfamiliar claim; explicitly point out when no match exists.
4. [ ] Open `/monitoring` and describe its records as the seeded/ingested story list (fifty `DEMO_STORIES` on a fresh `--seed-demo` run), not a large live social-media stream.
5. [ ] State the boundaries: heuristic temporal risk (not a trained TGN), English-trained classifier, limited/unavailable RAG in the Compose demo, and no accuracy guarantee for unseen claims.
6. [ ] If using Compose, first bring up Docker and confirm the container model/RAG limitations ~~; the current session could not run Docker because its daemon was unavailable~~ (resolved 2026-09-26 per line 183; daemon reachable, live stack verified healthy).

---

## Repository repair and verification (2026-09-26)

- [x] Repaired the corrupt git repository: `.git/refs/` was missing and `packed-refs` pointed at deleted objects. Recreated refs, backed up and cleared the stale `packed-refs`, fetched from origin, and restored `arpan` at `d34ea2f`. No history was lost.
- [x] Rebuilt `.venv311`, which was missing `fastapi`, `sqlalchemy`, `PyYAML`, `sentence-transformers`, `qdrant-client`, and `torch-geometric` (the suite previously stopped at 205 collected / 10 collection errors).
- [x] Fixed the heavy module-scope imports in `rag/ingester.py` and `rag/backfill.py` that made pure verdict/topic helpers unimportable without torch.
- [x] Fixed the dishonest `skipif` guards in `tests/ml/test_temporal_adapter.py` and `tests/ml/test_tgn_model.py` that reported PyG available when it was not.
- [x] Verified: `python -m pytest tests -q` → **337 passed, 0 failed, 12 warnings** in 70.26s. The previously documented "332 passed" was stale.
- [x] Completed D-3: proved the live Compose stack (4/4 services healthy) and captured `docs/screenshots/01-public-site.png`, `02-evaluator.png`, and `03-monitoring-dashboard.png` with `agent-browser`.
- [x] Added `*.heapsnapshot` plus local tool-state directories to `.gitignore`, removing 241 MB of Node heap dumps from the untracked set.
- [x] Updated `README.MD` to the verified count and the current Docker status.

---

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
- [x] A-5: Reconcile `TEAMMATES.md` — single canonical copy at `docs/TEAMMATES.md` (root copy absent), tracked. Done
- [x] A-6: README references `.github/copilot-instructions.md` (line 195). Done
- [x] A-COMMIT: **Committed 2026-08-18** as `cleanup: remove duplicate frontends and stray npm files` (`0be4f10`) — includes deletions, `.gitignore`, PLAN/progress/todos updates, and `design.md`

**Historical exit check:** `git status` — clean after commit · `pytest -q` → 120 pass · progress.md updated

---

## Phase B — Honesty & Accuracy (decision gate B-1 first)

- [x] B-1: Decide TGN fate — **chose B-1b (rename label)** on 2026-08-18 (no trained TGN exists; rename is low-risk and honest). Reasoning recorded in progress.md
- [x] B-2: Implement chosen temporal-score path — renamed "TGNN Score"/"TGNN" → "Temporal Risk" in the API-served monitoring/evaluator surfaces; serializer docstring + README + design.md updated; test added (`test_temporal_inference_is_deterministic_heuristic`)
- [x] B-3: Content-classifier training/serving path + graceful fallback — complete 2026-09-23; labelled dataset/model artifact still required
- [x] B-4: Improve RAG verdict extraction (rules + optional Groq) + tests — complete 2026-09-23

**Exit check:** no overclaims in UI/API · classifier path ready (model or graceful fallback) · tests pass

---

## Phase B execution update (2026-09-23)

- [x] B-3: Added `ContentClassifier` serving and `models/train_classifier.py` training entrypoint.
- [x] Precedence remains RAG → Tier-0 → classifier → heuristic; no public contract changed.
- [x] Data + artifact: `data/datasets/combined_train.csv` (English, 40,383 rows) and `models/trained/content_classifier.joblib` both exist; classifier wired into `ContentScorer` and verified end-to-end. Hindi data remains the only gap for full multilingual coverage.

---

## Phase B execution update (2026-09-23, continued)

- [x] B-4: Added normalized English/Hindi verdict rules, negation handling, ambiguous-item handling, and optional Groq fallback.
- [x] Removed global `ssl=False` bypasses from both fact-check ingestion and historical backfill connectors.
- [x] Validation: `tests/rag/test_ingestion.py` → **9 passed**.

---

## Phase C — ML Hardening

- [x] C-1: Restore explicit ML config (`config/ml_default.yaml`) + loaders — complete 2026-09-15
- [x] C-2: Add Louvain clustering option in `actors/cluster.py` (networkx) + tests — complete 2026-09-23
- [x] C-3: Bounded temporal benchmark script and evidence artifact — complete 2026-09-23; TGN smoke run underperforms baseline and remains research-only
- [!] C-4: Optional MuRIL embedding path deferred; current MiniLM path is the supported multilingual embedder
- [!] C-5: Optional weighted SourceScorer deferred because it would change frozen scoring behavior

**Exit check:** explicit config · Louvain available (or deferred decision) · benchmark evidence exists

### Phase C execution update (2026-09-23)

- [x] C-1: `config/ml_default.yaml` is present and the baseline/TGN entrypoints load it; entrypoint tests pass.
- [x] C-2: `detect_coordination(..., method="louvain")` now supports weighted NetworkX greedy modularity communities while the default remains connected components.
- [x] Validation: `tests/ml` → **31 passed, 2 skipped**; actor + coordination tests → **14 passed**; Python compilation passed.
- [x] C-3: Added bounded `scripts/benchmark_temporal.py`; generated `data/processed/temporal_benchmark.json` across 5 LOEO splits.
- [x] Evidence: bounded TGN Macro-F1 `0.180` vs baseline `0.489`; keep TGN research-only until a full validated run beats baseline.
- [!] C-4/C-5: Optional MuRIL and weighted SourceScorer work deferred by default; neither is required for the supported demo, and C-5 would alter frozen scoring behavior.

---

## Phase D — Delivery Polish

- [x] D-1: Dockerize stack (`docker-compose.yml` + `Dockerfile` + `.dockerignore`) — complete 2026-09-15
- [x] D-2: Verify canonical vanilla web assets and API-served routes — complete 2026-09-23
- [~] D-3: Full demo smoke test + screenshots under `docs/screenshots/` — local HTTP smoke passed; Docker/browser screenshot step blocked by environment
- [x] D-4: Update `docs/deployment.md` + README with the clean-machine runbook — complete 2026-09-23
- [x] D-5: Final doc consistency sweep (counts, refs, paths) — complete 2026-09-24; re-verified 2026-09-26 at **337 passed**

**Exit check:** one-command demo · canonical vanilla assets served · docs consistent

---

## Phase D execution update (2026-09-23)

- [x] D-1/D-2: Compose files, canonical vanilla assets, routes, structural tests, and 300s first-run health budget validated.
- [x] D-4: Deployment guide and README runbook updated.
- [x] D-3: live Compose stack verified and browser screenshots captured on 2026-09-26 — no withheld demo or screenshot claims remain.
- [x] D-5: Documentation consistency sweep complete; historical React/Streamlit references are labeled where retained and current counts are 384.

---

## Final viva checklist (Phase D exit + §14 of PLAN.md)

- [x] `git status` clean — committed as `d88b408` (tag `phase-d-complete`) and pushed to `origin/arpan`
- [x] `pytest -q` → **384 passed, 0 failed** (verified 2026-09-29)
- [x] B-1 decision recorded; no overclaims
- [x] Classifier trained (English, 40,383 rows) and wired into `ContentScorer`; Hindi data is the remaining multilingual gap
- [x] Benchmark evidence citable at `data/processed/temporal_benchmark.json`
- [x] Demo reproducible; screenshots captured (verified 2026-09-26 — Compose stack healthy, `docs/screenshots/` populated)
- [x] All current docs consistent; historical artifacts explicitly labeled
- [x] `report_deepseek.md` findings fixed or accepted as known limitations

---

## E — Demo-state deep analysis (2026-10-15, in progress)
- [x] E-1 Launch 3 parallel research agents: viewer-facing runtime trace / main-vs-arpan behavioral diff / ingested-volume quantification.
- [x] E-2 Synthesize findings into `docs/demo-state.md` (preset vs live vs variable, article counts, main→arpan improvements).
- [x] E-3 Verify live stack state (`docker ps`, endpoint spot-checks) to the extent possible without the host `.env` key.
- [x] E-4 Report demo-perspective verdict + showcase-readiness delta to user.

## F — Content scale-up + 100% completion (2026-10-15, in progress)
- [x] F-1 Scope data/train path + completion gaps (2 parallel agents).
- [x] F-2 Add demo seed stories (8 → 50, user-approved).
- [x] F-3 Train classifier on additional dataset(s). Ran 46,185-row retrain (PHEME weak supervision) → macro-F1 0.8941 vs 0.940 baseline: REJECTED per keep-rule, 0.940 model + metrics restored from .pre-pheme-bak. PHEME CSVs retained for future work; note: new test split contained weak labels so 0.8941 is not strictly comparable, but the clean-distribution model stands.
- [x] F-4 Close remaining PLAN deferred items (exit boxes ticked for all verified items; counts updated 384→387).
- [x] F-5 Full verification (suite + metrics + docs), commit + push. 387/387 green via split halves (325+62).

## Changelog

- **2026-09-28** — Committed the full uncommitted work-set (Phases B-3 → D-5) as `d88b408` and tagged `phase-d-complete`; added a `.gitignore` exception so `data/processed/temporal_benchmark.json` (C-3 evidence) is tracked; working tree clean; suite re-verified at **337 passed, 0 failed**. Pushed to `origin/arpan` on 2026-09-29.
- **2026-09-26** — Repaired the corrupt git repository (`.git/refs/` missing; no history lost, `arpan` restored at `d34ea2f`). Rebuilt `.venv311`. Fixed heavy module-scope imports in `rag/` and dishonest PyG `skipif` guards in `tests/ml/`. Verified suite: **337 passed, 0 failed**. Corrected the stale "332 passed" and "Docker daemon blocked" claims, then closed D-3 completely: live Compose stack healthy plus three browser screenshots in `docs/screenshots/`. Added `*.heapsnapshot` to `.gitignore` (241 MB of heap dumps). Flagged the full uncommitted/unpushed work-set as the top risk.
- **2026-09-24** — Completed delivery consistency sweep; full suite is 332 passed. Docker/browser live screenshot validation remains environment-blocked.
- **2026-09-23** — Completed C-3 bounded temporal benchmark; generated evidence and kept the underperforming TGN research-only.
- **2026-09-23** — Completed B-4 verdict extraction rules, optional Groq fallback, and fact-check feed TLS hardening; ingestion tests: 9 passed.
- **2026-09-23** — Completed B-3 classifier code path and training entrypoint; labelled dataset/model artifact remains an explicit blocker.
- **2026-09-23** — Completed Phase C-2: added weighted NetworkX Louvain clustering as an opt-in coordination method; default connected-components behavior remains unchanged. ML validation: 31 passed, 2 skipped.
- **2026-08-18** — Added "Last-control wiring" section: backend `heuristic`/`threshold`/`strict` overrides on `/v1/check` + tests, evaluator + monitoring controls wired; suite at 133 passed.
- **2026-08-18** — Replaced the old Nitin-merge checklist (completed 2026-08-17) with the PLAN v2 active task tracker. Old checklist is preserved in git history and `docs/merge.md`.