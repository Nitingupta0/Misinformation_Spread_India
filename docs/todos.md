# Merge Tasks (todos.md)

> **Status Tracker for the Nitin → Root Merge**
> Mark tasks as `[x]` when completed.

## Phase 1: Environment & Setup
- [x] 1. Wait for `sentence-transformers` and other dependencies to finish installing in the root virtual environment.
- [x] 2. Run the current root test suite (before merge) to establish a baseline and ensure `pytest` runs correctly.

## Phase 2: File Migration
- [x] 3. Copy `nitin/frontend/` to `root/frontend/`.
- [x] 4. Copy `nitin/web/` to `root/web/`.
- [x] 5. Overwrite the 22 modified files in `root/` with their counterparts from `nitin/`:
  - `actors/cluster.py`
  - `actors/traces.py`
  - `api/main.py`
  - `api/serializers.py`
  - `api/routes/stats.py` (New file)
  - `config/settings.py`
  - `config/sources.py`
  - `dashboard/streamlit_app.py`
  - `graph/builder.py`
  - `ml/data/loader.py`
  - `ml/eval/loeo.py`
  - `ml/eval/virality.py`
  - `models/detector.py`
  - `pipeline.py`
  - `rag/backfill.py`
  - `rag/ingester.py`
  - `rag/knowledge_base.py`
  - `rag/rag_scorer.py`
  - `scripts/train_baseline.py`
  - `tests/conftest.py`
  - `tests/test_api.py`
  - `tests/test_pipeline.py`
  - `tests/test_rag.py`

## Phase 3: Frontend Build
- [x] 6. Run `npm install` inside `frontend/`.
- [x] 7. Run `npm run build` inside `frontend/` to generate the `dist/` directory required by `api/main.py`.

## Phase 4: Testing & Verification
- [x] 8. Run the full test suite (`python -m pytest tests/ -v`).
- [x] 9. Identify and fix any broken tests in the "root-only" test files (e.g., `test_ingestion.py` which may break due to new FactCrescendo sources).
- [x] 10. Run `python run.py --seed-demo` and ensure it boots up successfully without crashes.
- [x] 11. Test the `/v1/stats` endpoint.

## Phase 5: Cleanup
- [x] 12. Delete the `nitin/` directory safely.
- [x] 13. Update `TEAMMATES.md` or `progress.md` to reflect that the Nitin feature merge is complete.
