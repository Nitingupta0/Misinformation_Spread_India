# Master Merge Plan: Nitin → Root

> **Historical migration record (2026-08-17):** The React frontend referenced below was later consolidated into the supported API-served vanilla `web/` frontend. This document is retained for merge traceability.

> **Goal**: Unify the codebase by merging Nitin's feature additions (Frontend, Stats API, RAG/Pipeline enhancements, new FactCrescendo sources) into the root project directory, so the team ca work on the same repository via branches going forward.

---

## 1. Analytical Overview & Differences

After a deep file-tree comparison between the root repository and the `nitin/` folder, the codebase diverges in the following ways:

### 1.1 New Additions (Nitin-Only)

- `frontend/`: A Vite/React Single Page Application (SPA) with `index.html` and `evaluator.html`.
- `web/`: Vanilla HTML/JS implementation (likely an older prototype or backup of the frontend).
- `api/routes/stats.py`: A new endpoint exposing KB size, source registry, and fusion weights.

### 1.2 Modified Files (Nitin's code is newer)

- **API & Core Backend**:
  - `pipeline.py`: Added `_find_matching_cluster` to group similar claims and avoid scoring paraphrased stories from scratch.
  - `models/detector.py`: RAG now returns `matched_source`, `matched_url`, and `matched_title`.
  - `api/main.py`: Registers `/v1/stats`, mounts `frontend/dist/assets`, and serves `/` and `/evaluator` static HTML.
  - `api/serializers.py`: Updated to include the new fields.
- **Config & Sources**:
  - `config/settings.py`: Added `RAG_FAKE_FLOOR`, `RAG_REAL_CEILING`, `RAG_FLOOR_MIN_CONFIDENCE`, updated `GROQ_MODEL`, and added `http://localhost:5173` to `CORS_ORIGINS`.
  - `config/sources.py`: Fixed dead RSS links (AltNews, BOOM, Factly) and added **Fact Crescendo** (English, Tamil, Marathi, Gujarati).
- **RAG Engine**:
  - `rag/backfill.py` & `rag/ingester.py`: Updated for the new sources and pagination fixes.
  - `rag/knowledge_base.py`: Added `count()` method to return KB size.
  - `rag/rag_scorer.py`: Adjusted similarity threshold bands (`RAG_HIGH_SIM` = 0.92) and added new matched fields.
- **UI & Tests**:
  - `dashboard/streamlit_app.py`: Extensively updated UI with metric cards, new disclaimer copy, and dynamic stats.
  - `tests/conftest.py`: Replaced `tamil_item` with `weak_coverage_item` (Punjabi) and fixed `fake_embed` to use zero-mean gaussian embeddings (`normal(0, 1)`) to avoid spurious high cosine similarity.

### 1.3 Root-Only Files

- Several files exist in root but not in `nitin/` (e.g., `tests/smoke/test_smoke.py`, `tests/rag/test_ingestion.py`, `scripts/build_cache.py`).
- **Analysis**: Nitin likely did not copy these over when he branched his folder. **We will KEEP these in the root**, but must ensure they pass with his modifications.

---

## 2. Success Criteria

1. All `nitin/` modifications, new directories (`frontend/`, `web/`), and new files (`stats.py`) are successfully moved to root.
2. The root test suite passes (0 failures) after applying Nitin's changes.
3. The `frontend/` builds successfully (`npm run build`).
4. The API starts successfully and serves the React frontend on `http://localhost:8000/`.
5. The `nitin/` folder is cleanly archived or deleted after validation.

---

## 3. Step-by-Step Merge Process

### Step 1: Frontend Migration & Build

- Copy the `nitin/frontend/` and `nitin/web/` folders to the root directory.
- **Command**:
  ```bash
  Copy-Item -Path "nitin/frontend" -Destination "frontend" -Recurse
  Copy-Item -Path "nitin/web" -Destination "web" -Recurse
  ```
- Install Node dependencies and build the frontend:
  ```bash
  cd frontend
  npm install
  npm run build
  cd ..
  ```
- **Error Handling**: If `npm run build` fails, ensure Node.js is installed. If `package-lock.json` has conflicts, delete it and `node_modules`, then re-run `npm install`.

### Step 2: Safe Copy of Nitin's Modifications

We will overwrite the root files with Nitin's versions. Because Nitin's versions are strictly additions or fixes over the existing codebase, direct overwrite is safe.

- **Command** (Python script to automate):
  ```python
  # See script in todos.md for the exact copy logic.
  ```

### Step 3: Test Execution & Verification

- Run the full test suite in the root directory.
- **Command**:
  ```bash
  python -m pytest tests/ -v
  ```
- **Potential Errors**:
  - `tests/rag/test_ingestion.py` (which was missing in `nitin/`) might fail due to the addition of Fact Crescendo sources.
  - *Fix*: Update the test assertions in `test_ingestion.py` to account for the new feed count (from 10 to 14 tier-0 sources).

### Step 4: End-to-End Startup Check

- Start the main server:
  ```bash
  python run.py --seed-demo
  ```
- Open `http://localhost:8000/` and verify the React SPA loads.
- Open `http://localhost:8000/v1/stats` and verify the new stats endpoint returns data.

### Step 5: Clean Up

- Delete the `nitin/` directory entirely to finalize the repository structure.
  ```bash
  Remove-Item -Path "nitin" -Recurse -Force
  ```

---

## 4. Ideal End-State Repository Structure

```
capstone/
├── api/                  # FastAPI backend (with new stats.py)
├── frontend/             # React SPA (Nitin's addition)
│   ├── dist/             # Production build served by FastAPI
│   └── src/
├── dashboard/            # Streamlit dashboard
├── web/                  # Vanilla HTML backup
├── config/               # Settings & Sources (updated with FactCrescendo)
├── rag/                  # Qdrant backfill & scoring
├── models/               # Detection & ML logic
├── tests/                # Full unified test suite
├── docs/                 # Project documentation (including this file)
├── run.py                # Main entrypoint
└── pyproject.toml / requirements.txt
```
