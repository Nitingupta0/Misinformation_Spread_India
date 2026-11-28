# Active Task Tracker (todos.md)

> **Last updated:** 2026-11-28
> **Source of truth:** `docs/PLAN.md` (v2 improvement roadmap)
> **Status legend:** `[ ]` open · `[x]` done · `[~]` in progress · `[!]` blocked
> **Live status:** `docs/progress.md`
> **Rule:** update this file immediately after completing a task. Never leave a finished task unchecked.

---

## Currently working on

- [x] **Live verification round (2026-11-28)** — dev server brought up (`run.py --seed-demo`, 127.0.0.1:8000, degraded mode); public pages + `/v1/health` + `/v1/stats` 200; 50 demo stories seeded; authed API 200 with the demo key. H-7 reproduced live (server `.env` key `demo_self@2026` ≠ client `demo-key-2026` → 401) and resolved for the demo via shell-env `API_MASTER_KEY=demo-key-2026` (file untouched). One user-flagged verdict observation deferred (not investigated). No code changed.
- [x] **QA round (2026-11-28)** — full QA pass on `arpan` @ `be2e0a9` with the global qa-skills library: suite **473 passed / 0 failed**, coverage **63.08%** (gate 60%), static gates green, live smoke green. Verdict **GO (conditional)**. Report `docs/qa-report-2026-11-28.md`, context `.agents/qa-project-context.md`. No code changed.
- [x] **Commit the Phase B-3 → D-5 work-set** — committed as `d88b408`, tagged `phase-d-complete`, and pushed. Current `arpan` tip is `92f20ad` (matches `origin/arpan` in the local refs); full suite now 384 passed (superseded — current: 473) and CI coverage is 64.26%.
- [x] D-3: Full demo smoke test + screenshots — **complete 2026-09-26**. All four Compose services healthy; live smoke passed for every page, asset, and API route; screenshots captured in `docs/screenshots/` (`01-public-site.png`, `02-evaluator.png`, `03-monitoring-dashboard.png`).
- [!] External-source architecture: X connector and WhatsApp Business channel remain explicitly deferred until credentials, consent text, and budget ownership are provided; no private-message monitoring is claimed.
- [!] AWS showcase: deferred until the local Compose demo is proven and deployment ownership/budget approval is provided.
- [x] B-3: English content classifier trained on 40,383 rows (real 21,724 / fake 18,659); local artifact and CSV are Git-ignored. The local model loads, but `.dockerignore` excludes `models/trained`, so a clean Compose image falls back without the classifier. No clean Hindi claim-label training set is recorded; BharatFakeNewsKosh titles were unsuitable.
- [x] Classifier evaluation: held-out **accuracy 0.940 / macro-F1 0.940** (`data/processed/content_classifier_metrics.json`); the full suite now passes 384 tests (superseded — current: 473).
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
- [x] Verified: `python -m pytest tests -q` → **337 passed, 0 failed, 12 warnings** in 70.26s (superseded — current: 473). The previously documented "332 passed" was stale.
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
- [x] D-5: Documentation consistency sweep complete; historical React/Streamlit references are labeled where retained and current counts are 473.

---

## Final viva checklist (Phase D exit + §14 of PLAN.md)

- [x] `git status` clean — committed as `d88b408` (tag `phase-d-complete`) and pushed to `origin/arpan`
- [x] `pytest -q` → **384 passed, 0 failed** (verified 2026-09-29; superseded — current: 473)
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
- [x] F-4 Close remaining PLAN deferred items (exit boxes ticked for all verified items; counts updated 384→387; superseded — current: 473).
- [x] F-5 Full verification (suite + metrics + docs), commit + push. 387/387 green via split halves (325+62).

## G — Road-to-100 workstreams 3/4/5/6/7 (2026-10-16, in progress)
- [x] G-0 Analysis: 5 parallel research agents scope one item each (multilingual data, temporal-in-prod, research validation, KB depth, UI dead ends) against code + local data; synthesize into plan.
- [x] G-1 User approved per-item approach (all recommended paths, 2026-10-16): local-MT + gold slice; full TGN retrain with fake-label gate; E1-E4 bundle; compose ingester service; UI Tier 1.
- [ ] G-2 Execute approved items with tests + docs updates. Order: (a) KB count verify + E1 baseline re-run (background), (b) UI Tier 1 wiring, (c) temporal artifact/seam/calibration dev, (d) TGN full retrain (background, days), (e) MT subset + classifier retrain with F1 gate, (f) E2/E3, (g) backfill resume + compose service, (h) E4 covered by TGN retrain.
- [ ] G-3 Full verification, commit + push.
  - G-2a E1 done 2026-10-16: LOEO baseline re-ran clean (30 splits: 5 events × 6 windows). Best window time-30 macro-F1 0.4894 (matches committed claim 0.489); time windows 0.44–0.49 clearly beat count windows 0.30–0.33. Baseline reproduced, early-window thesis holds.
  - G-2b UI Tier 1 done 2026-10-16: evidence details in execution rows, live fusion weights, honest relabels/empty states, server checked_at, IMG.CHK + fake volumes + dead chips removed; `node --check` clean; pages/structure/api 96 passed.
  - G-2c BLOCKED→RESOLVED 2026-10-16: Docker Desktop started post-reboot; stack + ingester service up.
  - G-2d/e/f RESTARTED post-reboot 2026-10-16 (venv 3.11.9 OK, MT CSVs + NLLB cache intact): TGN + E2 + MT batch relaunched with -u, machine stays awake.
  - G-2e MT retrain DONE 2026-10-16: 41,883 rows → acc 0.9345, macro-F1 0.9341 (fake 0.9290/real 0.9392) vs 0.940 baseline → REJECTED per keep-rule (production stays 0.940 English-only; weak-language honesty rule stands). Temp artifacts kept local (gitignored). Item 3 closed as attempted+rejected unless rule relaxed.
  - G-2g DONE 2026-10-16: KB = 22,962 points live (supersedes stale probes). Compose `ingester` service added (6h loop, qdrant-gated, test-pinned); image built fresh; container netsentry-demo-ingester-1 UP. Item 6 (KB depth) live on continuous refresh.
  - G-2f E3 done 2026-10-16: fusion ablation (400 rows, seed 7, RAG off) → full 0.333, no_content 0.333, no_temporal 0.333, no_source 0.407, no_cross 0.712. no_cross gain is a single-source rescaling artifact (CrossSourceScorer returns 0.0 for <2 items by definition); sign of cross term verified intentional (disagreement→faker). NO weight change; fake recall comes from Tier-0/RAG floors, not fusion. Evidence in data/processed/e3_fusion_ablation.json.

## H — Crash-team handover log (2026-10-16 18:14, done 18:17)
- [x] H-0 Re-analyse approach + full repo via parallel evidence agents (approach/research track, runtime inventory, job-death forensics) — all 3 completed 2026-10-16.
- [x] H-1 Write root `log.md` for external senior crash team (zero-context primer + full situation + ruled-out causes + open questions + proposed next actions) — written + line-refs verified (tgn.py:241 single write, no no_grad/flush; e2 prints at 83-84).
- [x] H-2 Verify log.md claims against code, update progress.md, report done.

## I — Team analyses → proper fix (2026-10-16 18:31, in progress; next_1.md MISSING from repo, proceeding on next_2.md)
- [x] I-0 Setup: `logs/` dir + `.gitignore` + timestamped run log; next_2.md claims verified vs code (raw entities present in cache; fix placed in script).
- [x] I-1 E2 remediation: traces raw passthrough + feature-count assert + min_events>=2 filter + max_edges cap (wired through, default None) + flush logs; actor tests 14/14 green. Supervised E2 run pending (I-5 batch).
- [x] I-2 TGN remediation: no_grad eval + log1p targets + SmoothL1 + grad-clip 1.0 + per-combo tgn_partial.json resume + only_splits pilot flag + flush heartbeats + repo-absolute default paths. TGN tests green. (_to_device in-place judged non-issue on CPU; left as-is.)
- [x] I-3 Pilot: germanwings-crash 1-epoch pilot 6/6 (time 0.174/0.174/0.387, count 0.170/0.174/0.206); 5-epoch gate 6/6 → ALL combos 0.17-0.19 incl time=120 collapse 0.387→0.170 (6th combo count|50 = 0.179, landed with the orphan job — consistent). GATE FAILED — more epochs hurt; nowhere near 0.489 baseline. Full LOEO cancelled (would burn 8-12h to confirm).
- [x] I-4 Full TGN LOEO — CANCELLED per gate verdict (I-3): TGN F1 flat at ~0.17 regardless of epochs; baseline 0.489 stands. Production keeps honest heuristic per B-1. Remediation infra (resume/checkpoints/SmoothL1/no_grad) retained in tgn.py. **Hybrid head gate (2026-10-17):** sydneysiege 4 combos = 0.287/0.181/0.325/0.245 (mean 0.259) vs pure-graph 0.17–0.19 → hybrid adds real signal (~+40%) but still < baseline 0.489; full LOEO not worth 8–12h for a sub-baseline mean. Graph confirmed as auxiliary, not a replacement.
- [x] I-5 Verify: split-half suite 222+168 = **390 passed** (superseded — current: 473), coverage **63.62%** (gate 60%); docs section edits applied (progress.md J-round entry, approach.md 1B result, counts 387→390); commit on order.

## J — Continuation: stronger baseline model + req sync + supervision tooling (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] J-1 Stronger model on baseline features — **WON**. `scripts/baseline_stronger.py` reuses identical LOEO folds: centroid ref mean 0.3935 (best window 0.489); **logistic mean 0.6900** (+75%), **gb mean 0.6659**. Logistic wins every window (count=25 0.302→0.769, time=30 0.489→0.627, time=120 0.445→0.690; best fold ferguson count=50 0.925). Artifact `data/processed/baseline_stronger_metrics.json`. NOTE: predicts virality class, NOT veracity — advances approach.md 1B; production detector unchanged (honest heuristic per B-1).
- [x] J-2 Requirements sync: declared `psutil>=5.9` under new "Tooling (dev/ops)" section (imported by run_supervised.py). Investigated sentencepiece/sacremoses — no direct import anywhere in the tree (MT scripts use only transformers+torch), so NOT declared (adding them would be speculative). scipy is transitive via scikit-learn, no direct import → no action.
- [x] J-3 Built `scripts/run_supervised.py` (next_2.md §3.1): unbuffered child env, timestamped `flush=True` lines → `logs/<job>_<ts>.log`, 15s `psutil` tree-RSS poll, `logs/<job>_status.json` tombstone on all exits. Smoke-tested (ok→completed, fail→error_exit). `logs/` added to `.gitignore`; both new scripts added to the entrypoint import-guard test.
- [x] J-4 Verify: split-half pytest 222 + 168 = **390 passed** (superseded — current: 473), coverage **63.62%** (gate 60% reached). I-5 ticked here.
- [x] J-5 Docs section edits: progress.md J-round entry, approach.md Phase 1B verified result, PLAN/§I counts 387→390. (todos J-4/J-5 + I-5 ticked.)
- [x] J-6 Commit + push to `arpan` when green — `73b0ec8` (c683ff1..73b0ec8), in sync. 25 paths (incl. STATUS.md removal; team files next1.md/next_2.md left untracked).

## K — Virality model shipped to a live surface (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] K-1 `ml/temporal/virality.py` live predictor: `normalize_cascade_events` / `extract_cascade_features` (reuses `build_baseline_examples` → zero train/serve drift) / `load_model` (cached joblib) / `predict_virality` (probabilities + label + DISCLAIMER) / `model_info` / `load_benchmark`.
- [x] K-2 `scripts/train_virality_model.py`: LOEO benchmark (centroid vs logistic, identical folds) + final per-window logistic fit on ALL labeled threads → `models/trained/virality_logistic.joblib` + `data/processed/virality_benchmark.json` (overall_mean_macro_f1 centroid 0.3935 / logistic 0.6900 — reproduces J-1 exactly). Run via `scripts/run_supervised.py`: exit 0, 75.1 s, peak 1.76 GB; tombstone `logs/virality_train_status.json`.
- [x] K-3 `api/routes/virality.py`: `POST /v1/virality` (CASCADE events[] → forecast; 401 no key, 422 bad body/unknown window, 503 untrained) + `GET /v1/virality/benchmark` (both `Depends(rate_limited_key)`); registered in `api/main.py`. Deliberately separate from the veracity verdict — the response carries no `label`.
- [x] K-4 `tests/test_virality.py` — 10 tests, no skips (artifact is committed): artifact shape, predictor round-trip, empty-cascade/unknown-window ValueError, auth 401 / 422 / 200, honesty contract (`"label" not in body`), benchmark endpoint.
- [x] K-5 `/evaluator` 'Virality Research' panel: LOEO benchmark table (centroid vs logistic per window) + 'Live Cascade Probe' (paste JSON → forecast). `web/evaluator.html` + `web/assets/js/main.js` (`loadViralityBenchmark`, `initViralityDemo`, `renderViralityResult`); `node --check` clean. Model + benchmark whitelisted in `.gitignore`.
- [x] K-6 Docs + verify: split-half suite 222 + 178 = **400 passed**, combined coverage **64.86%** (gate 60%); docs edits (todos §K, progress.md K-round + header status, approach.md 1B shipped bullet, GUIDE.md route rows, PLAN counts 390→400). Commit on order.

## L — CI lint remediation (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] L-1 Root cause: CI Lint (ruff) red on three consecutive pushes (73b0ec8 J-6, 6cf8a2c, 9a3dc65). Repo-wide lint had not been run before those pushes, so it had been failing since J-6. 5 errors in 3 files: `ml/temporal/tgn.py:161` F401 unused `math`; `scripts/mt_batch.py:2` E401 multiple imports + `:3` F401 unused `Path`; `scripts/mt_probe.py:2` E401 multiple imports + `:2` F401 unused `sys`.
- [x] L-2 Fix: `uvx ruff@0.17.0 check . --fix` → 5 fixed, 0 remaining; re-check → `All checks passed!` (ruff 0.17.0 matches the CI pin). Verified safe: `py_compile` clean on all 3 files, `tests/ml/test_tgn_model.py` + `tests/test_script_entrypoints.py` → 10 passed.
- [x] L-3 Docs: this §L section + progress.md header status note.
- [x] L-4 Commit + push to `arpan`; confirm the Lint job is green via `gh run list`. (Committed `41efa8c`, pushed `9a3dc65..41efa8c`; run 39005090729 = completed/success in 1m29s — all jobs ✓.)

## M — Full repo + docs audit for 100% completion (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] M-1 Docs-vs-code drift audit — DONE. 33 drifts found (stale test counts 384/390/337/311/119 → 400; source counts 33/30 → 35/32; false "Louvain not implemented"; false "no Dockerfile"; `APIL.md`/`skills2use.md` non-existent; `configs/default.yaml` → `config/ml_default.yaml`; MuRIL framed as production). Verified-matching: fusion weights, thresholds, floors, RAG bands, coverage multipliers, 50 seeds, 14 ingester feeds, virality 0.690/0.3935, classifier 0.940.
- [x] M-2 Code/test/CI state audit — DONE. **400 passed / 0 failed / 0 skipped**; ruff clean; CI jobs lint+test(3.11/3.12, gate 60)+docker; all 122 `.py` compile; compose services all used; `arpan` in sync. Issues: `telethon`+`joblib` undeclared; `slowapi`+`alembic` unused; orphans `alerts/`, `require_internal_key()`, unwired `telegram_monitor.py`; `/v1/stats` unauthenticated (info).
- [x] M-3 100%-completion gap analysis — DONE. Phases A–D genuinely complete; distance to 100% concentrated in E (credentials/budget), D coordination de-saturation (unblocked), live-ingestion + model-in-image gaps (unblocked code), multilingual (data + policy).
- [x] M-4 Reconcile — DONE. 11 docs edited (GUIDE.md, README.MD, report.md, docs/{PLAN,TEAMMATES,demo-state,progress,project,report,report_deepseek,todos}.md), +108/−101, section-only. Verified: ruff clean; `tests/test_pages.py` + `tests/quality/test_structure.py` + `tests/ml/test_project_docs.py` → 68 passed. Residual 337/311 strings are dated historical records (2026-09-23/26/28 sections + Changelog), intentionally preserved.
- [x] M-5 Report — delivered to user (done-list + honest distance from 100%). Not committed yet (awaiting order).

## N — Pre-merge verification + live site bring-up (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] N-1 Baseline recon: tree clean at `a641a63` (only deliberately-untracked `next1.md`/`next_2.md`); `.venv311` = Python 3.11.9; model artifacts present locally (`models/trained/content_classifier.joblib`, `models/trained/virality_logistic.joblib`, `data/processed/virality_benchmark.json`); `netsentry-demo` stack up 24 h with `ingester` UNHEALTHY; trakplus stack holds host ports 3000/8000/5433/6379.
- [x] N-2 Repo-wide ruff (`uvx ruff@0.17.0 check .`) — `All checks passed!`
- [x] N-3 Full suite (split-half, `-o addopts="" -p no:cacheprovider`, `--cov-append` — dodges the Windows `0xC0000409` native flake): Half A 222 passed (37.9 s) + Half B 178 passed (173.7 s) = **400 passed / 0 failed / 0 skipped**; combined coverage **64.88%** (gate 60% reached). No crash.
- [x] N-4 Demo-fidelity decision (user-approved): the shipped image excluded `models/trained`, so a container ran the heuristic content scorer and `/v1/virality` 503'd. Fix: `.dockerignore` now ships the two trained heads (`models/trained/*` + `!…content_classifier.joblib` + `!…virality_logistic.joblib`; the 254 MB `pheme_cache.pkl` stays out). Also disabled the ingester's impossible HTTP healthcheck in `docker-compose.yml` (it is a batch loop, so the image's `/v1/health` probe could never pass). Both pinned by new asserts in `tests/test_docker_delivery.py` → 3 passed.
- [x] N-5 Rebuilt + restarted: image `2026-10-17 12:07:20` (2.87 GB), started with `$env:API_MASTER_KEY=demo-key-2026` so the frontend's built-in demo key matches (shell env beats `.env`; the disk `.env` is untouched). In-container check: `models/trained/content_classifier.joblib` (2517 B) + `models/trained/virality_logistic.joblib` (9276 B) + `data/processed/virality_benchmark.json` (26706 B) all present. All 5 services Up; the ingester is no longer `(unhealthy)`. Cold start is ~275 s (seeds 50 demo stories, then fetches MiniLM from HF).
- [x] N-6 Endpoint smoke on `http://localhost:8001` — all 200: `/v1/health` `status=ok postgres=up redis=up`; `/v1/check` without a key → 401, with a key → `label=UNVERIFIED conf=0.078` plus a fact-check match; `/v1/virality/benchmark` 200 with `model` non-null; `POST /v1/virality` (40 events over 80 s) → `virality_class=2 "high"`, `P(high)=0.989`, 14 features (models-in-image proven); `/v1/stats` `kb_fact_check_count=22978`; pages `/`, `/evaluator`, `/monitoring`, `/soon`, `/docs`, `/openapi.json`, `/assets/js/main.js` all 200.
- [x] N-7 Browser verification (agent-browser CLI, session `netsentry-52c210396934`; Playwright is not installed and was not needed): `/` claim checker filled + submitted → verdict panel rendered `UNVERIFIED` and `POST /v1/check 200`; `/evaluator` → `GET /v1/virality/benchmark 200`, SAMPLE → FORECAST_SPREAD → `POST /v1/virality 200` and the panel rendered `SPREAD_FORECAST: LOW (class 0)` / `P: low 0.734 · medium 0.246 · high 0.020` with the "not a truthfulness verdict" disclaimer; `/monitoring` → `/v1/health`, `/v1/stats`, `/v1/stories/top?n=85` all 200. Screenshots in `%TEMP%\opencode\site-*.png`.
- [x] N-8 Handed over: `http://localhost:8001`, key `demo-key-2026`; stack left running for the user's manual test.
- [x] N-9 Docs: this §N + the `progress.md` status line.

## O — Defect fixes + app/UX hardening (2026-10-17)
Standing rules: best-fit skills/MCP, 95%+ confidence or ask, step todos, section-only doc edits.
- [x] O-1 Diagnosis (skill: `diagnosing-bugs` — root cause before any fix):
  - [x] O-1a **Marathi misdetected as Hindi.** `nlp/language_detector.py:74-91` returns `"hi"` for ANY Devanagari text and does so BEFORE the hint is consulted (the hint is only read at step 3, line 98). Devanagari is shared by Hindi and Marathi (acknowledged in the line-23 comment), so an explicit `lang="mr"` is silently discarded and hint-less Marathi is mislabelled. Test gap: `tests/unit/test_nlp.py` + `tests/test_pipeline.py` cover Hindi/Bengali/Tamil/Telugu/Gujarati/Punjabi script detection but contain **no Marathi case**.
  - [x] O-1b **Tamil (and bn/te/gu) get no `coverage_warning`.** `LANG_COVERAGE_MAP["ta"]="partial"` (`config/settings.py:108`), but `_COVERAGE_WARNINGS` (`api/serializers.py:29-38`) defines only `weak`/`none` → `partial` maps to `None`. This contradicts `api/routes/check.py:7` ("a Tamil claim automatically receives its weak-coverage warning") and `api/main.py:66` (lists Tamil/Gujarati/Punjabi as warning languages).
- [x] O-2 Red-capable regression loop (tests written first and watched fail). Command: `pytest tests/unit/test_nlp.py tests/unit/test_serializers.py tests/test_api.py -q -o addopts=""` → **6 failed / 66 passed** (exit 1). Failures were exactly the new tests: `test_marathi_text`, `test_marathi_hint_wins_over_ambiguous_devanagari`, `test_marathi_coverage_is_weak`, `test_coverage_warning_set_for_partial_coverage`, `test_check_tamil_claim_gets_coverage_warning`, `test_check_marathi_claim_detected_as_marathi` (that one asserted `'hi' == 'mr'`). Two guard tests (`test_ambiguous_devanagari_without_hint_defaults_to_hindi`, `test_hindi_hint_still_hindi`) passed both before and after. 15 regression tests added across the 3 files.
- [x] O-3 Fixed `nlp/language_detector.py`: added `_MARATHI_CHAR_RE` (ळ U+0933) + `_MARATHI_MARKERS` (आहे/आहेत/आणि/मध्ये/नाही/साठी/झाले/त्यांनी/यांनी/प्रमाणे/करून/च्या/होणार/असल्याचा) + `_is_marathi(text)` (ळ, or ≥2 markers). Devanagari is now resolved as: Marathi-only evidence first, then an explicit `hi`/`mr` hint, then Hindi. `होते/होता/होती` were deliberately excluded (valid Hindi too).
- [x] O-4 Fixed the coverage-warning gap: added a softer `partial` entry to `_COVERAGE_WARNINGS` in `api/serializers.py` (Tamil/Bengali/Telugu/Gujarati) and updated the module docstring rule to `partial/weak/none`. Message-only — no confidence change (partial keeps its 0.90 multiplier).
- [x] O-4b Loop now GREEN: same command → **72 passed** (was 6 failed / 66 passed). No `[DEBUG-…]` instrumentation was ever added, so nothing to clean up.
- [x] O-5 Full suite (split-half + `--cov-append`) + repo-wide ruff. Three-way split so the Windows
  interpreter never takes the full-suite path: `tests/smoke tests/unit test_api test_pages test_pipeline
  test_rag test_virality test_plan_bridges` **239 passed** (169 s), `tests/ml tests/nlp tests/quality
  tests/blackbox tests/integration test_ci_workflow test_classifier_training test_docker_delivery
  test_script_entrypoints` **156 passed** (30 s), `tests/rag` **20 passed** (4 s) → **415 passed, 0 failed**.
  Combined coverage **65.04%** (TOTAL 3896 stmts / 1362 missed), well over the CI gate of 60%. `uvx
  ruff@0.17.0 check .` → `All checks passed!`. (The earlier 408 baseline + the 7 regression tests added this
  round = 415.)
- [x] O-6 Frontend audit (skill: `web-design-guidelines`, guidelines fetched from `vercel-labs/web-interface-guidelines`) across `web/*.html` + `assets/js/main.js` + `assets/css/style.css` (no `our-story.html` exists). Findings (correctness first):
  - **Correctness — dead/misleading data:** `monitoring.html:94-95` `#claims-scanned=50` + `#claims-scanned-label=SEEDED_STORIES` — confirmed DEAD (nothing writes them). `monitoring.html:90` `#feed-status "LIVE FEED ACTIVE"` never written. `main.js:310` weight key map uses `source`/`cross_source` but the API returns `source_credibility`/`cross_source_disagreement` → `evaluator.html:247,259` `#wt-source`/`#wt-cross` are **never updated** (permanently stale hardcoded 30%/15%). `index.html:127-188` fabricated recent-story cards (+`2H AGO`, `SYS_ID #88492-F`, vocab `LIKELY_FALSE/UNCLEAR`) persist whenever `/v1/stories/top` is empty or fails (`main.js:142-150` returns without clearing). `evaluator.html:119,134,151` hardcoded 14/33/30 shown as live when `/v1/stats` fails (`main.js:317` swallows). `main.js:214-226` can render `NaN`/`0.00`. `main.js:450` renders raw ISO instead of `Intl.DateTimeFormat`. `monitoring.html:64` offers `value="es"` (Spanish) which `LANG_COVERAGE_MAP` does not support → silent `none`-coverage penalty; label "ES-ES (LatAm)" is self-contradictory; options diverge from index's ENGLISH_UK/HINDI_IN/MARATHI_IN.
  - **a11y:** icon-only `#menu-btn` unlabelled on all 4 pages (index:37, evaluator:49, monitoring:36, soon:36); `index.html:254` `#fab-search` and `monitoring.html:78` `#strict-toggle` unlabelled; unassociated labels (index:81, monitoring:59,71); `#virality-input` (evaluator:294) and `#mon-input` (monitoring:124) have no label; async verdict panels lack `aria-live` (index:114, monitoring:146/151/160, evaluator:299/310). `focus:outline-none focus:ring-0` on index:77/82 + evaluator:172/180/190/294 out-specifies the global `:focus-visible` rule → no visible focus ring.
  - **Consistency:** `monitoring.html` has NO footer; `evaluator.html:318-322` footer is a `<div>` vs `<nav>` elsewhere; theme class differs (`index/evaluator/soon` = dark, `monitoring.html:3` = light); header status element id differs per page (`#api-status-text` vs `#sys-ok` vs unnamed `IN_DEV` on soon:34 so its status never updates); `soon.html:56` copy has a typo ("developement"). `text-on-background` is used on index:20/soon:18 but is **not defined** in the Tailwind config (others use `text-on-surface`). Duplicate Material Symbols `<link>` on index:8/13 and monitoring:8/11. `transition-all` used in HTML (index:21/128/149/170/256, evaluator:33, monitoring:20, soon:20).
  - **Clean (no issues):** no `div/span` click targets (all 10 listeners target real `<button>`); keyboard-operable; `prefers-reduced-motion` honored (`style.css:68`); `:focus-visible` defined (`style.css:15-18`); no `user-scalable=no`; viewport meta identical and correct on all 4 pages; only image is `assets/images/logo-mark.svg` with `alt` but no explicit width/height; no `onPaste`/`autoFocus`; `assistant.js`-free. `main.js:358` correctly labels `tgnn_score` as TEMPORAL_RISK (B-1b honesty held).
- [x] O-7 Applied the approved fixes across `web/` (subagent-applied from a precise spec, then reviewed line-by-line + verified: `git status` shows 13 files, +280/−103). Delivered: fusion-weight key map corrected to `source_credibility`/`cross_source_disagreement`; `—` fallbacks instead of hardcoded 14/33/30 when `/v1/stats` fails; `fmtNum()` guard so no `NaN`/fake `0.00`; `loadRecentStories()` now clears the fabricated cards and shows `NO_PROCESSED_STORIES_YET` on empty/error; `setBusy()` preserves the original button label; `Intl.DateTimeFormat` timestamps; `#claims-scanned` wired to the real row count (caption → `STORIES_TRACKED`); `#feed-status` wired to `/v1/health`; static cards re-vocabularised to FAKE/REAL/UNVERIFIED; monitoring footer added + evaluator footer converted to `<nav>`; `#api-status-text` standardised on all 4 pages and the contradictory static `ONLINE` badge removed; `text-on-background`→`text-on-surface`; duplicate Material Symbols link removed; evaluator title hyphen→pipe; soon copy typo fixed; `transition-all`→`transition`/`transition-colors`; `focus:outline-none focus:ring-0` removed so the global `:focus-visible` outline works again; unused anime.js removed; preconnects + `theme-color` added; monitoring tabs got `role=tablist`/`role=tab`/`aria-selected` + URL-hash deep-linking; CSS additions F1–F4 (scroll-margin-top, tabular-nums, touch-action/tap-highlight, overscroll-behavior). Menu/search/strict toggle got `aria-label`s; labels associated; async panels got `aria-live="polite" role="status"`.
  - Theme correction: the audit's premise that index/evaluator/soon were "dark" was **wrong** — `assets/js/tailwind-config.js` defines a single light palette (`background`/`on-primary` `#f7f5ed`, `surface` `#ffffff`, `on-surface`/`primary` `#10261f`, accent `secondary` `#d9893b`), with no `darkMode` and ZERO `dark:` utilities in any page, so the class attribute was inert. All four pages now carry `class="light"` and the added `html.dark { color-scheme: dark; }` rule was deleted (it would have rendered native selects/scrollbars dark against a light page). Appearance is unchanged from before this round; markup is now consistent.
- [x] O-8 More tests: a second **unseen** 28-check set
  (`%TEMP%\opencode\ns_testset2.py`, never used in any earlier round) run live against the rebuilt
  container → **28/28 passed**. Both defects proved fixed end-to-end: U02 hint-less Marathi `→ mr`,
  U04/U06/U07 Telugu/Bengali/Punjabi `→ te/bn/pa` (previously all leaked as `ta`). `probe_lang.py`
  (local detector vs `/v1/check?debug=true`) now agrees on all 7 samples: mr/ta/te/gu/bn/pa/hi — the
  local detector was always right; the leak was the cluster-representative's language winning in the
  serializer, now fixed by the explicit submitted-language precedence. Three harness bugs found and
  fixed during the run (not app bugs): `_req` always attached a key so "keyless" could never 401; a
  raised threshold makes FAKE *harder* so U15 needed a low threshold; the virality payload needed an
  ISO-8601 **string** `timestamp` + `user_id` (the earlier int/`platform`/`engagement` shape 422'd).
  Browser smoke: `agent-browser` does not persist a session across CLI invocations on this box, so the
  frontend checks are served by FastAPI `TestClient` + the live static-page assertions U23-U27 instead.
- [x] O-9 Docs: §O above + a new `§O Defect fixes + app/UX hardening (2026-10-17, arpan)` section in
  `docs/progress.md` (section-only appends; no rewrites).
- [x] O-10 Commit + push to `arpan`; confirm CI green. Committed as `0293dfe` (16 files, +410/−112)
  and pushed `3bed91a..0293dfe` to `origin/arpan`.

## P — Pre-merge analysis, CI/CD hardening + app-specific gates (2026-10-17)

Instruction this round: run another analysis pass first; if it finds nothing, commit and push to
`arpan`; update CI/CD *before* committing and make it more intense and specialised to this app so it
catches even small errors and issues; report once CI is green. Dark mode explicitly parked.

- [x] P-1 Two-axis `code-review` of the §O delta (`git diff 3bed91a...HEAD`, 16 files, +411/−112,
  commits `0293dfe` + `154d7bb`), run as two parallel sub-agents (Standards + Spec) so neither pollutes
  the other's context.
  - Standards axis, 1 real bug: `_DEVANAGARI_TOKEN_RE` = `[\u0900-\u097F]+` also swallows U+0964
    (danda) and U+0965 (double danda), which sit *inside* that block, so a sentence-final `आहे।`
    tokenised as the single token `आहे।`, missed the Marathi marker and fell through to the `hi`
    default. Verified directly: ASCII `.` → `mr`, danda → `hi`. Fixed by excluding U+0964/U+0965 from
    the character class.
  - Standards axis, 1 falsified claim: `updateHealthStatus` cannot clobber `/soon`'s `IN_DEV`
    placeholder, because `soon.html` never loads `main.js` (it ships only the CDN + config scripts).
    No edit made; the invariant is now locked by `tests/test_frontend_static.py` instead.
  - Spec axis, 11 findings. Triage: 4 real (the `es` option, two surviving focus-ring suppressors,
    the `STORIES_TRACKED` caption), 1 falsified (`#claims-scanned` *is* filled on load — `initMonitoring`
    calls `void loadFlaggedStories()` unconditionally), 4 were documentation/traceability gaps against
    the §O-1b/§O-4 wording (fixed in this section rather than in code), 2 were doc precision.
- [x] P-2 Danda regression test added to `tests/unit/test_nlp.py::TestDetectLanguage` (`… आहे।` → `mr`),
  and the now-misleading comment on the ASCII-dot sibling test corrected — the Standards axis had
  noted that only the ASCII full stop was covered.
- [x] P-3 `web/monitoring.html`: `value="es"` removed — Spanish is absent from `LANG_COVERAGE_MAP`, so
  the UI implied support while silently imposing the `none` multiplier and the "no fact-checker
  coverage" warning. The option set is now the eight graded languages (en/hi/ta/te/bn/mr/gu/pa).
  `focus:ring-0` on `#mon-lang` and `focus:outline-none` on `#mon-input` deleted, so the global
  `:focus-visible { outline: 3px solid #d9893b; }` actually applies — the §O-7 accessibility claim is
  now true rather than aspirational. Caption corrected `STORIES_TRACKED` → `STORIES_IN_VIEW`, because
  the number is the current `/v1/stories/top?n=` view size, not a lifetime total.
- [x] P-4 The two QA harnesses are committed as `scripts/qa/ns_testset2.py` and
  `scripts/qa/probe_lang.py`, so the §O "28/28 unseen" evidence is reproducible instead of living in
  `%TEMP%`. Both carry a header stating they need the live stack and are deliberately not run in CI
  (no live stack there); `scripts/qa/*_results.json` is gitignored. U23 follows the new caption, and
  `probe_lang.py` no longer hardcodes an absolute Windows path (it derives the repo root from
  `__file__`).
- [x] P-5 New `tests/test_frontend_static.py` — 36 app-specific static-contract tests that need no
  server, no network and no JS engine: every local asset reference resolves on disk, ids are unique per
  page, every `label[for]` has a target, every icon-only button carries `aria-label`, all 37 ids
  `main.js` looks up exist somewhere, pages opt into the light palette, no page uses a `dark:` utility
  while `tailwind-config.js` defines no `darkMode`, no page suppresses the focus ring, every
  `#mon-lang` option is a graded language, and `/soon` stays a standalone placeholder. This file alone
  would have caught all three P-3 fixes.
- [x] P-6 Ruff widened from `["E4","E7","E9","F"]` to
  `["E4","E7","E9","F","W","B","C4","RET","SIM","S","RUF100"]` with a documented ignore list (`E402`,
  `B008`, `S101`, `S104`, `S301`, `S310`, `S311`, `S603` — each with an inline reason). Sweep: 13
  `B905` + 43 other autofixes + 1 `SIM117`, then 30 hand edits — `B904` `raise … from exc`/`from None`
  in `check.py`/`stories.py`/`virality.py`/`run_supervised.py`; `S110`/`SIM105` bare
  `try/except/pass` replaced with `contextlib.suppress` or a `logger.debug`
  (`audit_log.py`, `redis_cache.py`, `knowledge_base.py`, `fetcher.py`, `run_supervised.py`); `SIM115`
  bare `open()` wrapped in `mt_batch.py`/`mt_probe.py`; plus `C416`, `B007`, `C408` in tests/scripts.
  The `strict=False` the `B905` autofix inserted was kept everywhere except `ml/eval/metrics.py`, where
  all 7 sites became `strict=True` (predictions vs labels — a length mismatch there is unambiguously a
  bug). `uvx ruff@0.17.0 check .` → `All checks passed!`.
- [x] P-7 CI/CD rebuilt as six gated jobs in `.github/workflows/ci.yml`, cheapest-first, every job
  depending on `lint`: `lint` (ruff) → `syntax` (`compileall` over `$APP_SOURCES`) · `security`
  (`uvx --python 3.11 bandit@1.8.6` at medium severity and above; `B104`/`B301`/`B403` skipped with
  comments explaining why) · `frontend` (`node --check` on both browser scripts + the static-contract
  tests, installing only pytest because that file needs no application dependencies) · `test` (3.11 and
  3.12, smoke run, then the full suite with the 60% gate, `--cov-report=xml`, codecov, now also
  `--strict-markers` so a typo'd marker fails instead of silently deselecting a test) · `docker` (build,
  `docker compose config`, then the image is asked to `compileall` its own baked source and to prove all
  seven frontend assets exist). One workflow-level `APP_SOURCES` env keeps the three source-scanning
  gates in step, and `tests/test_ci_workflow.py` grew 9 tests locking the whole thing in — including one
  that fails if an `APP_SOURCES` entry stops existing in the repo. Bandit context: 11 findings before
  the lint sweep, all reviewed benign (`B301`/`B403` are pickle on self-trained artefacts, `B104` is the
  container's required `0.0.0.0` bind); after the sweep only two Low `B101` asserts remain, which is why
  the gate sits at medium severity.
- [x] P-8 Doc precision: `README.MD:165` "weak-language honesty" now names Tamil, Telugu, Bengali,
  Marathi, Gujarati *and* Punjabi (it under-reported the warning set), and §O-2's "8 regression tests"
  is corrected to 15.
- [x] P-9 Verification: `uvx ruff@0.17.0 check .` clean; **461 passed, 0 failed** (276 + 165 + 20) with
  combined coverage **65.16%** (3892 stmts / 1356 missed) against the 60% gate. The three-way split is
  the documented workaround for the intermittent Windows `0xC0000409` native crash on single-process
  coverage runs. Focused run: `pytest tests/test_ci_workflow.py tests/test_frontend_static.py
  tests/quality -q` → 120 passed.
- [x] P-10 Docs: this §P plus a `§P` section in `docs/progress.md` (section-only edits, no rewrites).
- [x] P-11 Commit + push to `arpan`; confirm the CI run is green.
  - `7e1dd7d` (fix + gates), `a5b2f87` (docs), `b7ff20a` (frontend job conftest
    fix). Pushed `154d7bb..b7ff20a`.
  - Run 39019686020 failed on the new `Frontend contract` job only: the job
    installs pytest alone, but `tests/conftest.py` imports `sources.fetcher`
    (aiohttp) at module scope and registers an autouse embedder fixture, so
    collection died with `ModuleNotFoundError: No module named 'aiohttp'`
    (exit 4). Fixed with `--noconftest`; `tests/test_frontend_static.py` uses no
    fixtures. A new test in `tests/test_ci_workflow.py` pins the flag.
  - Run 39019893797 on `b7ff20a` is green: Lint (ruff)=success,
    Syntax (compileall)=success, Security (bandit)=success,
    Frontend contract=success, Docker (build + compose validation)=success,
    Test (Python 3.11)=success, Test (Python 3.12)=success.
- [ ] P-12 Parked by explicit user instruction: dark mode. `tailwind-config.js` still defines a single
  light palette and no `darkMode` key; a real dark theme is separate design work.

## Q — Branch integration: merge `origin/main` into `arpan` (2026-10-17)

Instruction this round: go through both `arpan` and `main`, understand them properly, and merge with
senior-team protocol; use the best-fit skills for the job; ≥95% confidence before any change else ask;
step-by-step todos; docs kept current with section-only edits.

- [x] Q-1 Recon of both branches (`git-advanced-workflows` + `graphify`; a knowledge graph of this repo
  already exists in `graphify-out/graph.json` from an earlier run).
  - `git fetch --all --prune`. Heads: `origin/main` = `563c4e8`, `origin/arpan` = `962f7df`,
    `origin/Nitin` = `ca5b46b`; there is no local `main`.
  - `git merge-base origin/main origin/arpan` = `d34ea2f` (2026-08-18). `git merge-base --is-ancestor`
    returns exit 1 **in both directions**, so the earlier recorded note — "`arpan` is a strict superset
    of `origin/main`; a merge would fast-forward with zero conflicts" — was **wrong**. The branches had
    diverged: 30 commits on `arpan`, 6 on `main`. A real merge is required.
  - The six main-only commits are PR #1, PR #2, PR #3 (Nitin), a Nitin→main sync, and
    `448156b`/`8dc30c8` from `ngupta3_be23@thapar.edu`. The PRs labelled "from arpan" are not ancestors
    of today's `arpan` — the branch was evidently reset from `d34ea2f` at some point.
- [x] Q-2 Conflict pre-flight before touching anything:
  `git merge-tree --write-tree --name-only origin/arpan origin/main` → exit 0, tree `c7054c9` →
  textually conflict-free. Three files are modified on *both* sides, so those were reviewed by hand
  instead of trusting the auto-merge:
  - `config/sources.py` — main added per-feed dead-source annotations and one real fix
    (`hindustan_times` RSS URL); arpan dropped the now-unused `field` import and added the two
    `newschecker_en`/`newschecker_hi` Tier-0 fact-checker sources. Disjoint regions, both retained.
  - `rag/backfill.py` — main raised `max_rss_pages` 50 → 2000 and added seen-ID pagination guards;
    arpan moved the heavy `sentence_transformers`/`qdrant_client` imports behind `TYPE_CHECKING` and
    dropped `ssl=False` from the connector. Both retained.
  - `docs/deployment.md` — main added one Services-table row for the new ingester; arpan rewrote the
    file around the local Compose demo. Both retained.
  - Main's delta since the merge-base is 4 files, +298/−13 (the new `rag/general_ingester.py` is +274 of
    it); arpan's is 131 files, +48516/−1287. `general_ingester.py`'s imports
    (`extract_topic_tags`, `_item_id` from `rag/ingester.py`) were verified to still exist on arpan.
- [x] Q-3 Merge executed behind a safety branch: `backup/arpan-pre-merge` at `962f7df`, then
  `git merge origin/main` (ort strategy) → `805d71c`. Nothing on either side was dropped, proven by diff:
  `origin/arpan..HEAD` equals main's 4-file delta, and `origin/main..HEAD` equals arpan's 131-file
  footprint.
  - The four `logo-*-dark/light.png` files exist only on `main` because arpan's redesign deleted them
    (it ships `assets/images/logo-mark.svg`). The merge keeps arpan's deletion and no page references a
    missing asset — checked across all four pages.
- [x] Q-4 Post-merge gates and the two adaptations the merge required.
  - The §P ruff select flagged three findings in main's never-linted `rag/general_ingester.py`:
    `F401` unused `typing.Optional`, `B905` `zip()` without `strict=`, `RET505` else-after-return.
    Autofixed with the §P posture — `strict=False`, preserving existing truncation semantics.
  - Import smoke on the merge result: the module imports, `GENERAL_NEWS_SOURCES` builds from arpan's
    config (5 Tier 1 + 1 Tier 1.5 + 12 Tier 2), `extract_topic_tags`/`_item_id` resolve.
  - The suite caught one real integration defect: `tests/rag/test_backfill.py` handed main's new guard a
    bare `object()`, while production `fetch_wp_page` always returns a `FactCheckItem`, so
    `all(it.id in seen_ids …)` raised `AttributeError`. The stale double was made realistic **and a new
    test was added to lock main's previously-unverified pagination-stall guard**: a page composed
    entirely of already-seen ids must stop the walk.
- [x] Q-5 Verification: `pytest tests/rag -q` → **21 passed**;
  `uvx ruff@0.17.0 check .` → `All checks passed!`; three-way split with the CI coverage flags →
  **463 passed, 0 failed** (276 + 166 + 21), combined coverage **62.84%** (4029 stmts / 1497 missed)
  against the 60% gate.
- [x] Q-6 Commit + push to `arpan`: `805d71c` (the merge) and `ba1c420` (the two adaptations); pushed
  `962f7df..ba1c420`. `arpan` is only ever added to, never rewritten.
- [x] Q-7 Open the PR `arpan` → `main` following the repo's own precedent (PRs #1–#3), let the PR CI run
  green, then merge. `main` carries no branch protection.
  - PR #4 (https://github.com/Nitingupta0/Misinformation_Spread_India/pull/4) opened with the merge
    already on the branch. Run 39021222500 on the PR: all seven jobs success.
  - Merged at 2026-10-17T09:29:44Z as `5cedb79` "Merge pull request #4 from Nitingupta0/arpan". Run
    39021338376 on `main`: all seven jobs success.
  - Local `arpan` was then fast-forwarded to the merge (`24db8a8..5cedb79`), so `arpan` and `main` now
    agree. `backup/arpan-pre-merge` (`962f7df`) is kept as the pre-merge safety ref.
- [x] Q-8 Docs: this §Q plus a matching `§Q` section in `docs/progress.md`, and a correction of the
  stale "strict superset / fast-forward" claim recorded in the §O section of that file.

## R — Independent adversarial compliance audit + deliverable (2026-10-17)

Full adversarial audit of the shipped stack, run as a harsh external reviewer, with the complete evidence
set written to `output_merged.md` at the repo root for the compliance team.

- [x] R-1 Provenance first: the running container was **not** the merged artifact (it predated the merge —
  `rag/general_ingester.py` was absent from the image and `nlp/language_detector.py` hashed
  `b6d90a60be934a43` instead of `4a8a3ec28b8b837b`) yet `GET /v1/health` reported `ok/up/up`. Rebuilt from
  `7208904` via `docker compose build app` (pip layer cached, only `COPY . ./` invalidated, 25.3 s) and
  `docker compose up -d app`; container image `sha256:0bbc2821...`, healthy after 241 s. Provenance then
  proved by hashing seven in-container files against the working tree — **7/7 matched HEAD**.
- [x] R-2 Unseen corpus authored for the audit (never the repo's demo stories): 8 languages
  (en, hi, mr, ta, te, bn, gu, pa) x 8 real-life misinformation archetypes x 2 variants = 128, plus
  10 language-hint-precedence, 41 adversarial, 40 contract/auth/header and 14 consistency cases =
  **232 cases**, seed `20261017`, executed 2026-10-17T11:32:30Z.
- [x] R-3 Headline defect: degenerate input is reported as false with fabricated corroboration —
  `"a"x5000`, a twelve-emoji string and a 300x repeated Hindi particle all returned **FAKE at confidence
  exactly 0.7**, each citing the same unrelated Telugu fact-check. 64 of 128 corpus claims were labelled
  FAKE (ta 16, te 16, pa 16, bn 14, gu 2; none in en/hi/mr) at the same constant 0.7, while the ingester
  path emits FAKE at 0.85 for the same verdict class.
- [x] R-4 Caller-controlled metadata: `lang=qq` is echoed back verbatim as the verdict language, English
  text sent with `lang=ta` is reported as Tamil, and ordinary English ("The main reason to check this
  claim is that the source is unknown to us.") is silently classified `hi-Latn`.
- [x] R-5 Public-feed content injection proven end to end (`inject_test.py`): a submission carrying
  `AUDIT-FEED-INJECTION-MARKER` is served by `GET /v1/stories/top?n=100`, because the feed ranks by fake
  score and any ta/te/pa text scores FAKE 0.7.
- [x] R-6 Boundary and abuse controls: rate limiting never engaged (45 rapid sequential + 24 concurrent ->
  all HTTP 200, zero 429); `GET /v1/stats` answers unauthenticated and publishes `thresholds` and fusion
  weights plus the raw internal keys `factcrescendo`/`newschecker`; `/docs` and `/openapi.json` are public;
  no CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy or HSTS.
- [x] R-7 Verified strengths recorded for balance: 128/128 correct language detection with the
  coverage-honesty warning correct in every case, exact validation bounds (text 10-5000, url <=2000,
  lang <=8, n 1-100, threshold 0-1), no mass assignment, fail-closed auth, no wildcard CORS, path traversal
  blocked, and **zero 5xx / zero stack traces across all 232 cases**.
- [x] R-8 Findings register: **31 findings — CRITICAL 1 / HIGH 8 / MEDIUM 14 / LOW 8** — each with evidence,
  reproduction, impact and recommendation, plus an 11-item documentation-drift register and a 20-point
  sign-off checklist.
- [x] R-9 Deliverable: `output_merged.md` (repo root, 199,991 chars; appendices A-J include the full
  232-case ledger with verbatim inputs and raw request/response bodies) and a standalone `om_repro.py`
  that reproduces the three headline findings in one run.
- [x] R-10 Limitation disclosed honestly: no pixel/DOM browser pass was possible — `agent-browser open`
  hangs even on `about:blank` (a host launch/CDP fault, not an application fault), so the user journeys
  were verified through the 232-case API harness, line-level `main.js` review and static markup
  inspection. Report section 2.4 states this and marks affected findings `[not browser-verified]`.
- [x] R-11 Blocker: reading the repository `.env` was **BLOCKED** by the CC Safety Net rule
  `secret.basename.env`; the audit worked from the container's effective `API_MASTER_KEY` instead and no
  workaround was attempted. Side finding (H-7): the client hardcodes `demo-key-2026` while the runtime
  master key is `demo_self@2026` and `api_keys` holds 0 rows, so the shipped dashboard cannot authenticate.

## S — Peer-review response: P0 fixes (NEW-1 / C-1 / NEW-2 / M-5) (2026-10-17)

Response to the independent dev-team audit brief (a peer review of `output_merged.md`).

- [x] S-1 **NEW-1 (CRITICAL) — wrong record returned. Confirmed and fixed.** Root cause proven in code and live: `pipeline.process_item` reuses an already-scored cluster when a submission is a near match (`CHECK_MATCH_SIMILARITY_THRESHOLD = 0.70`, `pipeline.py:51`), adopting that cluster's `cluster_id` and prepending its items; `StoryCluster.representative` is the highest-credibility item (user submissions all share 0.30, so `max` returns the *stored* item), and `api/serializers.py` returned `id=result.cluster_id` / `headline=result.headline` — another caller's text. Proof: `sha256("check:" + "A"*20 + "\x00" + "B"*20)[:16] == f7a51e2628bcf8c7`, the id returned to five *other* submissions; a natural Hindi claim also came back with the preceding English caller's id and headline. Fix: `/v1/check` now returns the caller's own `id` (`sha256("check:"+text)[:16]`) and own `headline`, and exposes the reused cluster as a new `cluster_id` field (`to_public(..., submitted_id=, submitted_headline=)`; `check.py` passes `item_id`/`item.title`). The feed (`/v1/stories`) keeps cluster identity by design.
- [x] S-2 **C-1 / M-5 (CRITICAL) — degenerate input produced FAKE + an unrelated citation.** Fix: an input-validity gate in `api/routes/check.py` (`_input_rejection_reason`) rejects control characters (except tab/newline/CR), fewer than 3 distinct letters, or ≥5 tokens with a unique-token ratio < 0.2, returning **HTTP 422 `{"detail": "INSUFFICIENT_INPUT: …"}`** with no verdict, no citation and nothing persisted (which also removes the silent NUL-byte persistence failure). Covered inputs: `"a"*5000`, `🚨*12`, `है*300`, `"A"*20+NUL+"B"*20`.
- [x] S-3 **NEW-2 (HIGH) — resubmission shifted its own score.** Fix: `_unique_source_items()` in `models/detector.py` collapses duplicate sources by `(source_key, name, tier)` before `SourceScorer`/`CrossSourceScorer` scoring (kills the 0.092 → 0.093 drift; a single submission is unchanged), and `api/serializers.py` de-duplicates the public `sources` list by `(name, tier)` and caps it at 10 (was 65 entries with 56 identical).
- [x] S-4 **H-3 re-rated: rate limiting VERIFIED WORKING (original finding dismissed).** The original probe was invalid — it used the master key (tier `partner`, 10,000 req/min, exempt), and invalid keys are rejected 401 by auth before the limiter counts. Retest with a temporary `rate_limit_per_minute = 5` key: 12 rapid requests → `{200: 5, 429: 7}` in 0.9 s with `Retry-After: 60`. The temporary `api_keys` row was deleted afterwards (`api_keys` back to 0 rows).
- [x] S-5 **Tests:** `tests/test_api.py` `TestCheckSubmittedIdentity` + `TestDegenerateInputRejected` (4 parametrised), `tests/unit/test_serializers.py` `TestSubmittedIdentity` (3), `tests/test_pipeline.py` `TestSourceDeduplication` (2). Targeted run: **88 passed, 13 warnings** (`pytest tests/test_pipeline.py tests/unit/test_serializers.py tests/test_api.py`).
- [ ] S-6 Remaining brief items (P1/P2): H-1 hint containment (`lang` closed enum → 422), H-5 language-filtered retrieval + similarity floor before citation, H-2 Hinglish marker list, NEW-4 seed-data flagging, M-1/M-2 score contract, H-4/H-7/H-8, M-14/NEW-3 public payload allow-list, §5 hardening headers, §6 low items.

## Changelog

- **2026-11-28** — Live verification round: dev server brought up (`run.py --seed-demo`, 127.0.0.1:8000, degraded). Public pages + `/v1/health` + `/v1/stats` 200; **50 demo stories** seeded; authed API 200 with the demo key. **H-7 reproduced live** — server `.env` key (`demo_self@2026`) ≠ client constant `demo-key-2026` → 401 on `/v1/stories/top` and `/v1/check`; resolved for the demo by launching with `API_MASTER_KEY=demo-key-2026` (shell env overrides `.env`; file untouched). One user-flagged verdict observation left open (per user direction). No code changed.
- **2026-11-28** — QA round: full QA pass on `arpan` @ `be2e0a9` with the global qa-skills library (`qa-project-context`, `api-testing`, `release-readiness`, `coverage-analysis`). Suite **473 passed / 0 failed**; coverage **63.08%** (gate 60%); ruff / bandit / compileall / compose green; smoke 31; frontend contract 36; live smoke green (auth fail-closed, degenerate input → 422). Verdict **GO (conditional)**. Added `.agents/qa-project-context.md` + `docs/qa-report-2026-11-28.md`. No application code changed.
- **2026-11-28** — Doc-refresh round: swept "current" pass-count/coverage claims across tracked docs to the re-measured values (**473 passed, 0 failed**; coverage **63%**, gate 60%), after the post-migration re-run. Updated `README.MD`, `GUIDE.md`, and `docs/{PLAN,TEAMMATES,demo-state,progress,report,report_deepseek,todos}.md`; dated historical round records preserved (M-4 convention). No code changed; suite green.
- **2026-09-28** — Committed the full uncommitted work-set (Phases B-3 → D-5) as `d88b408` and tagged `phase-d-complete`; added a `.gitignore` exception so `data/processed/temporal_benchmark.json` (C-3 evidence) is tracked; working tree clean; suite re-verified at **337 passed, 0 failed**. Pushed to `origin/arpan` on 2026-09-29.
- **2026-09-26** — Repaired the corrupt git repository (`.git/refs/` missing; no history lost, `arpan` restored at `d34ea2f`). Rebuilt `.venv311`. Fixed heavy module-scope imports in `rag/` and dishonest PyG `skipif` guards in `tests/ml/`. Verified suite: **337 passed, 0 failed**. Corrected the stale "332 passed" and "Docker daemon blocked" claims, then closed D-3 completely: live Compose stack healthy plus three browser screenshots in `docs/screenshots/`. Added `*.heapsnapshot` to `.gitignore` (241 MB of heap dumps). Flagged the full uncommitted/unpushed work-set as the top risk.
- **2026-09-24** — Completed delivery consistency sweep; full suite is 332 passed. Docker/browser live screenshot validation remains environment-blocked.
- **2026-09-23** — Completed C-3 bounded temporal benchmark; generated evidence and kept the underperforming TGN research-only.
- **2026-09-23** — Completed B-4 verdict extraction rules, optional Groq fallback, and fact-check feed TLS hardening; ingestion tests: 9 passed.
- **2026-09-23** — Completed B-3 classifier code path and training entrypoint; labelled dataset/model artifact remains an explicit blocker.
- **2026-09-23** — Completed Phase C-2: added weighted NetworkX Louvain clustering as an opt-in coordination method; default connected-components behavior remains unchanged. ML validation: 31 passed, 2 skipped.
- **2026-08-18** — Added "Last-control wiring" section: backend `heuristic`/`threshold`/`strict` overrides on `/v1/check` + tests, evaluator + monitoring controls wired; suite at 133 passed.
- **2026-08-18** — Replaced the old Nitin-merge checklist (completed 2026-08-17) with the PLAN v2 active task tracker. Old checklist is preserved in git history and `docs/merge.md`.