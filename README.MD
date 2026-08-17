# NetSentry — India Fake News Detection Platform

A unified early-warning system for misinformation cascades, combining temporal graph-based virality forecasting, coordinated amplification detection, and an India-focused production pipeline with multilingual claim scoring, RAG-backed fact-checking, and a Streamlit monitoring dashboard.

## Project Status

The codebase is fully unified. The legacy research pipeline (`src/netsentry`) has been merged into the production platform and deleted. All code now lives in the project root.

- **Test suite:** 119 passed, 0 failed
- **Runtime:** API server, dashboard, and ML training entrypoints all validated
- **API fields:** `tgnn_score`, `virality_score`, `cib_detected` are populated in live responses

## What This System Does

### Research Pipeline
- Early virality forecasting from temporal diffusion graphs
- Coordinated amplification detection from user-behavior similarity graphs
- LOEO-style evaluation on PHEME with early-window truncation
- Baseline metrics produced; temporal GNN upgrade path defined

### Production Platform
- FastAPI backend with `/v1/check` (live claim verification) and `/v1/stories/top`
- Streamlit dashboard with evaluator mode
- Multilingual claim ingestion and content scoring (English, Hindi, code-mixed)
- RAG-backed retrieval using 1,600+ fact-check articles from Indian fact-checkers
- Demo-mode startup for offline evaluation

## Repository Layout

```text
.
├── AGENTS.md              ← agent instructions
├── README.MD              ← this file
├── pyproject.toml
├── requirements.txt
├── run.py                 ← main entry point (FastAPI + optional pipeline)
├── pipeline.py            ← scoring pipeline orchestrator
├── pytest.ini
├── .env.example
│
├── api/                   ← FastAPI routes, middleware, serializers
├── actors/                ← coordination detection (clusters, traces)
├── alerts/                ← alert infrastructure (placeholder)
├── config/                ← settings (env vars) + ML config (YAML)
├── core/                  ← deduplication logic
├── dashboard/             ← Streamlit monitoring UI
├── db/                    ← Postgres store, Redis cache, migrations
├── graph/                 ← temporal graph builder + adapters
├── ml/                    ← ML research code (temporal GNN, baseline, data, eval)
│   ├── adapters.py
│   ├── data/              ← PHEME loader, features, truncation, datasets
│   ├── eval/              ← LOEO splits, metrics, virality, targets
│   └── temporal/          ← TGN encoder, heads, baseline trainer
├── models/                ← detection engine (FakeNewsDetector, scorers)
├── nlp/                   ← language detection, multilingual embeddings
├── rag/                   ← RAG scorer, knowledge base, ingester, backfill
├── scripts/               ← CLI entry points (cache, training, coordination)
├── sources/               ← data source monitors (Twitter, Telegram, RSS)
├── tests/                 ← full pytest suite (119 tests)
│   ├── blackbox/          ← API boundary tests
│   ├── integration/       ← orchestration + batch tests
│   ├── ml/                ← ML module tests
│   ├── nlp/               ← NLP module tests
│   ├── rag/               ← RAG module tests
│   └── smoke/             ← environment + health tests
├── data/                  ← datasets, cache, metrics (gitignored)
├── deploy/                ← deployment configs
└── docs/                  ← research docs, reports, planning artifacts
    ├── approach.md        ← research design & system approach
    ├── PLAN.md            ← completed master merge plan
    ├── progress.md        ← progress tracker
    ├── TEAMMATES.md       ← team task assignments
    ├── deployment.md      ← deployment & services guide
    ├── report.md          ← testing coverage report
    ├── report.txt         ← full SRS/design document
    ├── baseline_metrics.json
    ├── skills2use.md      ← agent toolkit reference
    ├── novelty.txt
    └── AAM_Coordinated.pdf
```

## Setup

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For the temporal GNN path, also install PyTorch and PyG:

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cu121
pip install torch-geometric torch-scatter torch-sparse -f https://data.pyg.org/whl/torch-2.x.x+cu121.html
```

## Data

Place the PHEME archive contents under:

```text
data/pheme/pheme-rnr-dataset/
```

The loader also accepts `data/pheme` and auto-detects the nested `pheme-rnr-dataset` folder. Raw data, archives, cache files, and generated metrics are ignored by Git.

Build or verify the local cache:

```powershell
python scripts\build_cache.py --dry-run
python scripts\build_cache.py
```

Default cache output: `data/processed/pheme_cache.pkl`

## Common Commands

Run the test suite:

```powershell
python -m pytest tests/ -q
```

Start the API server with demo data:

```powershell
python run.py --seed-demo
```

Start the dashboard (separate terminal):

```powershell
streamlit run dashboard/streamlit_app.py
```

Run baseline training:

```powershell
python scripts\train_baseline.py
```

Run TGN training scaffold:

```powershell
python scripts\train_tgn.py
```

## Evaluation Protocol

- Dataset split: leave-one-event-out (LOEO) on PHEME
- Early windows: 30, 60, and 120 minutes; 10, 25, and 50 interactions
- Virality labels: per-event tertiles to reduce event-level class imbalance
- Classification metrics: Macro-F1, accuracy, expected calibration error
- Regression metric: time-to-peak MAE

## Agent Workflow

Before each iteration, read:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `docs/approach.md`
- `docs/progress.md`

The required flow is command analysis, context pass, planning, tests first, implementation, verification, and progress logging.
