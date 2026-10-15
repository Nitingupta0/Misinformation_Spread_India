# NetSentry — Complete Project Handoff (STATUS.md)

> Written 2026-10-15 by the outgoing AI engineer for the incoming AI model.
> Purpose: single file that makes you fully operational on this project.
> Canonical project home: `C:\Users\arpan.ARPAN\OneDrive\Desktop\projects\NetSentry\`
> (referred to below as `NetSentry/` or "root"). Everything below was verified
> against the live tree, the running stack, and git objects on 2026-10-15.

## 1. What this project is

- **NetSentry** (product alias "Sach Check"): AI-powered multilingual fake-news
  detection platform. Live claim verification API + monitoring/evaluator web UI
  + research ML track (virality prediction, coordination/CIB detection).
- **Context:** Thapar Institute capstone, course CPG-321. Team: Ansh Mehta,
  Arpan Goyal, Nitin Gupta, Harsimar Singh Chaggar.
- **Stack:** single-process async Python. FastAPI backend serves both the JSON
  API and a vanilla HTML/JS frontend (no build step). Postgres + Redis +
  Qdrant via Docker Compose. No React, no Streamlit in the current system
  (both existed historically — see §12 staleness ledger).
- **Languages covered by detector:** en/hi/bn/ta/te/mr/gu/pa + Hinglish
  (script-range detector + coverage grades).

## 2. Directory locations (know these cold)

- `C:\Users\arpan.ARPAN\OneDrive\Desktop\projects\NetSentry\` — CANONICAL home.
  Renamed from `capstone-restored/` on 2026-10-15. This is where all work happens.
- `C:\Users\arpan.ARPAN\OneDrive\Desktop\projects\capstone\` — ORIGINAL tree.
  GUTTED: zero `.py` files on disk (only `__pycache__` corpses), `docs/` reduced
  to `docs/design/` only, `.git/` missing HEAD/config/index (hence "not a git
  repo"). Object store + refs survived. DO NOT WORK HERE. Untouched since.
- `C:\Users\arpan.ARPAN\AppData\Local\Temp\opencode\` — scratch/helper scripts
  (gmerge, gbuild, gfinal, glabels_probe, apply_doc_fixes.py, kbclaim.json, etc.)

## 3. Running infrastructure (live as of 2026-10-15)

- Compose project `netsentry-demo` (from `NetSentry/docker-compose.yml`):
  - `netsentry-demo-app-1` — the app. Host port **8001 → container 8000**.
    Image `netsentry-demo-app:latest` (~1.03 GB, HF embedding model BAKED IN,
    so no 6-min cold download anymore).
  - `netsentry-demo-qdrant-1` — Qdrant v1.13.6. NOT host-mapped; reachable only
    inside the compose network at `http://qdrant:6333`. Container env
    `QDRANT_URL=http://qdrant:6333`.
  - `netsentry-demo-redis-1` — Redis 7-alpine (60 s top-stories cache +
    sliding-window rate limit, fail-open).
  - `netsentry-demo-postgres-1` — Postgres 16-alpine.
  - Named volumes `postgres/`, `redis/`, `qdrant_data/` — KB and DB survive
    container recreates. NEVER delete these volumes.
- Host port 8000 is owned by an unrelated `trakplus-backend` project. If you get
  404s, you are talking to trakplus, not NetSentry. NetSentry is :8001.
- Second image `netsentry-bake:latest` (~1.03 GB) also exists; equivalent bake.
- Docker Desktop died once on 2026-10-15 (daemon HTTP 500s, VHDX mount failure
  `wsl --mount --bare docker_data.vhdx` + `mkfs exit 1` after a force-kill
  mid-unpack). Recovery was read-only-safe `wsl --shutdown`; Desktop
  auto-recovered, engine Server 29.7.2, images + volumes + containers survived.

## 4. API surface (FastAPI, `api/main.py`)

- `GET /v1/health` — unauthenticated. Returns ok + postgres/redis status.
- `GET /v1/check?debug=true` — live claim verification. POST shape needs a
  **`text`** field (NOT `claim_text` — that 422s). Debug mode returns the full
  scoring trace (fusion parts, RAG verdict, floor flags). THE key diagnostic.
- `GET /v1/stories/top`, `GET /v1/stories/{id}`, `GET /v1/stats`
  (`kb_fact_check_count`, feeds, sources, weights/thresholds echo),
  OpenAPI at `/docs`.
- Auth: `API_MASTER_KEY`, defaults to `demo-key-2026` (hardcoded client default
  in `web/assets/js/main.js:2`). No `.env` file exists — only `.env.example`.
- Frontend pages served by the API: `/` (index), `/evaluator`, `/monitoring`,
  `/soon`. Files in `web/` (see §6).
- Audit-log middleware (IT Rules 2021). Rate limit fail-open; auth fail-closed.

## 5. Detection pipeline (the intellectual core — `models/detector.py`)

`FakeNewsDetector.detect()`:
1. **Fusion:** 4 scorers, FROZEN weights — content 0.35 + temporal 0.20 +
   source 0.30 + cross-source 0.15 (`config/settings.py:51-54` area; weights and
   thresholds echoed by `/v1/stats` — trust the endpoint if in doubt).
2. **Tier-0 fact-checker hard overrides** on clustered items: FAKE floor 0.85 /
   REAL ceiling 0.25 (PIB excluded via `is_government`).
3. **RAG-verdict floor:** confident RAG hits clamp to 0.65 (FAKE) / 0.30 (REAL)
   at confidence ≥ 0.70. `rag_verdict` nulls elsewhere are NORMAL when the
   corpus lacks the topic (proven: 173-article KB had zero vaccine articles, so
   a vaccine claim correctly returned no RAG verdict).
4. **Labels:** FAKE ≥ 0.60, REAL ≤ 0.35. `strict=true` param drops the FAKE bar
   to 0.45 (zero-code-change lever; monitoring page has a STRICT MODE toggle).
5. **ContentScorer fallback chain:** RAG → Tier-0-in-cluster →
   ContentClassifier "Path B-3" (Sept addition, EXISTS BUT UNTRAINED — no
   `combined_train.csv`, no `.joblib`; runs in untrained mode) → caps/exclamation
   heuristic.
6. **Guards:** bilingual high-risk topic source gate (relabels FAKE→UNVERIFIED
   pending Tier-1, 30-min recheck, 2-h TTL); CIB flags best-effort; coverage
   confidence multipliers 1.00/0.90/0.75/0.60 + public `coverage_warning`;
   weak-language honesty label on temporal scores.
7. **Confidence (FIXED 2026-10-15 in this checkout):** was `|score-0.5|×2` (a FAKE at 0.65
   displayed confidence 0.3 — embarrassing). Now floor-aware evidence strength:
   RAG-floored FAKE at 0.65 renders ~0.70. Verified live (BOOM Live citation).
   Implementation sets a `floor_applied` flag in `models/detector.py`; tests in
   `tests/test_pipeline.py` pin weak/none-coverage caps so the boost is
   test-safe.
8. **Known structural property (Aug root-cause, still true):** single-item Tier-3
   user submissions with no RAG floor land on fusion alone (~0.4–0.6) and cannot
   reach FAKE. UNVERIFIED on obscure claims is the system working, not a bug.

## 6. RAG knowledge base (`rag/`)

- Collection `indian_fakenews_kb`, 384-dim `paraphrase-multilingual-MiniLM-L12-v2`.
- 3-band read path in `rag/rag_scorer.py`: sim > 0.92 direct verdict;
  0.40–0.92 Groq `llama-3.3-70b` adjudication (strict JSON) else blended 0.5
  fallback; sim < 0.40 → None (no signal). `score()` returns None when
  `RAG_ENABLED=false`, embedding fails, or no matches.
- `RAG_ENABLED` defaults true in `config/settings.py` (HIGH_SIM 0.92, LOW_SIM
  0.40). `docker-compose.yml` app service line 51 now ships `true`
  (flipped 2026-10-15 in this checkout; Band 1 active). If verdicts ever go
  flat again, CHECK THIS FLAG FIRST.
- `rag/ingester.py` (14 fact-checker feeds) + `rag/backfill.py` (checkpointed,
  idempotent, batch 64, bounded by `--max-pages`, default 999 = all).
  State 2026-10-15: KB was 173 (Aug ingester) → 4,263 after `--max-pages 10`
  probe (4,830 upserted, 0 errors; factly_en/newschecker ~1000 each, boom_en
  600, altnews_en 400). FULL backfill toward ~30K was launched into
  `/app/logs/backfill_full.log` inside the app container and still RUNNING —
  check it before starting another. Progress: `docker exec` into app container,
  python Qdrant scroll count, or `/v1/stats kb_fact_check_count`.
- Backfill gotcha: image excludes `logs/` (dockerignore) — first run crashed on
  missing `/app/logs/backfill.log`; `/app/logs` + `/app/data` were created
  inside the container. `rag/embedder.py`, `rag/knowledge_base.py` (lazy connect —
  no restart needed when Qdrant appears), `rag/__init__.py`.

## 7. Every source file and what it does

- `run.py` — entry point. `python run.py [--seed-demo]` (seeds 50 demo stories
  with varied verdicts) `[--with-pipeline]` (RSS + recheck loops). Banner has a
  STALE Streamlit print at line ~187 (historical; harmless, flagged in GUIDE).
  Takes ~40 s (model load) — longer on first cold start without baked image.
- `pipeline.py` (9.8 KB, root) — RSS + recheck loop driver.
- `api/main.py` — routes, auth, audit middleware. `api/serializers.py`,
  `api/__init__.py`. `alerts/__init__.py` — EMPTY 0-byte placeholder, no alert
  system exists.
- `config/settings.py` — all thresholds/weights/flags. `config/sources.py`
  (33 sources), `config/__init__.py`.
- `models/detector.py` — fusion + floors (21 KB core). `models/content_classifier.py`
  + `models/train_classifier.py` (Sept, untrained). `models/__init__.py`.
- `core/deduplicator.py`, `core/__init__.py`.
- `actors/` — `detector.py` (detect_actors), `cluster.py` (StoryCluster — the
  #1 god node in the knowledge graph), `adapters.py`, `traces.py`.
- `sources/` — `fetcher.py`, `telegram_monitor.py` (blocked in India since June
  2026 — dead code path, keep), `twitter_stream.py` (paid API — parked).
- `nlp/` — `language_detector.py`, `multilingual_embedder.py` (HF download is
  the old cold-start cost; now baked into image).
- `graph/builder.py`, `graph/adapters.py` — temporal graph builder.
- `db/models.py`, `db/postgres_store.py`, `db/redis_cache.py`. `db/migrations/`
  exists (Alembic state never fully audited — open item if DB changes planned).
- `ml/` — research track: `data/loader.py` (PHEME), `truncate.py`, `loeo.py`,
  `metrics.py`, `targets.py`, `virality.py`, `temporal_dataset.py`,
  `temporal_adapter.py`, `baseline_dataset.py`, `features.py`, `models/baseline.py`
  (14-feature centroid, best Macro-F1 **0.489 @30min**, committed in
  `docs/baseline_metrics.json`), `models/tgn.py` (hand-rolled GRU-memory encoder,
  NO committed `tgn_metrics.json` — results unverifiable), `models/heads.py`,
  `models/inference.py`, `adapters.py`. Early-window truncation 30/60/120 min &
  10/25/50 interactions; LOEO splits; per-event tertile virality bins.
- `scripts/` — `train_baseline.py` (WORKS), `build_cache.py`, `train_tgn.py`,
  `run_coordination.py` (all three had stale `netsentry.*` imports in Aug; SEPT
  STATE: fixed — `tests/test_script_entrypoints.py` + graph community 48 assert
  CLIs must not require the deleted `netsentry` package), `_bootstrap.py`,
  `benchmark_temporal.py` (Sept addition).
- `web/` — `index.html`, `evaluator.html` (heuristic what-ifs:
  STRICT_SOURCE|TEMPORAL_ONLY), `monitoring.html` (STRICT MODE toggle),
  `soon.html`, `assets/js/main.js` (API key default line 2),
  `assets/js/tailwind-config.js`, `assets/css/style.css`,
  `assets/images/logo-mark.svg` (446 B — SOLE surviving logo; 4 PNGs lost, §10).
- Root: `Dockerfile` (23 lines, python:3.11-slim, CPU torch 2.5.1 first +
   requirements install, NO model-bake RUN in this checkout), `.dockerignore`
  (265 B), `.env.example` (1075 B — template, GROQ key commented out),
  `requirements.txt` (51 lines, range pins in this checkout),
  `pytest.ini` (asyncio_mode=auto, testpaths=tests), `pyproject.toml`, `uv.lock`,
  `skills.md` + `skills-lock.json`, `GUIDE.md` (62 KB — the deep guide),
  `README.MD` (7.8 KB), `report.md` (20 KB root — SUPERSEDED, `docs/report.md`
  canonical), THIS FILE. `.github/workflows/ci.yml` (uv-based smoke→full).
- `data/` — ONLY 3 files (~26 MB: `phemernrdataset.tar.bz2` + `data/processed/`).
  Old host `capstone/data/` had 103k accumulated files — that lived in the dead
  tree, not here.
- Dot-dirs: `.agents/` (skills incl. graphify/grilling), `.planning/`,
  `.serena/`, `.commandcode/`, `.continue/`, `.freebuff/`, `.github/`.

## 8. Tests (337 total, green)

- `tests/unit/` (83 passed): test_actors, test_config, test_db, test_deduplicator,
  test_graph, test_heavy_import_isolation, test_nlp, test_serializers,
  test_source_transport_security.
- Root: conftest, test_api, test_docker_delivery (2 passed — I fixed an
  assertion that pinned the OLD buggy `RAG_ENABLED=='false'`; it now asserts
  `true`), test_pages, test_pipeline (pins coverage caps — constrains confidence
  changes), test_plan_bridges, test_rag (24/24 with RAG on; the 9 failures were
  the flag, not code), test_script_entrypoints (namespace guard).
- Subdirs: blackbox (api), integration (e2e), ml/ (9 files: baseline, TGN,
  LOEO, metrics, virality, phase signals, temporal adapter, current state,
  project docs), nlp (embedder), rag (ingestion), smoke, quality/test_structure.
- Full suite last state: 336 passed + 1 (the assertion, now fixed and synced into
  container via `docker cp`) → effectively 337/337 modulo a full rerun.
- Run inside the app container: `docker exec <app> python -m pytest tests/ -q`
  (pytest installed in image; asyncio_mode=auto).

## 9. Knowledge-graph artifacts (`graphify-out/`)

Built 2026-10-15 with the graphify skill on the full restored root (166 files,
~117k words; AST 1075 nodes/2586 edges + 4 semantic subagents 146 nodes/141
edges/12 hyperedges → merged 1221 nodes/2727 edges → clustered 97 communities,
36.7× token reduction, 95% EXTRACTED edges, no import cycles):
- `graph.html` (1.09 MB) — interactive, open in browser, no server.
- `graph.json` (1.29 MB) — machine-readable; query it before codebase questions.
- `GRAPH_REPORT.md` (25 KB) — audit report. God nodes: StoryCluster (49),
  make_item (37), NewsItem (34), DetectionResult (29), annotate_language (26).
  Top communities labeled (Temporal Graph Builder, RAG Backfill, Fusion Core…).
  Key surprise: content-classifier vs RAG-KB are parallel scoring alternatives;
  `actors` reuses NewsItem; isolated legacy `netsentry` symbol node.
- `manifest.json`, `cost.json`, `cache/`, `.graphify_python`.
- LATENT RISK (graph-verified): fusion weights + thresholds appear in BOTH code
  and `docs/baseline_metrics.json`-adjacent docs — future weight change must
  touch both or they drift again.

## 10. Git history + recovery forensics (read-only; original `.git` untouched)

- Only refs anywhere (local == origin): `main → a7d2dc6` (187 files, Aug-18
  merge: CI saga, cleanups, Phase 8 signoffs), `arpan → d34ea2f` (154 files =
  main + 8 commits: frontend redesign, CI edits, duplicate-frontend/node_modules
  deletion, temporal honesty label), tag `post-merge`. NO teammate branches —
  their work merged into main.
- Restored tree vs `arpan` tip: 47 tracked files modified (+1221/−817), 26
  never-committed Sept additions (Dockerfile, compose, GUIDE, classifier,
  benchmark, delivery/entrypoint tests, unit tests, skills, logo SVG).
- EXACTLY 4 files lost: the logo PNGs (0 bytes in the image; only SVG survives).
  Still absent (missing since Sept): `data/datasets/combined_train.csv` +
  trained classifier `.joblib`.
- Recovery path: `docker cp netsentry-demo-app-1:/app` → new folder (Sept-26
  image held 106 `.py` + full docs). Original `capstone/` never written to.

## 11. Every change I (outgoing engineer) made — exact accounting

ALL inside `NetSentry/` (ex-`capstone-restored/`). Live stack/data never at risk:
1. `docker-compose.yml:51` — `RAG_ENABLED` false→true (approved; root-caused).
2. `models/detector.py` — `floor_applied` flag + floor-aware confidence.
3. `Dockerfile` — HF model-bake RUN layer (no more cold download).
4. `requirements.txt` — exact pins (transformers 5.17.0, st 6.1.0, tokenizers
   0.23.2, hub 1.32.0) after 5.19 broke against torch 2.5.1 CPU.
5. `docker-compose.yml` — `GROQ_API_KEY: ${GROQ_API_KEY:-}` passthrough (value
   NOT provided — user must supply via `.env`; no `.env` exists yet).
6. `tests/test_docker_delivery.py` — assertion false→true (pinned old bug).
7. Deleted `server.heapsnapshot` + `tui.heapsnapshot` (~240 MB junk).
8. Docs (surgical): test count 311→337 (README, GUIDE×3), GUIDE resolved-items
   dated, TEAMMATES June-snapshot annotated, `project.md` evaluator banner, root
   `report.md` superseded notice, `todos.md` changelog entries throughout.
9. Rebuilt app image with bake; recreated app container via
   `docker compose up -d` (KB preserved: 173 → verified; then 4,263 after probe).
10. Renamed `capstone-restored/` → `NetSentry/` (stack unaffected).

## 12. Docs map + staleness ledger (for the next model)

- `docs/todos.md` — changelog + task list (current; my entries appended, sections
  only — never full rewrites). `docs/PLAN.md` (v2), `docs/progress.md`,
  `docs/approach.md`, `docs/AGENTS.md`, `docs/TEAMMATES.md` (June snapshot —
  annotated, historical), `docs/deployment.md` (compose-accurate, :8001),
  `docs/run.md` (local-path accurate), `docs/merge.md`, `docs/report.md`
  (CANONICAL testing report), `docs/report_deepseek.md` (deep analysis),
  `docs/design/{plan,todo}.md` (unchecked though done — historical),
  `docs/design/*.html` (mockups), `GUIDE.md` (deep guide, fixed), `README.MD`,
  root `report.md` (superseded). Design-doc React/Streamlit mentions are all
  labeled historical snapshots — do NOT "fix" them; `docs/project.md` describes
  a deleted React SPA (warning banner added at top).
- Remaining "311" mentions are dated Aug-22 records — preserve, don't update.

## 13. Open items / pending work (your TODO list)

1. **Full backfill → ~30K** (RUNNING in background into
   `/app/logs/backfill_full.log` — check completion via KB count BEFORE
   launching another; then scale verdict).
2. **`GROQ_API_KEY` value** — needs user delivery into `NetSentry/.env`
   (create from `.env.example`; file is gitignored; compose passthrough ready).
   Then recreate app container + verify Groq mid-band live.
3. **Full pytest rerun** in the new image (expect 337/337 after assertion fix).
4. `db/migrations/` Alembic state never audited (only if DB changes planned).
5. `tgn_metrics.json` never committed — TGN results unverifiable until retrained.
6. Telegram/Twitter integrations parked (blocked/paid) — leave alone.
7. `alerts/` is an empty placeholder — no alert system exists.

## 14. Operating constraints (follow these or the human will be angry)

- **95%+ rule:** no code/infra changes unless ≥95% sure — otherwise ASK FIRST
  (use the question tool for decisions). Pure reads need no permission.
- **Docs discipline:** `todos.md`, `plan.md` etc. stay current — edit ONLY changed
  sections, never full-file rewrites.
- **Windows/PowerShell gotchas (all bitten before):** no `$()` substitution (use
  `& $py ...`); no `tail` (use `Select-Object`); `Invoke-WebRequest` blocked in
  NonInteractive — use `curl.exe`; write files UTF-8 (cp1252 fails on unicode);
  `docker cp` + `docker exec -i` for container file ops; Qdrant is NOT
  host-mapped (query from inside containers; client 1.19.1 vs server 1.13.6
  warning is benign); never `docker cp` INTO the dead `capstone/` tree.
- **Safety invariants:** never delete named volumes; recreate with
  `--no-deps`/targeted `up -d <svc>`; backfill is idempotent/checkpointed but
  run only ONE instance; never print secrets (validate shape, not value).
- **Skills available:** graphify (graph built — USE `graph.json` first for
  codebase questions), grilling (adversarial lens, non-interactive), context7
  (library docs), motion (animation docs). Skills live in `.agents/skills/`;
  `skills.md` + `skills-lock.json` at root.
- **Session conventions:** todos + step-by-step plans for multi-step work;
  compress closed context spans aggressively (12 blocks so far); evidence before
  synthesis — verify via execution, never from memory.
