# Active Task Tracker (todos.md)

> **Last updated:** 2026-08-18
> **Source of truth:** `docs/PLAN.md` (v2 improvement roadmap)
> **Status legend:** `[ ]` open · `[x]` done · `[~]` in progress · `[!]` blocked
> **Live status:** `docs/progress.md`
> **Rule:** update this file immediately after completing a task. Never leave a finished task unchecked.

---

## Currently working on

- [ ] Phase B-3: Build content classifier (dataset collection + model path)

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

- **2026-08-18** — Replaced the old Nitin-merge checklist (completed 2026-08-17) with the PLAN v2 active task tracker. Old checklist is preserved in git history and `docs/merge.md`.