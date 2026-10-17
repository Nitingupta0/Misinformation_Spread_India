# Capstone Testing Report

This report summarizes the extensive testing suite implementation and the findings from evaluating the Capstone pipeline, models, and orchestration logic.

## Overview

The testing suite was greatly expanded from a sparse set of existing module tests to a comprehensive multi-layered suite encompassing:
- **Smoke Tests**: Validating environment setup, dependencies, and critical health endpoints.
- **Black-Box Tests**: Validating REST API boundaries, status codes, request shaping, and error responses without looking at internals.
- **Integration Tests**: Validating orchestration, batch processing, and asynchronous daemon logic across module boundaries.
- **Unit (White-Box) Tests**: Targeting previously uncovered modules such as `metrics.py`, the `multilingual_embedder.py` singleton, and `rag/ingester.py` chunking/upsert logic.

## Coverage Improvements

The test suite now covers significantly more of the critical path orchestration logic:

| Component | Previous Coverage | Current Coverage |
| :--- | :---: | :---: |
| Overall Project | ~51% | **67%** (historical) |
| `pipeline.py` | 46% | **48%** |
| `ml/eval/metrics.py` | 12% | **100%** |
| `nlp/multilingual_embedder.py` | 0% | **46%** (Core encode paths) |
| `rag/ingester.py` | 0% | **47%** |

*Note (2026-10-15): CI-scoped coverage was 64.26% at the time; the **current** figure is **64.86%** (gate 60%). The per-module table above is the historical expansion-era snapshot. Much of the remaining missing coverage lies in external daemon sources (`sources/twitter_stream.py`, `sources/telegram_monitor.py`), direct PostgreSQL integrations (`db/postgres_store.py`), and deeply nested temporal modeling (`ml/temporal/tgn.py`) which require full mock datasets to hit completely.*

## Key Findings

1. **Module Import Paths (Fixed)**:
   The flattening of the `capstone/` subfolder broke several paths (e.g., `tests/ml/test_project_docs.py` using `parents[3]` instead of `parents[2]`). These were isolated and fixed successfully.

2. **Pytest Caching Issues (Fixed)**:
   Running `pytest --cov` previously encountered `ImportError: cannot load module more than once per process` due to NumPy interactions and stale `__pycache__` artifacts after moving the codebase. These caches were cleared and tests run cleanly.

3. **Missing Mock Coverage (Fixed)**:
   The pipeline loop (`test_recheck_pending_timeout`) and the multilingual embedder singleton singleton (`test_embed_texts_success`) were initially failing because they accessed real system paths and objects. We introduced robust mocking for `pipeline.store.get_pending_recheck` and `sentence_transformers.SentenceTransformer` respectively to isolate testing environments.

4. **Robust End-to-End Mocks**:
   API and orchestrator tests successfully decouple themselves from actual Postgres and Qdrant databases by dynamically mocking `store` (with an in-memory replica via `conftest.py`) and standardizing API responses via FastAPIs `TestClient`.

## Executing the Test Suite

You can execute the entire test suite locally to verify the behavior yourself:

```bash
uv run python -m pytest --cov=. --cov-report=term tests/
```

To run a specific test suite subset (e.g. only smoke and integration tests):
```bash
uv run python -m pytest tests/smoke tests/integration
```
