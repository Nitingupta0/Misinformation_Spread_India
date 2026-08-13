# NetSentry / India Fake News Detection Platform

This repository is now a fully unified, single-repository capstone project. 

- The root repository (`NobleChicken97/capstone_priv`) now natively tracks all the active product code under the `capstone/` directory.
- The legacy research implementation (`src/netsentry`) has been completely migrated and mapped into the `capstone/ml/` package structure.
- The active app code under `capstone/` includes the FastAPI backend, Streamlit dashboard, multilingual content scoring, RAG layer, graph integration, and the relocated ML modules.
- The verified baseline remains the research pipeline, and the unified app package is now fully aligned to the approved merge plan, passing the project’s test suite with zero errors.

## Verified project status

Verified in this environment:

- App test suite passes: `cd capstone && python -m pytest -q`
- Result: 100 passed, 0 failed, exit code 0
- Unified import path validation passes: `from ml.temporal.tgn import TGNEncoder`
- Result: import succeeded
- Baseline environment dependency installation succeeded in the project venv

The app layer is therefore validated in the current environment after the dependency update and import rewrite, and the research modules are now available through the unified `ml.*` package path.
## Research pipeline: NetSentry

The root project is an early-warning misinformation analysis pipeline. It combines:

- Early virality forecasting from temporal diffusion graphs.
- Coordinated amplification detection from user-behavior similarity graphs.
- LOEO-style evaluation on PHEME with early-window truncation.

The active research direction is still Phase 1A baseline metrics and calibration before upgrading to the temporal GNN backbone.

## Product pipeline: capstone app

The nested platform under `capstone/` implements an India-focused fake news detection system with:

- FastAPI backend
- Streamlit dashboard
- multilingual claim ingestion and scoring
- fact-check/RAG-backed retrieval for evidence-aware verdicts
- demo-mode startup and pipeline entry points

This portion is organized around a production workflow, not just model experimentation.

## Repository layout

```text
.
├── AGENTS.md
├── approach.md
├── progress.md
├── README.MD
├── pyproject.toml
├── skills2use.md
├── src/
│   └── netsentry/
│       ├── coordination/
│       ├── data_pipeline/
│       ├── eval/
│       ├── graph_builder/
│       ├── models/
│       └── ...
├── scripts/
├── tests/
├── data/
├── configs/
├── capstone/
│   ├── api/
│   ├── dashboard/
│   ├── db/
│   ├── models/
│   ├── nlp/
│   ├── rag/
│   ├── sources/
│   ├── tests/
│   ├── run.py
│   └── ...
└── .serena/
```

## Setup

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

`torch` and `torch-geometric` are declared in `pyproject.toml` for the TGN path. If installation is slow or platform-specific, start with the loader, cache, and baseline tests first, then install the GNN dependencies when needed.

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

Default cache output:

```text
data/processed/pheme_cache.pkl
```

## Common Commands

Run the current test suite:

```powershell
python -m unittest discover -s tests
```

The full suite includes TemporalData/TGN coverage that requires `torch-geometric`. If that package is missing, the non-GNN tests can still validate the loader, cache-independent data pipeline, baseline features, LOEO splits, coordination traces, and virality bins while you install the GNN dependency.

Build the PHEME cache:

```powershell
python scripts\build_cache.py
```

Run the Phase 1 baseline:

```powershell
python scripts\train_baseline.py
```

Default baseline metrics output:

```text
data/processed/baseline_metrics.json
```

Run the TGN-style training scaffold:

```powershell
python scripts\train_tgn.py
```

Default TGN metrics output:

```text
data/processed/tgn_metrics.json
```

## Evaluation Protocol

- Dataset split: leave-one-event-out on PHEME.
- Early windows: 30, 60, and 120 minutes; 10, 25, and 50 interactions.
- Virality labels: per-event tertiles to reduce event-level class imbalance.
- Classification metrics: Macro-F1, accuracy, expected calibration error.
- Regression metric: time-to-peak MAE.

## Agent Workflow

Before each iteration, read:

- `AGENTS.md`
- `.github/copilot-instructions.md`
- `approach.md`
- `progress.md`

The required flow is command analysis, context pass, planning, tests first, implementation, verification, and progress logging.
