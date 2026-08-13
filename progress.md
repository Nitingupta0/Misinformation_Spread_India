# Progress

- Last updated: 2026-06-06
- Current phase: Phase 1A baseline metrics and calibration
- Progress bar (Phase 1): [####------] 45%

## Project Goal
Build NetSentry as an early-warning misinformation system that combines early virality forecasting from temporal diffusion graphs with coordinated amplification detection from user-behavior similarity graphs. The workflow should support consistent early-window evaluation, leave-one-event-out validation on PHEME, and later dashboard replay plus multilingual extension.

## Phase 0 Completed Scope
- [x] PHEME 5-event loader with nested archive root detection.
- [x] Dataset dry run and cache artifact creation.
- [x] Early-window truncation utilities.
- [x] Temporal graph builder for user/tweet nodes and timestamped edges.
- [x] Leave-one-event-out split utilities.
- [x] First-pass coordination user trace extraction.
- [x] Trace vectorization, cosine similarity edges, and connected coordination clusters.
- [x] Per-event virality tertile bins for baseline training inputs.
- [x] Standard test folder and current Phase 0 tests.

## Next Iteration Plan
- Run the baseline LOEO training loop to produce metrics artifacts for each early window.
- Summarize baseline results, limitations, calibration gaps, and the upgrade path to TGN/TGAT.
- Decide if any baseline feature tweaks are needed before moving from Phase 1A to the GNN backbone in Phase 1B.

## Next Iteration Todo
- [ ] Run `scripts/train_baseline.py` on the cached dataset to produce metrics artifacts.
- [ ] Confirm `data/processed/baseline_metrics.json` is produced and contains every configured LOEO early-window result.
- [ ] Summarize baseline results and known gaps once the runner produces outputs.
- [ ] Capture any feature schema tweaks before moving to the temporal GNN.
- [ ] Install or verify `torch-geometric` before relying on the full GNN-related test suite.

## Current Verification
- 2026-06-06: `python -m unittest discover -s tests` ran 17 tests; 15 passed, 1 skipped, and 1 errored because `torch_geometric` is not installed.
- 2026-06-06: `python -m unittest tests.test_project_docs` passed 2 tests.
- 2026-06-06: Non-GNN subset plus docs tests passed 15 tests.

## Iteration Log
| Date | Summary | Progress |
| ---- | ------- | -------- |
| 2026-05-29 | Initialized progress tracking. | 0% |
| 2026-05-29 | Created initial commit and pushed to GitHub. | 5% |
| 2026-05-29 | Implemented PHEME loader schema, validation, and summary logging. | 10% |
| 2026-05-30 | Checked local dataset path; data/pheme not found. | 10% |
| 2026-05-31 | Confirmed PHEME archive at data/pheme/pheme-rnr-dataset and added root auto-detection. | 15% |
| 2026-05-31 | Ran loader dry run: 5,802 threads and 103,212 timestamped events loaded. | 20% |
| 2026-05-31 | Added project packaging and script bootstrap so repo scripts run directly. | 25% |
| 2026-05-31 | Built cache artifact at data/processed/pheme_cache.pkl. | 35% |
| 2026-05-31 | Smoke-tested early-window truncation on a 346-event sample thread. | 40% |
| 2026-05-31 | Implemented temporal graph builder and smoke-tested full plus 60-minute graphs. | 50% |
| 2026-05-31 | Added tests folder with current-state loader, truncation, and graph tests. | 55% |
| 2026-05-31 | Added agent instructions to start from progress.md and approach.md, generate tests, then run and analyze them. | 60% |
| 2026-05-31 | Ran `python -m unittest discover -s tests`: 3 tests passed. | 65% |
| 2026-05-31 | Added always-on metadata header to AGENTS.md. | 65% |
| 2026-05-31 | Clarified required flow: analyze command and docs, write tests first, implement, then run and analyze tests. | 65% |
| 2026-05-31 | Re-ran `python -m unittest discover -s tests` after instruction update: 3 tests passed. | 65% |
| 2026-05-31 | Added test-first LOEO and user trace tests before implementation. | 67% |
| 2026-05-31 | Implemented leave-one-event-out split utilities. | 70% |
| 2026-05-31 | Implemented first-pass coordination user trace extraction. | 73% |
| 2026-05-31 | Ran `python -m unittest discover -s tests`: 6 tests passed; cache smoke produced 5 LOEO splits and 49,345 user traces. | 75% |
| 2026-05-31 | Added test-first coordination similarity and virality bin tests before implementation. | 80% |
| 2026-05-31 | Implemented trace vectorization, cosine similarity edge generation, and connected coordination clusters. | 88% |
| 2026-05-31 | Implemented per-event virality tertile thresholds and bin assignment utilities. | 94% |
| 2026-05-31 | Ran `python -m unittest discover -s tests`: 11 tests passed. | 97% |
| 2026-05-31 | Real-cache smoke: virality thresholds covered all 5 events; 500 sampled user traces produced 20 similarity edges and 29 clusters. | 99% |
| 2026-05-31 | Updated project goal and next-phase roadmap from approach.md; Phase 0 foundation reached 100%. | 100% |
| 2026-06-01 | Audited MCP server config and ran best-effort connectivity checks; several endpoints require auth. | 100% |
| 2026-06-01 | Added baseline feature extraction, time-to-peak targets, dataset builder, LOEO runner, and tests; metrics now log to data/processed/baseline_metrics.json. | 40% |
| 2026-06-01 | Audited folder hygiene, expanded standard .gitignore, and confirmed Git remote origin/main connection. | 40% |
| 2026-06-01 | Updated README with project overview, setup, data/cache commands, test commands, evaluation protocol, and agent workflow. Full test suite is blocked by missing torch-geometric; non-GNN subset passed 13 tests. | 40% |
| 2026-06-06 | Added docs-status unittest and refreshed `approach.md` plus `progress.md` around Phase 1A baseline metrics scope; no baseline metrics artifact is present yet. | 45% |
| 2026-06-06 | Verification: full unittest discovery is still blocked by missing `torch_geometric`; docs-only tests passed 2 tests and the non-GNN/docs subset passed 15 tests. | 45% |
| 2026-08-13 | Deep analysis of both project versions (root + capstone/). Root: 17 tests (15 pass, 2 skip). Teammate capstone/: 71 tests (all pass). Created skills2use.md and comparative analysis. Recommendation: merge both — use teammate's platform base + root's ML pipeline. | 45% |
