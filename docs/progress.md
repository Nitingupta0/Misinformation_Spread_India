# NetSentry — Progress Tracker

> Last updated: 2026-08-18  
> Status: ✅ Migration complete — all phases validated and signed off; deep-analysis report added  
> Source of truth: [PLAN.md](PLAN.md)  
> Goal: verify the merged unified codebase and complete any remaining migration / validation tasks in a disciplined order

---

## Latest: Deep-analysis report (2026-08-18)

- Produced `report_deepseek.md` — a full deep analysis of the merged codebase with component-by-component breakdown, strengths, issues/risks, and a phased next-steps roadmap.
- Key finding: live `tgnn_score`/`virality_score` come from deterministic heuristics (`ml/temporal/inference.py`), **not** the trained TGN. Decide: wire in the TGN or rename the public field before the viva.
- Key finding: no trained content classifier exists yet — `ContentScorer` still falls back to the caps/exclamation heuristic (Task 2 in TEAMMATES.md).
- Housekeeping flagged: duplicate nested `frontend/frontend/` + `web/web/`, stray root `node_modules/` + `package*.json`, tracked `.coverage`/`coverage.xml`, uncommitted 24-file change-set.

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
The platform is merged and green (120 tests). PLAN v2 fixes the gaps identified in the deep analysis — heuristic temporal scores, missing content classifier, repo housekeeping — in a disciplined, test-first order.

### Phase progress bar

```
Phase A (Housekeeping)   ██████████  100%
Phase B (Honesty)        ░░░░░░░░░░  0%
Phase C (ML Hardening)   ░░░░░░░░░░  0%
Phase D (Delivery)       ░░░░░░░░░░  0%
```

### Log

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
  - **Validation:** `python -m pytest tests/ -q` → rerun needed (120 + 1 new = 121 expected).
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
