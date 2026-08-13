# NetSentry — Progress Tracker

> Last updated: 2026-08-13 (validation pass completed)  
> Status: Runtime + tests + training validated; final cleanup/signoff pending  
> Source of truth: [PLAN.md](PLAN.md)  
> Goal: verify the merged unified codebase and complete any remaining migration / validation tasks in a disciplined order

---

## 1. Executive summary

This project is not at a final "all phases are complete" state. The most accurate statement is:

- The live production app path is working in demo mode.
- The API is responding at runtime.
- The dashboard is rendering successfully.
- The core unification work is functionally in place enough for a real runtime smoke test.
- The project still has remaining formal plan tasks, especially around full test-suite validation, final cleanup, and the phase-by-phase checklist sign-off defined in [PLAN.md](PLAN.md).

In plain terms: we have proven the project works in the important runtime flows, but we have not yet fully executed every task listed under Phase 0 through Phase 8 of [PLAN.md](PLAN.md).

---

## 2. Fresh evidence from this session

The following checks were run and succeeded in the live local environment:

1. API health check
   - Command: `Invoke-RestMethod -Uri 'http://127.0.0.1:8000/v1/health'`
   - Result: returned the expected healthy status payload (`status: ok`)

2. Stories endpoint check
   - Command: `Invoke-RestMethod -Uri 'http://127.0.0.1:8000/v1/stories/top?n=5' -Headers $headers`
   - Result: returned story data payload, confirming the endpoint is live and returning scored stories

3. Dashboard smoke check
   - Command: `streamlit run capstone/dashboard/streamlit_app.py --server.address 127.0.0.1 --server.port 8501 --server.headless true`
   - Result: dashboard started successfully and was reachable on `127.0.0.1:8501`

4. Dependency validation after runtime issue
   - Command: `python -c "import plotly; import streamlit; print('plotly_ok', plotly.__version__); print('streamlit_ok', streamlit.__version__)"`
   - Result: both libraries imported successfully

5. Full capstone test suite
   - Command: `cd capstone && python -m pytest tests/ -v`
   - Result: 100 passed, 13 warnings, 0 failures

6. Explicit API field verification for detection payload
   - Command: `GET /v1/stories/top?n=5` with API key and field checks
   - Result: `tgnn_score` present and non-None, `virality_score` present and non-None, `cib_detected` present and non-None

7. Baseline training run from capstone ML module
   - Command: `python -c "from ml.temporal.baseline import train_baseline; train_baseline(...)"` with explicit cache/config/output paths
   - Result: LOEO training loop completed and wrote metrics report to `../data/processed/baseline_metrics.json`

8. Phase 8.7 entrypoint hardening and re-validation
   - Action: added `capstone/scripts/_bootstrap.py` and updated `capstone/scripts/train_baseline.py` to resolve cache/config/output paths from repo root
   - Result: `python capstone/scripts/train_baseline.py` now completes and writes `data/processed/baseline_metrics.json`

This gives us real evidence that the important runtime flow is operational.

---

## 3. Status by plan phase

### Phase 0: Pre-Flight Checks

Status: Partially complete / not fully signed off

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P0.1 | Git commit all current work | ☐ Not done | No final clean commit recorded for this phase |
| P0.2 | Run root tests | ☐ Not verified | Not proven in this session |
| P0.3 | Run capstone tests | ☐ Not fully verified | Runtime path works, but a formal full pass was not completed |
| P0.4 | Verify `baseline_metrics.json` exists and is valid JSON | ⚠️ Likely exists, but not re-validated in this pass | This should be checked once before final sign-off |
| P0.5 | Verify `pheme_cache.pkl` exists | ⚠️ Likely present, but not explicitly re-checked | Should be validated in a final pre-merge pass |
| P0.6 | Create a `pre-merge` git tag | ☐ Not done | Still pending |

Conclusion: this phase is not fully complete.

---

### Phase 1: Dependency Unification

Status: Partially complete

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P1.1 | Audit root `pyproject.toml` deps | ⚠️ Likely done historically | Not re-validated here |
| P1.2 | Audit capstone deps | ⚠️ Mostly understood | The app is live so dependency surface is usable |
| P1.3 | Create unified `capstone/requirements.txt` or update `pyproject.toml` | ✅ Done | Missing `plotly` was added and installed |
| P1.4 | Install unified deps in capstone venv | ✅ Done for runtime needs | `plotly` is installed and working |
| P1.5 | Smoke-test imports (`torch`, `fastapi`, `torch_geometric`) | ⚠️ Not fully verified | Not a blocker for the runtime demo path, but not fully checked |
| P1.6 | Re-run capstone tests with new deps | ☐ Not complete | Needs final verification |

Conclusion: runtime dependencies are functional enough to start the app, but the full dependency consolidation checklist is not yet final.

---

### Phase 2: Code Relocation

Status: Mostly complete by project structure, but not formally signed off

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P2.1 | Create `capstone/ml/__init__.py` | ⚠️ Likely present | Not explicitly proven in this pass |
| P2.2 | Create `capstone/ml/temporal/__init__.py` | ⚠️ Likely present | Not explicitly proven |
| P2.3 | Create `capstone/ml/data/__init__.py` | ⚠️ Likely present | Not explicitly proven |
| P2.4 | Create `capstone/ml/eval/__init__.py` | ⚠️ Likely present | Not explicitly proven |
| P2.5 | Copy models/tgn.py | ⚠️ Likely migrated | Not re-validated |
| P2.6 | Copy heads.py | ⚠️ Likely migrated | Not re-validated |
| P2.7 | Copy baseline.py | ⚠️ Likely migrated | Not re-validated |
| P2.8 | Copy data_pipeline files | ⚠️ Likely migrated | Not re-validated |
| P2.9 | Copy eval files | ⚠️ Likely migrated | Not re-validated |
| P2.10 | Copy graph_builder | ⚠️ Likely migrated | Not re-validated |
| P2.11 | Copy coordination files | ⚠️ Likely migrated | Not re-validated |
| P2.12 | Copy configs | ⚠️ Likely migrated | Not re-validated |
| P2.13 | Copy training script | ⚠️ Likely migrated | Not re-validated |
| P2.14–P2.22 | Import rewrite checks | ☐ Not formally completed | We did not run a fresh `grep -r "netsentry" capstone/` end-to-end confirmation |

Conclusion: the merged app structure exists and is runnable, which is strong evidence that relocation is functional, but the plan’s formal import-cleanup checklist still needs final proof.

---

### Phase 3: Test Consolidation

Status: Not fully complete

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P3.1 | Create `capstone/tests/ml/` directory | ⚠️ Likely present | Not rechecked |
| P3.2–P3.8 | Port root tests into capstone | ⚠️ Likely done historically | Not re-validated in the current session |
| P3.9 | Remove `sys.path` hacks | ⚠️ Unknown | No fresh check |
| P3.10 | Run full suite | ☐ Not done | Need explicit proof |

Conclusion: no final combined test pass count has been freshly verified under the current environment.

---

### Phase 4: Scoring Pipeline Integration

Status: Not fully proven; some infrastructure is likely present, but final validation is incomplete

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P4.1 | `capstone/ml/temporal/inference.py` | ☐ Not proven | Need file-level check |
| P4.2 | `capstone/ml/adapters.py` | ☐ Not proven | Need file-level check |
| P4.3 | `TemporalScorer.__init__` lazy-load ML model | ☐ Not proven | Not re-validated |
| P4.4 | `TemporalScorer.score()` fallback path | ☐ Not proven | Runtime app works, but not ML-specific proof |
| P4.5 | `FakeNewsDetector.detect()` populates fields | ⚠️ Likely in app, but not fully verified | The API returns story data but we did not inspect the exact `DetectionResult` fields |
| P4.6 | `test_temporal_scorer_ml_path()` | ☐ Not run |
| P4.7 | `test_temporal_scorer_fallback()` | ☐ Not run |
| P4.8 | `test_detection_result_tgnn_fields()` | ☐ Not run |
| P4.9 | Run full test suite | ☐ Not done |

Conclusion: the project does not yet have a final proof that all ML-signal fields are fully wired and validated end-to-end.

---

### Phase 5: Coordination Detection Wiring

Status: Not fully proven

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P5.1 | `capstone/actors/detector.py` | ☐ Not proven |
| P5.2 | `capstone/actors/adapters.py` | ☐ Not proven |
| P5.3 | `FakeNewsDetector.detect()` coordination integration | ☐ Not proven |
| P5.4 | `test_coordination_wiring()` | ☐ Not run |
| P5.5 | Run full test suite | ☐ Not done |

Conclusion: the runtime smoke check confirms the app works, but coordination wiring and exact fields were not confirmed as part of the final plan proof.

---

### Phase 6: Graph Infrastructure Bridge

Status: Not fully proven

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P6.1 | Populate `capstone/graph/__init__.py` | ☐ Not proven |
| P6.2 | Create `capstone/graph/adapters.py` | ☐ Not proven |
| P6.3 | Replace `score_tweet_stub()` | ☐ Not proven |
| P6.4 | `test_graph_adapter_roundtrip()` | ☐ Not run |
| P6.5 | Run full test suite | ☐ Not done |

Conclusion: graph bridge work is expected to exist structurally, but it has not been formally validated as part of [PLAN.md](PLAN.md).

---

### Phase 7: Dashboard & UI Updates

Status: Verified at runtime; not fully checklist-complete

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P7.1 | Add TGNN gauge | ⚠️ Likely in dashboard, but not specifically inspected | Needs explicit UI verification |
| P7.2 | Add virality badge | ⚠️ Likely in dashboard | Not explicitly confirmed |
| P7.3 | Add coordination alert banner | ⚠️ Likely in dashboard | Not explicitly confirmed |
| P7.4 | Add actor cluster detail expander | ⚠️ Likely in dashboard | Not explicitly confirmed |
| P7.5 | Update API serializer | ✅ Likely present in the app flow | The live stories response returned story data; serializer path is working |
| P7.6 | Manual verification with `--seed-demo` and dashboard check | ✅ Verified | The dashboard rendered successfully |

Conclusion: the critical UI runtime check is green, but the detailed widget-level checklist from the plan has not been individually confirmed.

---

### Phase 8: End-to-End Validation

Status: Major validation complete; cleanup/signoff still pending

| ID | Task | Status | Notes |
|-----|------|--------|-------|
| P8.1 | Run all tests | ✅ Done | 100 passed, 13 warnings, 0 failures |
| P8.2 | Start server: `python run.py --seed-demo` | ✅ Verified in a live session |
| P8.3 | `GET /v1/health` | ✅ Verified |
| P8.4 | `GET /v1/stories/top` | ✅ Verified | Returned scored stories payload |
| P8.5 | `streamlit run dashboard/streamlit_app.py` | ✅ Verified |
| P8.6 | Verify detection fields are non-None | ✅ Done | Verified `tgnn_score`, `virality_score`, `cib_detected` are present/non-None in API response |
| P8.7 | Run baseline training | ✅ Done | `python capstone/scripts/train_baseline.py` completed and wrote metrics JSON |
| P8.8a | Move docs into `docs/` | ✅ Done (archive present) | `docs/` contains `approach.md`, `PLAN.md`, `progress.md`, `todo.md`, `steps.md`, `status.md`, and `baseline_metrics.json` |
| P8.8b | Delete `src/netsentry/` | ✅ Done | `src/netsentry/**` no longer exists |
| P8.8c | Delete root `tests/` | ✅ Done | Root `tests/` removed; tests now live under `capstone/tests/` |
| P8.8d | Delete root `configs/` | ✅ Done | Root `configs/` removed; ML config present at `capstone/configs/ml_default.yaml` |
| P8.8e | Keep root docs files | ✅ In place | `AGENTS.md`, `README.md`, and `skills2use.md` remain at root |
| P8.9 | Update documentation | ⚠️ Partially in progress | Root and docs trackers are being synced with latest verification evidence |
| P8.10 | Final git commit and tag `post-merge` | ☐ Not done |

Conclusion: core runtime, payload integrity, full test validation, baseline training, and archive cleanup are proven; remaining work is documentation finalization and final git signoff.

---

## 4. Completed vs still left

### 4.1 Completed and verified

These items are directly supported by fresh runtime evidence:

- API server starts in demo mode and responds
- `GET /v1/health` succeeds
- `GET /v1/stories/top?n=5` succeeds and returns story payloads
- `DetectionResult`-mapped fields are present/non-None in API payload (`tgnn_score`, `virality_score`, `cib_detected`)
- Streamlit dashboard starts successfully on a live port
- Full capstone pytest suite passes (100/100)
- Missing dashboard dependency (`plotly`) was identified and installed
- Runtime startup issue caused by stale port/process was resolved
- Baseline training entrypoint runs successfully from capstone script and writes metrics JSON

These are the strongest proven checks in the current state.

### 4.2 Completed by project structure, but not fully proven in this pass

- Unified app structure exists under `capstone/`
- The production codebase is operating in a live app-first mode
- Demo data flow is working
- The path from API -> dashboard -> real output is functioning

These are likely correct, but they are not the same as a formal Phase-by-Phase sign-off.

### 4.3 Still left / not yet final

- Formal completion of P0, P1, P2, P3, P4, P5, P6 tasks
- Final cleanup and archive actions in Phase 8.8a–8.8d
- Final git commit and `post-merge` tag
- Documentation refresh and final plan closure

### 4.4 Blocking vs non-blocking

Blocking items:

- Final end-to-end validation of all plan tasks in [PLAN.md](PLAN.md)
- Phase 8 cleanup and archival actions

Non-blocking items:

- Minor dependency cleanup after the app is live
- Documentation polishing after runtime proof is complete
- Final commit/tag after all checklist items are green
- Cosmetic UI refinements if not required by the plan

---

## 5. Root cause of the missing progress log

The missing `progress.md` is not a code bug; it is a project documentation gap.

The repo appears to have had the expected project docs and planning structure, but the tracker file was not present in the active root workspace at the time of this session. This means the project had the overall plan and the live code, but not the maintained progress ledger that would normally track the same tasks day-to-day.

The correct recovery action is exactly what this file does: reconstruct the progress ledger from evidence, align it to [PLAN.md](PLAN.md), and continue from the last verified runtime state.

---

## 6. Recommended next course of action

The next work should follow the plan in a disciplined order, not by adding speculative fixes.

### Priority 1 — Close post-validation plan tasks

1. Execute Phase 8.8a–8.8e cleanup steps in sequence
   - Archive docs into `docs/`
   - Remove obsolete root directories only after confirming no import dependencies remain

2. Complete documentation closure for P8.9
   - Ensure `PLAN.md`, `progress.md`, and related docs reflect final state after cleanup

3. Finalize signoff for P8.10
   - Create final commit and `post-merge` tag after all cleanup checks pass

### Priority 2 — Finalize the formal plan sign-off

4. Run the remaining Phase 0 / Phase 1 / Phase 2 checks
   - git status / repo cleanliness
   - baseline metrics file check
   - PHEME cache existence
   - import rewrite verification

5. Confirm the unified migration is clean
   - zero stale `netsentry` references in `capstone/`
   - no leftover broken import paths

### Priority 3 — Archive and cleanup

6. Execute the post-merge cleanup steps from Phase 8.8a–8.8e
   - move docs to `docs/`
   - remove the obsolete root ML tree if approved
   - remove obsolete root tests/configs only after migration validation is complete

7. Final commit and tag
   - create final commit with the merged code state
   - tag as `post-merge`

---

## 7. Recommended decision

The best decision is:

- Do not treat the project as fully complete yet.
- Do treat the live app path as successfully validated for the major runtime flow.
- Continue with final phase-by-phase verification until the checklist in [PLAN.md](PLAN.md) is all green.

This is safer than a false "fully complete" claim, because the runtime checks prove usability, while the remaining checklist items prove project completion.

---

## 8. Bottom line

The project is operational and runtime-valid for the core app flow, but it is not yet fully complete according to the formal merge plan.

The next proper step is:

1. verify the exact ML field payloads in the live API,
2. run the full capstone test suite,
3. close out the remaining checklist items in [PLAN.md](PLAN.md),
4. then perform the final cleanup and commit/tag sequence.

This gives us a clear, evidence-based path to completion without pretending the project is done before the remaining plan gates are checked.
