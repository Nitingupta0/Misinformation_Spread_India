# NetSentry

NetSentry is a capstone prototype for early-warning misinformation analysis. It combines two signals in one pipeline:

- Early virality forecasting from temporal diffusion graphs.
- Coordinated amplification detection from user-behavior similarity graphs.

The current implementation targets the PHEME 5-event rumor/non-rumor release, builds early-window graph snapshots, evaluates leave-one-event-out (LOEO) splits, and writes baseline metrics artifacts for later comparison with temporal GNN models.

## Current Status

- Phase 0 foundation is complete: PHEME loading, cache building, early-window truncation, temporal graph construction, LOEO splitting, coordination traces, similarity edges, clusters, virality bins, and tests.
- Phase 1 baseline kickoff is in progress: baseline feature extraction, time-to-peak targets, LOEO runner, and TGN-style scaffolding are present.
- See `progress.md` for the active iteration plan and latest progress.
- See `approach.md` for the research framing, roadmap, and evaluation protocol.

## Repository Layout

```text
configs/                  Default dataset/window/coordination settings
scripts/                  CLI entrypoints for cache, baseline, coordination, TGN runs
src/netsentry/
  coordination/           User traces, similarity edges, coordination clusters
  data_pipeline/          PHEME loader, early-window truncation, feature/example builders
  eval/                   LOEO splits, targets, virality bins, metrics
  graph_builder/          Temporal graph representation
  models/                 Baseline and TGN-style model code
tests/                    Standard unittest coverage for current behavior
approach.md               Project approach and roadmap
progress.md               Iteration status and next tasks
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
