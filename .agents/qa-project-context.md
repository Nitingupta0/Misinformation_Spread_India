# NetSentry — QA Project Context

> Source of truth for every QA skill in this project. Values were detected from repo
> files (sources cited inline). Anything not evidenced is marked **unknown** — it is not
> invented. Update the deltas when tools, CI, or goals change.

_Last updated: 2026-11-28 (created by the `qa-project-context` skill)_

---

## Product

- **Name:** NetSentry
- **One-liner:** India-focused misinformation/fake-news detection platform — scores a claim
  (multilingual), cross-checks it against a RAG fact-check knowledge base, and forecasts
  virality on a temporal graph.
- **Type:** API service (FastAPI) with a server-rendered static web frontend. **Not** a monorepo.
- **URLs:** dev `http://localhost:8000` (`python run.py`); Docker Compose app `http://localhost:8001`.
  Staging/production URLs: **unknown** — none defined in the repo.
- **Critical user journeys** (if these break, the app is down):
  1. Submit a claim (`POST /v1/check`, header `X-API-Key`) → verdict + score + fusion breakdown.
  2. Read top-ranked stories (`GET /v1/stories/top`, `GET /v1/stories/{id}`).
  3. Public stats (`GET /v1/stats`) and health (`GET /v1/health`).
  4. Virality forecast (`POST /v1/virality`) + benchmark (`GET /v1/virality/benchmark`).
  5. Monitoring dashboard (`/monitoring`) and evaluator (`/evaluator`) pages, plus home (`/`).
- **Entry point:** `run.py` (`--host --port --with-pipeline --seed-demo`; default port 8000;
  seeds 50 `DEMO_STORIES` across en/hi/bn/ta/te/mr/gu/pa).

## Tech Stack

- **Backend:** Python `>=3.11` (local venv `.venv311` = 3.11.18), **FastAPI 0.164.0**, **uvicorn 0.54.0**, REST (`/v1/*`). App: `api/main.py`; settings: `config/settings.py`.
- **Frontend:** vanilla HTML/JS + Tailwind (`web/`), served by FastAPI `FileResponse`; no build step.
- **Data stores:** Postgres 16 (asyncpg; DB `fakenews`), Redis 7 (cache + rate limiting), Qdrant `v1.13.6` (vector KB ≈22,978 vectors), Neo4j (temporal graph, `bolt://7687`).
- **ML:** torch **2.5.1+cpu**, torch-geometric `>=2.5`; sentence-transformers `paraphrase-multilingual-MiniLM-L12-v2` (384-dim; downloaded on first call).
- **Packaging/hosting:** `Dockerfile` + `docker-compose.yml` (project `netsentry-demo`); no cloud/IaC in repo.
- **Dependency manifests:** `requirements.txt`, `pyproject.toml`.

## Test Stack

### Unit / Integration / API
- **Framework:** pytest **9.2.0** (+ pytest-asyncio; `asyncio_mode = auto`).
- **Config location:** `pytest.ini` (`testpaths = tests`; `python_files = test_*.py`; `python_classes = Test*`; `python_functions = test_*`).
- **Test directory:** `tests/` — top-level `test_api.py`, `test_pipeline.py`, `test_rag.py`, `test_virality.py`, `test_pages.py`, `test_frontend_static.py`, `test_ci_workflow.py`, `test_docker_delivery.py`, `test_classifier_training.py`, `test_script_entrypoints.py`, `test_plan_bridges.py`; subdirs `unit/`, `integration/`, `nlp/`, `ml/`, `rag/`, `smoke/`, `quality/`, `blackbox/`.
- **Fixtures:** `tests/conftest.py` — `make_item()` factory, language items (en/hi/pa), fake/tier0 items, and an **autouse `mock_embedder`** returning deterministic unit vectors (patches `nlp.multilingual_embedder.embed_texts` + `core.deduplicator.embed_texts`). All external services mocked; **tests must pass with no network**.
- **Coverage:** pytest-cov. **Gate `--cov-fail-under=60` lives in CI only** — local coverage is deliberately off on Windows (native `0xC0000409` crash under the C tracer + torch; documented in `pytest.ini`).
- **Current state:** **473 passed / 0 failed**; coverage **≈63%** (2564/4065 statements).

### E2E / browser
- **None selected yet** — no Playwright or Cypress configured. Frontend is covered only by `tests/test_frontend_static.py` (DOM/asset/a11y contract, run `--noconftest`).

### Visual / Performance / Accessibility / Security
- **Visual:** none. **Performance:** none (k6 not present). **Accessibility:** DOM/a11y assertions only. **Security:** bandit in CI.

## CI/CD

- **Platform:** GitHub Actions — `.github/workflows/ci.yml`.
- **Triggers:** push to `main` and `arpan`; PR to `main`; manual dispatch. `concurrency: cancel-in-progress`.
- **Jobs** (all block a merge; `syntax`/`security`/`frontend`/`test`/`docker` gate on `lint`):
  1. **lint** — ruff `0.17.0` (E4/E7/E9/F/W/B/C4/RET/SIM/S/RUF100).
  2. **syntax** — `compileall` over the app source trees.
  3. **security** — bandit `1.8.6 -ll` (skip B104/B301/B403; needs py3.11).
  4. **frontend** — `node --check` on browser JS + `test_frontend_static.py --noconftest`.
  5. **test** — matrix py **3.11 + 3.12**; smoke suite, then full suite `--strict-markers --cov` (13 packages) `--cov-fail-under=60`; uploads `coverage.xml` to Codecov.
  6. **docker** — build image, `docker compose config --quiet`, verify baked-in source + frontend assets.
- **Sharding/parallelism:** none. **Artifacts:** `coverage.xml` → Codecov.
- `tests/test_ci_workflow.py` asserts the job graph / `needs` structure.

## Environments

- **dev:** local venv (`.venv311`) + optional Docker Compose stack (`postgres`, `redis`, `qdrant`, plus an `ingester` running `rag.ingester` every 6h). The app starts **degraded** — in-memory store, no cache — when Postgres/Redis/Qdrant are unavailable.
- **staging/production:** none present — environment parity **unknown**.
- Compose `app` healthcheck has `start_period: 300s` to allow the cold model download.

## Quality Goals

- **Coverage:** 63% current; **CI gate 60%**. (Ratchet target to propose: ~80% on business logic.)
- **Test count:** 473 green.
- **Flake tolerance:** **unknown** (not defined) — propose <2% over a rolling window.
- **Suite duration:** full suite ≈11 min locally; **budget unknown** — propose unit <3 min, CI <15 min.
- **Tracked metrics:** coverage (Codecov). Other KPIs not tracked.

## Risk Areas

Scored **Impact × Likelihood**. Evidence cited; proposals are labelled.

| Area | Risk | Business Impact | Notes |
|---|---|---|---|
| Detection quality (heuristic core) | High | High | Temporal-graph (TGN) + E2 research closed as **auxiliary** (graph F1 0.17–0.19 vs baseline 0.489; logistic virality 0.690). Production detector keeps an honest heuristic (decision B-1). Evidence: `docs/progress.md`, `next1.md`, `next_2.md`. |
| External dependency outage (PG/Redis/Qdrant/Neo4j) | Med | Med | App degrades gracefully; Qdrant-down breaks the KB count in `/v1/stats`. |
| Untrusted-text ingestion (`/v1/check`) | Med-High | High | Arbitrary user text → injection/DoS surface; degenerate-input rejection (HTTP 422 `INSUFFICIENT_INPUT`) + bandit exist. |
| Multilingual coverage (8 Indic langs + en) | Med | Med | Coverage tiers strong/partial/weak/none change scoring confidence (`.90/.75/.60` multipliers). |
| Cold-start latency (HF model download) | Med | Med (first run) | First `/v1/check` downloads MiniLM; cache at `~/.cache/huggingface`. |
| Secret handling | Low | High | `API_MASTER_KEY` from env; `.env` untracked; default `demo-key-2026` only when unset. |

## Team

- **Arpan Goyal** — solo developer. Dev:QA ratio effectively **solo** → **developers own all tests**; no manual regression suite. Methodology (Scrum/Kanban) **unknown**; when QA engages **unknown**.

## Conventions

- **Test naming:** `test_*.py`, `Test*` classes, `test_*` functions; organised by domain under `tests/` subdirs.
- **Markers:** `--strict-markers` in CI — a typo'd marker fails the build.
- **Lint/format:** ruff, `line-length = 100`, wide select list (see `pyproject.toml`).
- **Branching:** feature branch `arpan` → PR into `main`; CI gates merges.
- **Frontend selectors:** static DOM/asset contract tests; **no `data-testid` system defined**.
- **Test data:** in-memory fixtures + `make_item` factory + autouse mocks; no seeded DB for tests.
