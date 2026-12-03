# NetSentry — India Fake News Detection Platform

A unified early-warning system for misinformation cascades, combining temporal graph-based virality forecasting, coordinated amplification detection, and an India-focused production pipeline with multilingual claim scoring, RAG-backed fact-checking, and a unified monitoring dashboard.

## Project Status

The codebase is fully unified. The legacy research pipeline (`src/netsentry`) has been merged into the production platform and deleted. All code now lives in the project root.

- **Test suite:** 501 passed, 0 failed locally — the 492-test core tracked suite plus 9 ingestion-demo acceptance tests (2026-12-03) — with 11 non-failing external-service/deprecation warnings. The tracked baseline follows the 2026-11-30 consistency-fix round, which added 11 real-embedding regression tests to the 481-test post-truncation baseline. The 169 uncommitted `tests/e2e/test_tier1..4` tests are excluded from this figure and CI (128 pass / 41 fail against current code; see `docs/progress.md`).
- **Verdict reliability:** a query-time contradiction guard blocks a negated trusted story from inheriting its seed verdict. The 2026-11-30 reliability pass found and fixed a real defect: the 200-char `title` slice manufactured a standalone "no" negation cue from the word "nominal", forcing a true ISRO story to FAKE. With the correct oracle (the exact user submission), post-fix only 2/136 seeded wording variants (1.47%) flip; see `docs/consistency-baseline.md`, `docs/grade-recovery-plan.md`, `docs/grade-risk-matrix.md`, and `.court/grade-recovery-case.md`. A follow-up consistency-fix round hardened matching (NFKC/casefold/punctuation normalisation, lexical-coverage fallback, negation-clusters de-contamination, polarity-aware debunk guard, coverage-guarded label propagation, trusted-cluster preference, and an UNVERIFIED no-evidence gate). A clean-seeded 9-base × 7-variant live `/v1/check` matrix then scored **63/63 (100%)**, up from 39/63 (61.9%) before the fixes. The Phase 6 trained-layer candidate FAILED its adoption gate and was NOT wired into the product.
- **Runtime & CI:** API server, canonical vanilla frontend assets, and research modules validate locally; the Docker daemon is reachable and the Compose configuration validates. GitHub Actions runs six gated jobs on every push to `main`/`arpan` and PRs to `main` — ruff lint, `compileall` syntax, bandit security, a frontend DOM/asset/a11y contract job, the full suite on Python 3.11 and 3.12 behind a 60% coverage gate, and a Docker build + Compose validation (`.github/workflows/ci.yml`)
- **API fields:** `tgnn_score`, `virality_score`, `cib_detected` are populated in live responses
- **Deep analysis:** see `docs/report_deepseek.md` for a full component-by-component review, and `docs/ground-reality-2026-12-03.md` for the evidence-backed scope audit (what is done vs left)

## What This System Does

### Research Pipeline
- Early virality forecasting from temporal diffusion graphs
- Coordinated amplification detection from user-behavior similarity graphs
- LOEO-style evaluation on PHEME with early-window truncation
- Baseline metrics produced; temporal GNN upgrade path defined

### Production Platform
- FastAPI backend with `/v1/check` (live claim verification), `/v1/stories/top`, `/v1/stats`, `/v1/stats/analytics` (live aggregates over scored stories), `/v1/coordination/*` (account-event ingestion and coordination clusters), and a `/v1/virality` research surface (spread forecasting with a committed LOEO benchmark endpoint)
- Demo live-ingestion surface (`POST /v1/ingest`, `/v1/ingest/timeline`, `/v1/ingest/graph`, `/v1/ingest/state`, `/v1/ingest/scenario`, `/v1/ingest/replay`) behind the `/evaluator` drip-feed presenter: master-key gated, feeds the same `process_item` pipeline, exposes an 8-stage execution trace and coordination clusters, and labels its deterministic graph heuristic honestly
- Vanilla HTML/JS frontend (`/` landing page, `/evaluator` debug view, `/monitoring` dashboard, `/soon` placeholder for unwired buttons) served directly by the API
- Multilingual claim ingestion and content scoring (English, Hindi, Bengali, Tamil, Telugu, Marathi, Gujarati, Punjabi, code-mixed)
- RAG-backed retrieval using 22,978 fact-check vectors (verified 2026-10-17) from Indian fact-checkers
- Demo-mode startup for offline evaluation
- Chrome/Edge/Brave extension (`extension/`) that checks any selected text against the API

## Repository Layout

```text
.
├── README.MD              ← this file
├── GUIDE.md               ← architecture & design guide
├── Dockerfile             ← API container image
├── docker-compose.yml     ← app + ingester + qdrant + postgres + redis stack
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
├── config/                ← settings (env vars) + source registry
├── core/                  ← deduplication logic
├── db/                    ← Postgres store, Redis cache, models
├── graph/                 ← temporal graph builder + adapters
├── ml/                    ← ML research code (temporal GNN, baseline, data, eval)
│   ├── adapters.py
│   ├── data/              ← PHEME loader, features, truncation, datasets
│   ├── eval/              ← LOEO splits, metrics, virality, targets
│   └── temporal/          ← TGN encoder, heads, baseline trainer, inference
├── models/                ← detection engine (FakeNewsDetector, scorers)
├── nlp/                   ← language detection, multilingual embeddings
├── rag/                   ← RAG scorer, knowledge base, ingester, general_ingester, backfill
├── scripts/               ← CLI entry points (cache, training, coordination) + qa/ probes
├── sources/               ← data source monitors (Twitter, Telegram, RSS)
├── tests/                 ← full pytest suite (501 tests incl. ingestion demo)
│   ├── blackbox/          ← API boundary tests
│   ├── integration/       ← orchestration + batch tests
│   ├── ml/                ← ML module tests
│   ├── nlp/               ← NLP module tests
│   ├── rag/               ← RAG module tests
│   ├── smoke/             ← environment + health tests
│   ├── unit/              ← focused unit tests for the core modules
│   └── quality/           ← structure + repository-integrity tests
├── data/                  ← datasets, cache, metrics (gitignored)
├── extension/             ← browser extension (Manifest V3)
├── LICENSE · CONTRIBUTING.md
├── web/                   ← vanilla HTML/JS static frontend assets
└── docs/                  ← research docs, reports, planning artifacts
    ├── AGENTS.md          ← agent instructions
    ├── approach.md        ← research design & system approach
    ├── PLAN.md            ← active v2 improvement roadmap
    ├── progress.md        ← progress tracker
    ├── deployment.md      ← deployment & services guide
    ├── report_deepseek.md ← deep analysis report & next steps
    ├── project.md         ← original project instructions
    ├── run.md             ← detailed execution guide
    ├── TEAMMATES.md       ← team task assignments
    └── design/            ← HTML exports of design layouts
```

## Setup

Requires Python 3.11 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`requirements.txt` floats `torch>=2.3` and `torch-geometric>=2.5.0`; the Dockerfile and CI pin the CPU wheel explicitly (`torch==2.5.1` from the CPU index). On Linux, a bare `pip install -r requirements.txt` can pull the CUDA build. These are all the temporal-GNN research path needs — no separate PyG install step. CI pins the CPU wheel explicitly (`--index-url https://download.pytorch.org/whl/cpu torch==2.5.1`); switch to a CUDA build only if you intend to train on a GPU. `torch-scatter`/`torch-sparse` are not used anywhere in the project.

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

Run the tracked test suite (excludes the uncommitted e2e tier suites):

```powershell
python -m pytest tests/ --ignore=tests/e2e -q
python -m pytest tests/e2e/test_ingestion_demo.py -q
```

`pytest tests/ -q` additionally collects the 169 uncommitted `tests/e2e/test_tier1..4` tests,
which currently have 41 known failures against the shipped code and are not part of CI.

Start the API server with demo data:

```powershell
python run.py --seed-demo
```

The vanilla frontend is served at `http://localhost:8000/`.
- `/` - Landing page
- `/monitoring` - System dashboard
- `/evaluator` - Debug view (includes the live-ingestion timeline demo)
OpenAPI docs are available at `/docs`.

### Live-ingestion demo (evaluator)

The `/evaluator` page has a **Drip-Feed Ingestion** presenter that replays a
shipped scenario one item at a time. Each step shows a KPI strip, an 8-stage
pipeline trace (item → language → MiniLM match → cluster → 4 scorers → fusion →
overrides/gates → verdict), the verdict timeline, a score-evolution chart, the
radial cascade graph by depth, graph features, coordination/CIB clusters, the
cluster-items table, and the live score arithmetic:

```text
tgnn     = 0.35*rate + 0.40*cascade + 0.25*depth
virality = 0.45*rate + 0.35*cascade + 0.20*depth
```

These are the shipped deterministic graph heuristics, **not** the research TGN.
The same scenario can be driven over HTTP (master key required):

```powershell
$h = @{"X-API-Key" = "demo-key-2026"}
Invoke-RestMethod -Uri http://localhost:8000/v1/ingest/scenario -Headers $h
Invoke-RestMethod -Uri http://localhost:8000/v1/ingest/replay -Headers $h -Method Post `
  -ContentType "application/json" -Body '{"name":"rumor_arc"}'
Invoke-RestMethod -Uri http://localhost:8000/v1/ingest/timeline -Headers $h
Invoke-RestMethod -Uri http://localhost:8000/v1/ingest/graph -Headers $h
```

Scenarios: `rumor_arc` (7 steps: tier-3 claim → four amplification steps →
two tier-0 debunks) and `bill_arc` (20 steps: social amplification → regional
outlet → a single trusted report withheld by the source gate → a second trusted
outlet resolves it → four more outlets → three fact-checker confirmations →
two negations flipped by the contradiction guard → five-step recovery). Cluster state is in-process, so the demo
survives restarts by **deterministic replay** of the same scenario; restart the
server before replaying if you want the graph to regrow from zero.
`GET /v1/ingest/sources` lists valid `source_key` values, and
`GET /v1/ingest/state` returns the current cluster's items, actors and graph.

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

## Live Analytics

The monitoring page's **System Overview** tab shows live aggregates from `GET /v1/stats/analytics` — stories scored, flagged fakes, coordinated clusters, a 24-hour timeline, language and score distributions — computed from real scored stories.

<img src="docs/assets/analytics.png" alt="Live analytics on the monitoring page" width="760">

## Data Expansion

`python scripts/fetch_datasets.py fakecovid hindi` then `python scripts/ingest_datasets.py` imports **4,936 published fact-checks** (4,073 in Indian languages: Hindi, Telugu, Malayalam, Marathi, Tamil, Bengali, Gujarati, Punjabi, Urdu) from two openly licensed corpora (CC0, MIT) into the Qdrant knowledge base, with provenance on every point. `--dry-run` shows exactly what would be stored without needing Qdrant or the model. What is imported, what is deliberately left out, and the caveats (COVID-era data; re-check consistency after a large import) are in [`docs/data-expansion.md`](docs/data-expansion.md).

## Verify Your Local Setup

```bash
python scripts/doctor.py
```

One command that checks Python and packages, `.env`, which local ports are in use and by what (it tells NetSentry apart from other apps), the API key, and a real `/v1/check` round trip, then says what to fix. It uses only the standard library, never prints your key, and exits non-zero if anything failed. `python scripts/doctor.py --url http://localhost:8001 --key <key>` tests a specific server.

## Browser Extension

Select text on any page → right-click → **Check with NetSentry**. Manifest V3, no build step, minimal permissions; see [`extension/README.md`](extension/README.md). Load it unpacked while `python run.py` is running; its JS logic has unit tests (`node --test extension/tests/*.test.mjs`).

## Coordination Detection

Groups of accounts with unusually similar sharing behaviour are found by clustering account behaviour traces. The method was fixed and measured (see [`docs/coordination.md`](docs/coordination.md)): popularity-robust similarity (rarity weighting + required shared URLs/retweets) lifts F1 from 0.25 to 0.84 on a **simulated** platform with planted rings and fan-group decoys, and cuts false flags on organic accounts from 23.6 % to 1.5 % — but degrades when members participate half as often (F1 0.46) and fails on hashtag-only campaigns (F1 0.10). Run it with `python scripts/run_coordination.py` (simulation) or `python scripts/run_coordination.py pheme` (real PHEME, descriptive only).

**Live ingestion:** feeds with account identity push events to `POST /v1/coordination/events` (partner tier; `python scripts/push_events.py`); `GET /v1/coordination/clusters` and the monitoring page's *Account Coordination* panel show flagged groups, and `POST /v1/coordination/simulate` injects a clearly **SIMULATED** campaign so you can watch detection work end to end.

<img src="docs/assets/coordination.png" alt="Account Coordination panel with a simulated campaign" width="760">

**Limits:** the numbers are simulator results, not accuracy on real platforms; the real-PHEME run has not been executed; the story pipeline's RSS input carries no account identities, so a story's `cib_detected` stays false; and the monitor is in-memory and needs an account-level feed (X/Telegram/export) for real data.

## Held-out-source Content Benchmark

Public fake-news corpora are usually built by scraping fact-check sites for "fake" and news sites for "real", so a model can score well by recognising a site's *style*. `ml/eval/content_benchmark.py` evaluates with random splits **and** with whole publishing sources held out (pooled out-of-fold predictions). For the dependency-light character n-gram baseline:

| Dataset | Random split (macro-F1) | Unseen sources (macro-F1) | AUROC (unseen) |
|---|---|---|---|
| Hindi (8.7 k distinct headlines, 10 sites) | 0.955 | **0.857** | 0.940 |
| English IFND (56.7 k headlines, 29 sites) | 0.960 | **0.933** | 0.965 |

Labels reflect *where text was published*, not independently verified truth. The production embedding classifier's committed 0.940 macro-F1 uses a random split; it has **not** yet been measured under held-out sources. Details, caveats and reproduction (`make benchmark`): [`docs/benchmark.md`](docs/benchmark.md).

## Known Limitations

Documented design decisions and current gaps (full analysis in `docs/report_deepseek.md`):

- **Live temporal scores are heuristic** — the `tgnn_score`/`virality_score` fields come from deterministic graph features (`ml/temporal/inference.py`), not the trained TGN. The research TGN/baseline training paths exist but are not wired into live scoring. The dashboard therefore labels this signal "Temporal Risk" (B-1b honesty decision) rather than "TGNN Score".
- **Ingestion demo is a replay surface** — `/v1/ingest` is a master-key-gated evaluator tool, not a public ingestion API. Cluster state lives in process memory; a restart is recovered by deterministic replay of a shipped scenario, not by rehydrating clusters from Postgres. Simulated amplifiers (`spread_count`) exist to make the graph and coordination layers visible.
- **Content classifier** — English-trained logistic regression on `paraphrase-multilingual-MiniLM-L12-v2` embeddings (`GonzaloA/fake_news`, ~40K rows) wired into `ContentScorer` between the Tier-0 fallback and the caps/exclamation heuristic. Non-English support comes from the multilingual embedder's cross-lingual transfer; the caps/exclamation heuristic remains only as a last resort when the artifact is absent.
- **RAG verdicts** are extracted with keyword heuristics at ingest time; a more accurate extractor is a planned improvement.
- **Data-source blind spots** — WhatsApp has no public API, Twitter/X API is paid, and Telegram is blocked in India (monitors are built but not live).
- **Embedding coverage by language.** The retrieval model was not trained on Tamil, Telugu, Bengali or Punjabi, and on a real 73k-point KB unrelated Tamil/Telugu entries score 0.79/0.68 on average, so high similarities there mean little. Measured and mitigated (`RAG_LANGUAGE_MIN_SIM`, `scripts/probe_similarity.py`), not yet fixed; see [`docs/language-coverage.md`](docs/language-coverage.md).
- **Weak-language honesty** - verdicts in Tamil, Telugu, Bengali, Marathi, Gujarati, and Punjabi carry reduced confidence and a public `coverage_warning`; they are never presented as falsely confident.
- **Wording sensitivity (measured 2026-11-30)** — most apparent "flips" against a seeded story are source-tier asymmetry: an untrusted user copy legitimately differs from the trusted editorial seed. Against the exact-user-submission oracle, post-fix only 2/136 seeded wording variants (1.47%) flip (both within ~0.002 of the 0.60 cutoff). One genuine defect was found and fixed: `pipeline.py` passed a 200-char truncated title into the contradiction guard, turning "nominal" into a standalone "no" negation cue. The fix passes full `item.content` and is pinned by a new regression test. See `docs/consistency-baseline.md` and `docs/grade-recovery-plan.md`; no further change is claimed.

## Agent Workflow

Before each iteration, read:

- `docs/AGENTS.md`
- `.github/copilot-instructions.md`
- `docs/approach.md`
- `docs/progress.md`

The required flow is command analysis, context pass, planning, tests first, implementation, verification, and progress logging.

## Contributing & License

See [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT License](LICENSE).
