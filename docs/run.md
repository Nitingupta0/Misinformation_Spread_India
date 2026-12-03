# NetSentry — Detailed Execution Guide

This guide explains step-by-step how to start the India Fake News Detection Platform and details exactly what each component does under the hood.

---

## 1. Prerequisites

Before starting, ensure you have the following installed:
- **Python 3.11+**
- **Docker** (Required for Qdrant)

---

## 2. Step-by-Step Startup Guide

### Step 2.1: Initialize the Environment

1. **Clone and navigate to the project directory:**
   ```powershell
   git clone https://github.com/Nitingupta0/Misinformation_Spread_India.git
   cd Misinformation_Spread_India
   ```

2. **Set up the virtual environment and install dependencies:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
   *(Note: For the Temporal GNN research path, `torch` and `torch-geometric` are required, but for the standard app, `requirements.txt` is sufficient).*

3. **Configure Environment Variables:**
   ```powershell
   copy .env.example .env
   ```
   Edit the `.env` file to set your `API_MASTER_KEY` (or it will default to `demo-key-2026`).

### Step 2.2: Start the Vector Database (Qdrant)

The platform relies on Qdrant to power the RAG (Retrieval-Augmented Generation) engine for fact-checking.
```powershell
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

### Step 2.3: Start the Backend API (FastAPI)

Run the main entry point to start the API:
```powershell
python run.py --seed-demo
```
**Options available in `run.py`:**
- `--seed-demo`: Pre-seeds the in-memory database with representative fake/real news stories. Highly recommended for local testing and UI demonstration.
- `--with-pipeline`: Starts a background asynchronous polling pipeline that automatically scores incoming stories.
- `--host` / `--port`: Defaults to `0.0.0.0:8000`.

### Step 2.4: Open the API-served frontend

The frontend is served by FastAPI from `web/`; no second frontend server or build step is required:
```text
http://localhost:8000/
http://localhost:8000/evaluator
http://localhost:8000/monitoring
http://localhost:8000/docs
```

---

## 3. What the System is Doing

### The Backend (`run.py` & FastAPI)
When you execute `python run.py --seed-demo`, the following happens:
1. **App Initialization**: It spins up a high-performance ASGI server using `uvicorn` and FastAPI (`api/main.py`).
2. **Database & Cache Connection**: The `lifespan` context manager attempts to connect to PostgreSQL and Redis. If they are unavailable, it gracefully degrades to an in-memory store so the app doesn't crash (ideal for quick demos).
3. **Demo Seeding**: The `--seed-demo` flag injects 50 predefined stories (English, Hindi, Tamil, Bengali, Telugu, Marathi, Gujarati, Punjabi) into the data store and passes them through the `process_item` pipeline.
4. **Endpoints**:
   - `/v1/health`: Unauthenticated health check.
   - `/v1/check`: Live claim verification endpoint (key required).
   - `/v1/stories/top`: Retrieves the most recent scored stories (key required).
   - `/v1/stats`, `/v1/virality`, `/v1/virality/benchmark`: platform stats and virality research (key required).
   - `/v1/ingest/*`: master-keyed demo live-ingestion surface (`/v1/ingest`, `/timeline`, `/graph`, `/state`, `/scenario`, `/replay`, `/reset`, `/sources`).

### The Frontend (`web/`)
1. **Pure Client Architecture**: The static pages contain no business logic and call the same `/v1/*` endpoints as any external client.
2. **Data Fetching**: `web/assets/js/main.js` handles health, claim checks, evaluator overrides, monitoring tabs, stories, stats, and error states.
3. **Visualization**: The pages render verdict states, score breakdowns, temporal risk, virality, and coordination signals using the API contract.

### The Machine Learning & RAG Engine (Under the Hood)
When a story is processed by the API:
1. **Language Detection**: Identifies the language (English, Hindi, code-mixed, etc.).
2. **Fact-Check Retrieval**: Queries Qdrant (the RAG layer) for similar verified articles from Indian fact-checkers.
3. **Coordination Detection**: The `actors` module analyzes user-behavior traces to detect Coordinated Inauthentic Behavior (CIB).
4. **Scoring**: Fuses these signals to generate a `tgnn_score` and a `virality_score`. Content scoring uses the trained classifier (English-trained with cross-lingual transfer via the multilingual embedder), falling back to a heuristic only if the classifier artifact is unavailable.
