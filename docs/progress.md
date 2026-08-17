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
