# NetSentry / India Fake News Detection Platform

This repository contains a hybrid project state rather than a single app:

- Root-level `src/netsentry`: a research and ML pipeline focused on temporal rumor detection, early virality forecasting, and coordination detection over PHEME.
- Nested `capstone/`: a product-oriented India fake-news platform with FastAPI, Streamlit dashboard, multilingual content scoring, and a RAG-backed fact-check pipeline.

The current workspace is best understood as a combined research + product codebase. The verified baseline is the root ML pipeline; the nested platform is present and structured, but its Python test environment still needs the project-specific dependencies installed before full validation.

## Verified project status

Verified in this environment:

- Root test suite passes: `python -m unittest discover -s tests`
- Result: 17 tests run, 15 passed, 2 skipped, exit code 0

Not fully verified in this environment:

- `cd capstone && python -m pytest tests/ -q` could not run because `pytest` is not installed in the active environment.
- The nested platform remains status-checked by code inspection and repository documentation until the test environment is installed.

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

## Root pipeline commands

```powershell
python -m unittest discover -s tests
python scripts\build_cache.py
python scripts\train_baseline.py
python scripts\train_tgn.py
```

## Important notes

- The root pipeline is the part with direct, verified test coverage in this workspace.
- The nested platform is part of the same repo but has separate dependency expectations and may require additional project setup before app-level tests are runnable.
- The baseline metrics artifact and model upgrade path remain a clear next milestone for the research side.

## Agent workflow

Before each iteration, read:

- `AGENTS.md`
- `approach.md`
- `progress.md`
- `skills2use.md`

This workspace is a hybrid research + platform project. The implementation choice should prioritize verified root-scope behavior first, and only expand into the platform app once its environment dependencies are present and testable.
