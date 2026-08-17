# NetSentry â€” Master Unification Plan (PLAN.md)

> **Last updated**: 2026-08-13  
> **Status**: âœ… APPROVED  
> **Goal**: Merge the research ML pipeline (`src/netsentry`) into the production platform (`capstone/`) to produce a single unified codebase.

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Pre-Merge Baseline Snapshot](#2-pre-merge-baseline-snapshot)
3. [Architecture Decision Records](#3-architecture-decision-records)
4. [Integration Surface Map](#4-integration-surface-map)
5. [Phase 0: Pre-Flight Checks](#5-phase-0-pre-flight-checks)
6. [Phase 1: Dependency Unification](#6-phase-1-dependency-unification)
7. [Phase 2: Code Relocation](#7-phase-2-code-relocation)
8. [Phase 3: Test Consolidation](#8-phase-3-test-consolidation)
9. [Phase 4: Scoring Pipeline Integration](#9-phase-4-scoring-pipeline-integration)
10. [Phase 5: Coordination Detection Wiring](#10-phase-5-coordination-detection-wiring)
11. [Phase 6: Graph Infrastructure Bridge](#11-phase-6-graph-infrastructure-bridge)
12. [Phase 7: Dashboard & UI Updates](#12-phase-7-dashboard--ui-updates)
13. [Phase 8: End-to-End Validation](#13-phase-8-end-to-end-validation)
14. [Risk Register](#14-risk-register)
15. [Documentation Plan](#15-documentation-plan)
16. [Rollback Strategy](#16-rollback-strategy)

---

## 1. Executive Summary

We have two codebases:

| Aspect | Root (`src/netsentry`) | Teammate (`capstone/`) |
|--------|----------------------|----------------------|
| **Focus** | ML research pipeline (PHEME, TGN, LOEO) | Production platform (API, RAG, Dashboard) |
| **Tests** | 17 total (15 pass, 2 skip) | 71 total (all pass) |
| **Entry Point** | `scripts/train_baseline.py` | `run.py` (FastAPI + Streamlit) |
| **Dependencies** | PyTorch, PyG, scikit-learn, NetworkX | FastAPI, Streamlit, asyncpg, Qdrant, Groq |
| **Strengths** | Temporal graph modeling, LOEO evaluation, coordination detection | Production architecture, RAG, multi-source ingestion, India-specific NLP |

**Decision**: The `capstone/` directory is the **unified base**. Root ML modules are relocated into it.

**Why**: The teammate's codebase already has:
- Empty placeholder packages (`graph/`, `actors/`, `alerts/`) waiting for our ML code
- `DetectionResult` dataclass with `tgnn_score` and `virality_score` fields already declared as `Optional[float] = None`
- `TemporalScorer` with a comment: "Phase 5 (graph infrastructure) wires in the TGNN score"
- `twitter_stream.py` with `score_tweet_stub()` explicitly marked "Phase 1 replaces this"
- `GraphStoreWriter` that records `UserNode â†’ NewsNode` edges to Neo4j

The root ML pipeline fills every one of these gaps.

---

## 2. Pre-Merge Baseline Snapshot

### 2.1 Root Pipeline Baseline Metrics (LOEO, PHEME 5-event)

Best configuration (time window = 30 min):

| Held-Out Event | Macro-F1 | Accuracy | MAE | ECE |
|----------------|----------|----------|-----|-----|
| charliehebdo | 0.477 | 0.497 | 1.713 | 0.069 |
| ferguson | 0.481 | 0.502 | 2.001 | 0.165 |
| germanwings-crash | 0.537 | 0.586 | 1.286 | 0.192 |
| ottawashooting | 0.488 | 0.509 | 1.048 | 0.080 |
| sydneysiege | 0.464 | 0.482 | 1.155 | 0.072 |
| **Average** | **0.489** | **0.515** | **1.441** | **0.116** |

> [!NOTE]
> These are the centroid-classifier baseline numbers. The TGN should improve on these once wired in.

### 2.2 Platform Test Suite Status

- 71 tests, all passing (mock-based, no network required)
- Tests cover: pipeline scoring, RAG fallback, language detection, API routes, deduplication
- All external services mocked via `conftest.py`

### 2.3 Key Artifacts

| File | Status |
|------|--------|
| `data/processed/baseline_metrics.json` | âœ… Produced (30 LOEO results) |
| `data/processed/pheme_cache.pkl` | âœ… 5,802 threads, 103K events |
| `capstone/tests/conftest.py` | âœ… Full mock infrastructure |

---

## 3. Architecture Decision Records

### ADR-1: Unified Base = `capstone/`
- **Context**: Two codebases with complementary strengths
- **Decision**: Use `capstone/` as base; relocate root ML into `capstone/ml/`
- **Rationale**: Teammate's architecture already has integration stubs; relocating ML is simpler than rebuilding the production scaffolding

### ADR-2: ML Code Goes into `capstone/ml/` Not `capstone/models/`
- **Context**: `capstone/models/` already contains `detector.py` (the fusion engine)
- **Decision**: Create a new top-level `capstone/ml/` package for all research code
- **Rationale**: Clean separation between "scoring/detection" (existing `models/`) and "ML training/inference" (new `ml/`)

### ADR-3: Root `graph_builder/` Maps to `capstone/graph/`
- **Context**: `capstone/graph/` is an empty placeholder package
- **Decision**: Relocate `graph_builder/` into `capstone/graph/`
- **Rationale**: Teammate anticipated this exact placement

### ADR-4: Root `coordination/` Maps to `capstone/actors/`
- **Context**: `capstone/actors/` is an empty placeholder package; coordination detection identifies "actor clusters" (coordinated accounts)
- **Decision**: Relocate `coordination/` into `capstone/actors/`
- **Rationale**: The "actors" name aligns with the coordination cluster concept

### ADR-5: Fallback-First Integration
- **Context**: The ML pipeline requires PyTorch + PyG which may not be available in all environments
- **Decision**: All ML integration points must have graceful fallback to existing heuristics
- **Rationale**: The platform must remain functional even without GPU/PyTorch

### ADR-6: Import Scheme = Relative Within `capstone/`
- **Context**: Root code uses `netsentry.*` imports; capstone uses bare module names
- **Decision**: All relocated code will use bare imports matching capstone convention (e.g., `from ml.temporal.tgn import TGNEncoder`)
- **Rationale**: Capstone runs with `capstone/` as the Python path root

### ADR-7: Full CUDA PyTorch (GTX 1650)
- **Context**: Available hardware is an NVIDIA GTX 1650 (4 GB VRAM, Turing, CC 7.5)
- **Decision**: Install full CUDA torch via `pip install torch --index-url https://download.pytorch.org/whl/cu121`
- **Rationale**: PHEME graphs are small (hundreds of nodes/edges per thread); TGNEncoder + MultiTaskHead fit comfortably in 4 GB VRAM. GPU acceleration meaningfully speeds up training. CPU-only fallback is unnecessary given available hardware.

### ADR-8: Root Cleanup â†’ `docs/` Archive
- **Context**: After merge, `src/netsentry/` and root `tests/` become dead code, but research docs (approach.md, progress.md, baseline metrics) have historical value
- **Decision**: Move all root-level research and planning docs into a `docs/` directory. Delete `src/netsentry/` and root `tests/` after merge validation. Keep `AGENTS.md`, `README.md`, and `skills2use.md` at root.
- **Rationale**: Clean project root while preserving the paper trail for anyone onboarding. Directory structure after cleanup:
  ```
  capstone/           â† unified codebase (all code)
  docs/               â† research & project history
  â”œâ”€â”€ approach.md
  â”œâ”€â”€ PLAN.md
  â”œâ”€â”€ progress.md
  â”œâ”€â”€ baseline_metrics.json
  â”œâ”€â”€ todo.md
  â”œâ”€â”€ steps.md
  â””â”€â”€ status.md
  AGENTS.md           â† agent instructions (root)
  README.md           â† project overview (root)
  skills2use.md       â† agent toolkit (root)
  ```

### ADR-9: Dual Config Format (YAML + Env Vars)
- **Context**: Root uses YAML for ML experiment config; capstone uses env vars for runtime/deployment config
- **Decision**: Keep both. YAML (`configs/ml_default.yaml`) for ML experiment parameters (time windows, virality bins). Env vars (`config/settings.py`) for platform runtime (API keys, DB URLs, weights, thresholds).
- **Rationale**: They serve different purposes. ML config is versioned with code and shared across experiments. Platform config changes per environment. Forcing ML config into env vars would be awkward and non-standard.

---

## 4. Integration Surface Map

This section maps every root module to its exact integration point in the teammate's code.

### 4.1 Direct Slot-In Integrations (Already Anticipated)

| Root Module | Target Location | Integration Point | Evidence |
|-------------|----------------|-------------------|----------|
| `models/tgn.py` (TGNEncoder) | `capstone/ml/temporal/tgn.py` | `TemporalScorer.score()` in `detector.py` | Comment: "Phase 5 wires in the TGNN score" |
| `models/heads.py` (MultiTaskHead) | `capstone/ml/temporal/heads.py` | `DetectionResult.tgnn_score` and `.virality_score` | Fields exist, defaulting to `None` |
| `graph_builder/graph_builder.py` | `capstone/graph/builder.py` | `GraphStoreWriter` in `twitter_stream.py` | Writer exists, builder is the missing producer |
| `coordination/cluster.py` | `capstone/actors/cluster.py` | `DetectionResult.cib_detected` and `.actor_cluster_id` | Fields exist, defaulting to `False`/`None` |
| `models/baseline.py` | `capstone/ml/temporal/baseline.py` | `TemporalScorer.score()` fallback | Used when TGN is unavailable |

### 4.2 Data Format Bridge Points

| Root Data Structure | Capstone Equivalent | Bridge Needed? |
|--------------------|--------------------|----------------|
| PHEME event dict `{events, event_name, veracity}` | `NewsItem` dataclass | YES â€” adapter function |
| Graph dict `{nodes, edges}` | `UserNode`, `NewsNode`, `ShareEdge` | YES â€” adapter function |
| Trace dict `{user_id, url_hashes, ...}` | No equivalent yet | NO â€” new feature |
| Feature vector (14-dim float dict) | No equivalent yet | NO â€” consumed internally by ML |

### 4.3 Config Bridge Points

| Root Config | Capstone Config | Resolution |
|------------|----------------|------------|
| `configs/default.yaml` (time/count windows, virality bins) | `config/settings.py` (env vars) | Add YAML loader or convert to env vars |
| No API config | `config/settings.py` (weights, thresholds) | Keep existing; ML config is separate |
| PHEME dataset paths | No dataset paths | Add to config under `ML_*` prefix |

---

## 5. Phase 0: Pre-Flight Checks

**Goal**: Verify current state is stable before making any changes.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P0.1 | Git commit all current work | Clean `git status` | â˜ |
| P0.2 | Run root tests: `python -m unittest discover -s tests` | 15+ pass, 0 fail | â˜ |
| P0.3 | Run capstone tests: `cd capstone && python -m pytest tests/ -v` | 71 pass, 0 fail | â˜ |
| P0.4 | Verify `baseline_metrics.json` exists and is valid JSON | File loads, has 30 results + 6 summaries | â˜ |
| P0.5 | Verify `pheme_cache.pkl` exists | File present, >0 bytes | â˜ |
| P0.6 | Create a `pre-merge` git tag | `git tag pre-merge` succeeds | â˜ |

### Exit Criteria
All 6 tasks green. If any fail, fix before proceeding.

---

## 6. Phase 1: Dependency Unification

**Goal**: Single virtual environment runs both PyTorch and FastAPI.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P1.1 | Audit root `pyproject.toml` deps | List all root-only deps | â˜ |
| P1.2 | Audit capstone deps (from imports) | List all capstone-only deps | â˜ |
| P1.3 | Create unified `capstone/requirements.txt` or update `pyproject.toml` | Contains all deps from both | â˜ |
| P1.4 | Install unified deps in capstone venv | `pip install -r requirements.txt` exits 0 | â˜ |
| P1.5 | Smoke-test: `python -c "import torch, fastapi, torch_geometric"` | No ImportError | â˜ |
| P1.6 | Re-run capstone tests with new deps | 71 pass | â˜ |

### Dependency Inventory

**Root-only** (must add to capstone):
- `torch` (PyTorch)
- `torch_geometric` (PyG)
- `scikit-learn`
- `networkx`
- `pyyaml`

**Capstone-only** (already present):
- `fastapi`, `uvicorn`, `pydantic`
- `sqlalchemy`, `asyncpg` (Postgres)
- `redis`, `qdrant-client`
- `aiohttp`, `feedparser`
- `streamlit`, `plotly`
- `sentence-transformers`
- `python-dotenv`
- `groq`

**Shared**:
- `numpy`, `logging`, `json`, `datetime` (stdlib)

### Install Command (Approved)
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install torch-geometric torch-scatter torch-sparse -f https://data.pyg.org/whl/torch-2.x.x+cu121.html
```
> Hardware: GTX 1650 (4 GB VRAM, CC 7.5) â€” fully supported.

### Edge Cases
- `torch-geometric` requires specific CUDA torch version matching â€” use the cu121 index
- `scikit-learn` version must be compatible with both projects
- If running in CI without GPU, tests using TGN should be skipped via `@unittest.skipUnless(HAS_TORCH)`

---

## 7. Phase 2: Code Relocation

**Goal**: Move all root ML code into `capstone/` directory structure without breaking imports.

### Target Directory Mapping

```
src/netsentry/models/tgn.py         â†’ capstone/ml/temporal/tgn.py
src/netsentry/models/heads.py       â†’ capstone/ml/temporal/heads.py
src/netsentry/models/baseline.py    â†’ capstone/ml/temporal/baseline.py
src/netsentry/data_pipeline/        â†’ capstone/ml/data/
src/netsentry/eval/                 â†’ capstone/ml/eval/
src/netsentry/graph_builder/        â†’ capstone/graph/builder.py
src/netsentry/coordination/         â†’ capstone/actors/
configs/default.yaml                â†’ capstone/configs/ml_default.yaml
scripts/train_baseline.py           â†’ capstone/scripts/train_baseline.py
```

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P2.1 | Create `capstone/ml/__init__.py` | File exists | â˜ |
| P2.2 | Create `capstone/ml/temporal/__init__.py` | File exists | â˜ |
| P2.3 | Create `capstone/ml/data/__init__.py` | File exists | â˜ |
| P2.4 | Create `capstone/ml/eval/__init__.py` | File exists | â˜ |
| P2.5 | Copy `models/tgn.py` â†’ `ml/temporal/tgn.py` | File identical minus imports | â˜ |
| P2.6 | Copy `models/heads.py` â†’ `ml/temporal/heads.py` | File identical minus imports | â˜ |
| P2.7 | Copy `models/baseline.py` â†’ `ml/temporal/baseline.py` | File identical minus imports | â˜ |
| P2.8 | Copy `data_pipeline/*.py` â†’ `ml/data/*.py` (6 files) | All files present | â˜ |
| P2.9 | Copy `eval/*.py` â†’ `ml/eval/*.py` (4 files) | All files present | â˜ |
| P2.10 | Copy `graph_builder/graph_builder.py` â†’ `graph/builder.py` | File present | â˜ |
| P2.11 | Copy `coordination/*.py` â†’ `actors/` (2 files) | Both files present | â˜ |
| P2.12 | Copy `configs/default.yaml` â†’ `configs/ml_default.yaml` | File present | â˜ |
| P2.13 | Copy `scripts/train_baseline.py` â†’ `scripts/train_baseline.py` | File present | â˜ |

### Import Rewrite Rules

All `netsentry.*` imports must be rewritten:

| Old Import | New Import |
|-----------|-----------|
| `netsentry.models.tgn` | `ml.temporal.tgn` |
| `netsentry.models.heads` | `ml.temporal.heads` |
| `netsentry.data_pipeline.*` | `ml.data.*` |
| `netsentry.eval.*` | `ml.eval.*` |
| `netsentry.graph_builder.graph_builder` | `graph.builder` |
| `netsentry.coordination.*` | `actors.*` |

### Tasks (Import Rewrites)

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P2.14 | Rewrite imports in `ml/temporal/tgn.py` | No `netsentry` references | â˜ |
| P2.15 | Rewrite imports in `ml/temporal/baseline.py` | No `netsentry` references (this file has the most internal imports) | â˜ |
| P2.16 | Rewrite imports in `ml/temporal/heads.py` | No `netsentry` references | â˜ |
| P2.17 | Rewrite imports in all `ml/data/*.py` | No `netsentry` references | â˜ |
| P2.18 | Rewrite imports in all `ml/eval/*.py` | No `netsentry` references | â˜ |
| P2.19 | Rewrite imports in `graph/builder.py` | No `netsentry` references | â˜ |
| P2.20 | Rewrite imports in `actors/*.py` | No `netsentry` references | â˜ |
| P2.21 | Rewrite imports in `scripts/train_baseline.py` | No `netsentry` references | â˜ |
| P2.22 | Verify: `grep -r "netsentry" capstone/` returns 0 hits | No stale references | â˜ |

### Exit Criteria
- All files relocated
- Zero `netsentry` references in `capstone/`
- `python -c "from ml.temporal.tgn import TGNEncoder"` succeeds from `capstone/` directory

---

## 8. Phase 3: Test Consolidation

**Goal**: Merge the 7 root test files into capstone's pytest suite and achieve 100% pass.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P3.1 | Create `capstone/tests/ml/` directory and `__init__.py` | Directory exists | â˜ |
| P3.2 | Port `test_baseline_features.py` â†’ `tests/ml/test_baseline_features.py` | Imports updated | â˜ |
| P3.3 | Port `test_coordination_and_virality.py` â†’ `tests/ml/test_coordination_and_virality.py` | Imports updated | â˜ |
| P3.4 | Port `test_current_state.py` â†’ `tests/ml/test_current_state.py` | Imports updated | â˜ |
| P3.5 | Port `test_loeo_and_traces.py` â†’ `tests/ml/test_loeo_and_traces.py` | Imports updated | â˜ |
| P3.6 | Port `test_temporal_adapter.py` â†’ `tests/ml/test_temporal_adapter.py` | Imports updated | â˜ |
| P3.7 | Port `test_tgn_model.py` â†’ `tests/ml/test_tgn_model.py` | Imports updated, remove sys.path hack | â˜ |
| P3.8 | Port `test_project_docs.py` â†’ `tests/ml/test_project_docs.py` | Imports updated | â˜ |
| P3.9 | Remove `ROOT_DIR` / `sys.path.insert` hacks from all ported tests | No sys.path manipulation | â˜ |
| P3.10 | Run full suite: `cd capstone && python -m pytest tests/ -v` | 88+ pass, 0 fail | â˜ |

### Test Import Rewrite Pattern

Old (root tests):
```python
ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))
from netsentry.models.tgn import TGNEncoder
```

New (capstone tests):
```python
from ml.temporal.tgn import TGNEncoder
```

### Exit Criteria
- All tests under `capstone/tests/` (both original and ported)
- Combined pass count â‰¥ 88
- No `sys.path` hacks remain

---

## 9. Phase 4: Scoring Pipeline Integration

**Goal**: Wire `TGNEncoder` and `MultiTaskHead` into `FakeNewsDetector.detect()` through the `TemporalScorer`.

This is the **core integration** â€” the entire reason for the merge.

### 4.1 Current State of TemporalScorer

The existing heuristic in `detector.py` (lines 145â€“174):
```python
class TemporalScorer:
    """Phase 5 (graph infrastructure) wires in the TGNN score."""
    async def score(self, cluster: StoryCluster) -> float:
        # Simple burst-ratio heuristic
        spread_rate = total_spread / (window_seconds / 3600)
        return min(spread_rate / 500, 1.0)
```

### 4.2 Target State

```python
class TemporalScorer:
    def __init__(self):
        self._model = None  # lazy-loaded TGN
    
    def _get_model(self):
        if self._model is None:
            try:
                from ml.temporal.tgn import TGNEncoder
                self._model = TGNEncoder(...)
                # load pretrained weights if available
            except Exception:
                self._model = False  # sentinel: don't retry
        return self._model or None
    
    async def score(self, cluster: StoryCluster) -> float:
        model = self._get_model()
        if model is not None:
            # Build temporal graph from cluster items
            # Run TGN inference
            # Return ML-based temporal score
            ...
        # Fallback: existing heuristic
        return self._heuristic_score(cluster)
```

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P4.1 | Create `capstone/ml/temporal/inference.py` â€” wraps TGNEncoder for production use | Has `predict(graph_dict) â†’ (tgnn_score, virality_class, time_to_peak)` | â˜ |
| P4.2 | Create `capstone/ml/adapters.py` â€” bridges `NewsItem`/`StoryCluster` to graph dict format | Has `cluster_to_graph(cluster) â†’ graph_dict` | â˜ |
| P4.3 | Modify `TemporalScorer.__init__()` to lazy-load ML model | Model loaded on first call | â˜ |
| P4.4 | Modify `TemporalScorer.score()` to call ML model with fallback | Returns ML score or heuristic | â˜ |
| P4.5 | Modify `FakeNewsDetector.detect()` to populate `tgnn_score` and `virality_score` | Fields no longer `None` when ML available | â˜ |
| P4.6 | Add test: `test_temporal_scorer_ml_path()` | Verifies ML score path with mock model | â˜ |
| P4.7 | Add test: `test_temporal_scorer_fallback()` | Verifies heuristic when ML unavailable | â˜ |
| P4.8 | Add test: `test_detection_result_tgnn_fields()` | `tgnn_score` and `virality_score` populated | â˜ |
| P4.9 | Run full test suite | All pass | â˜ |

### Edge Cases

1. **No PyTorch installed** â†’ `_get_model()` returns None â†’ heuristic used â†’ fields stay None
2. **No pretrained weights** â†’ Model produces random outputs â†’ Use heuristic until trained
3. **Empty cluster** â†’ Guard with `if len(cluster.items) == 0: return 0.0`
4. **Concurrent calls** â†’ Lazy init must be thread-safe (use `threading.Lock`)

---

## 10. Phase 5: Coordination Detection Wiring

**Goal**: Wire `detect_coordination()` into the detection pipeline, populating `cib_detected` and `actor_cluster_id`.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P5.1 | Create `capstone/actors/detector.py` â€” wraps `detect_coordination()` for async use | Has `async detect_actors(items) â†’ list[dict]` | â˜ |
| P5.2 | Create `capstone/actors/adapters.py` â€” bridges `NewsItem` spread data to event dicts | Has `items_to_events(items) â†’ list[dict]` | â˜ |
| P5.3 | Add coordination call in `FakeNewsDetector.detect()` after score fusion | `cib_detected` and `actor_cluster_id` populated | â˜ |
| P5.4 | Add test: `test_coordination_wiring()` | Verifies coordination fields populated | â˜ |
| P5.5 | Run full test suite | All pass | â˜ |

---

## 11. Phase 6: Graph Infrastructure Bridge

**Goal**: Connect the root `graph_builder` module to the teammate's `GraphStoreWriter`.

### Key Insight

The teammate's `twitter_stream.py` already records `ShareEdge` objects to Neo4j. The root's `build_temporal_graph()` produces a graph dict from event lists. The bridge converts the graph dict format to/from the Neo4j schema.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P6.1 | Populate `capstone/graph/__init__.py` with public API | Exports `build_temporal_graph`, `extract_graph_features` | â˜ |
| P6.2 | Create `capstone/graph/adapters.py` â€” converts between graph dict and UserNode/NewsNode/ShareEdge | Bidirectional conversion | â˜ |
| P6.3 | Wire `score_tweet_stub()` in `twitter_stream.py` to use real `pipeline.process_item()` | Stub replaced | â˜ |
| P6.4 | Add test: `test_graph_adapter_roundtrip()` | graph_dict â†’ nodes/edges â†’ graph_dict is lossless | â˜ |
| P6.5 | Run full test suite | All pass | â˜ |

---

## 12. Phase 7: Dashboard & UI Updates

**Goal**: Expose new ML signals (TGNN score, virality, coordination) in the Streamlit dashboard.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P7.1 | Add TGNN score gauge to story detail view | Gauge visible, shows 0.0â€“1.0 | â˜ |
| P7.2 | Add virality classification badge (low/medium/high) | Color-coded badge | â˜ |
| P7.3 | Add coordination alert banner | Shows "CIB Detected" when `cib_detected=True` | â˜ |
| P7.4 | Add actor cluster detail expander | Shows cluster members and suspicion score | â˜ |
| P7.5 | Update API serializer to include new fields | `to_public()` includes tgnn/virality/cib fields | â˜ |
| P7.6 | Manual verification: run with `--seed-demo` and check dashboard | All widgets render | â˜ |

---

## 13. Phase 8: End-to-End Validation

**Goal**: Validate the entire unified system works correctly.

### Tasks

| ID | Task | Qualifying Criteria | Status |
|----|------|---------------------|--------|
| P8.1 | Run all tests: `cd capstone && python -m pytest tests/ -v` | 95+ pass, 0 fail | â˜ |
| P8.2 | Start server: `python run.py --seed-demo` | Server starts, 8 demo stories scored | â˜ |
| P8.3 | Test API: `GET /v1/health` | Returns `{"status": "ok"}` | â˜ |
| P8.4 | Test API: `GET /v1/stories/top` | Returns scored stories with tgnn fields | â˜ |
| P8.5 | Test dashboard: `streamlit run dashboard/streamlit_app.py` | Renders without errors | â˜ |
| P8.6 | Verify `DetectionResult` fields: `tgnn_score`, `virality_score`, `cib_detected` are non-None | Fields populated in API response | â˜ |
| P8.7 | Run baseline training from capstone: `python scripts/train_baseline.py` | Produces metrics JSON | â˜ |
| P8.8a | Create `docs/` directory and move `approach.md`, `PLAN.md`, `progress.md`, `todo.md`, `steps.md`, `status.md`, and a copy of `baseline_metrics.json` into it | `docs/` populated, root clean | â˜ |
| P8.8b | Delete `src/netsentry/` directory | Directory removed | â˜ |
| P8.8c | Delete root `tests/` directory | Directory removed | â˜ |
| P8.8d | Delete root `configs/` directory (YAML copied into capstone earlier) | Directory removed | â˜ |
| P8.8e | Keep `AGENTS.md`, `README.md`, `skills2use.md` at project root | Files present at root | â˜ |
| P8.9 | Update all documentation (see Â§15) | All docs current | â˜ |
| P8.10 | Final git commit and tag `post-merge` | Tag created | â˜ |

---

## 14. Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| PyTorch + PyG version conflict with capstone deps | HIGH | MEDIUM | Test in isolated venv first; use CPU-only torch |
| Root tests depend on `pheme_cache.pkl` with absolute paths | MEDIUM | HIGH | Update paths to be relative in ported tests |
| `TemporalScorer` integration changes break existing 71 tests | HIGH | LOW | Fallback-first design; heuristic is default path |
| Neo4j unavailable in dev environment | LOW | HIGH | `GraphStoreWriter` already has in-memory fallback |
| Import rewrite misses a reference â†’ runtime ImportError | MEDIUM | MEDIUM | Automated grep check (P2.22) |
| Large model files bloat git repo | MEDIUM | LOW | Keep model weights in `data/` (gitignored) |

---

## 15. Documentation Plan

These documents will be maintained throughout the merge:

| Document | Purpose | Update Frequency |
|----------|---------|------------------|
| `PLAN.md` (this file) | Master plan with task tracking | After each phase completion |
| `progress.md` | Iteration log with progress bar | After every significant step |
| `todo.md` | Active task checklist | Daily / per-task |
| `steps.md` | Atomic execution log of changes made | Per-commit |
| `status.md` | Quick snapshot of current state | At phase boundaries |
| `approach.md` | Research decisions and system design | When design decisions change |
| `skills2use.md` | Agent toolkit reference | When new tools are used |

---

## 16. Rollback Strategy

At any phase boundary, if tests are failing or the merge is going badly:

1. `git stash` any uncommitted work
2. `git checkout pre-merge` to return to the tagged stable state
3. All root ML code remains intact in `src/netsentry/`
4. All capstone code remains intact in `capstone/`

**The root code is never deleted until Phase 8.8** (final cleanup after full validation).  
Research docs are archived to `docs/` (ADR-8), not deleted.

---

## Phase Dependency Graph

```mermaid
graph TD
    P0[Phase 0: Pre-Flight] --> P1[Phase 1: Dependencies]
    P1 --> P2[Phase 2: Code Relocation]
    P2 --> P3[Phase 3: Test Consolidation]
    P3 --> P4[Phase 4: Scoring Integration]
    P3 --> P5[Phase 5: Coordination Wiring]
    P3 --> P6[Phase 6: Graph Bridge]
    P4 --> P7[Phase 7: Dashboard]
    P5 --> P7
    P6 --> P7
    P7 --> P8[Phase 8: E2E Validation]
```

**Phases 4, 5, 6 are independent** and can be executed in parallel after Phase 3.

---

> **TOTAL TASKS: 76** (72 original + 4 from expanded P8.8)  
> **Estimated effort: 4â€“6 focused sessions**  
> **Decisions locked**: CUDA torch (ADR-7), docs/ archive (ADR-8), dual config (ADR-9)  
> **Next action: Execute Phase 0 when ready**
