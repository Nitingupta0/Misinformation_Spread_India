# Deployment Guide

## Quick Start (Local Compose Demo)
```bash
# 1. Start Docker Desktop, then launch the full seeded demo stack
docker compose up --build

# 2. Open the API-served views
# http://localhost:8001/
# http://localhost:8001/evaluator
# http://localhost:8001/monitoring
# http://localhost:8001/docs
```

`docker compose up` starts Qdrant, PostgreSQL, Redis, and the seeded FastAPI app. The host defaults to port `8001` to avoid colliding with another local service; use `APP_PORT=8000 docker compose up --build` on a clean host. It uses demo-only defaults; set `API_MASTER_KEY` and `POSTGRES_PASSWORD` in a local `.env` before any hosted deployment. Stop and remove the demo stack with `docker compose down -v`.

## Services Overview

| Component | Command | Purpose |
|---|---|---|
| API server | `python run.py` | FastAPI backend on port 8000 |
| API + pipeline | `python run.py --with-pipeline` | API + background RSS polling |
| API + demo data | `python run.py --seed-demo` | Pre-seeds stories for demo |
| Monitoring dashboard | `http://localhost:8000/monitoring` | Vanilla HTML/JS monitoring view served by the API |
| Ingester | `python -m rag.ingester` | One-shot fact-checker ingestion |
| Backfill | `python -m rag.backfill` | Historical fact-checker backfill |
| General news ingester | `python -m rag.general_ingester` | One-shot Tier 1/1.5/2 mainstream news ingestion |
| Telegram monitor | `python sources/telegram_monitor.py` | Live Telegram edge recording |

## Prerequisites

- Docker Desktop with the Linux-container daemon running for the Compose demo.
- Python 3.11+ only when running the app outside Compose: `pip install -r requirements.txt`.
- Optional local `.env` values: `API_MASTER_KEY`, `POSTGRES_PASSWORD`, and external-service credentials. Never commit that file.

## Environment Variables
See `.env.example` for all configurable values.

## Infrastructure Status

| Service | Required | Notes |
|---|---|---|
| Qdrant | Yes (for RAG) | Compose service `qdrant`, internal port 6333 |
| PostgreSQL | No | Compose service `postgres` (user `fakenews`), internal port 5432 (falls back to in-memory store if down) |
| Redis | No | Compose service `redis`, internal port 6379 (falls back to no-cache, rate-limit fail-open) |
| Neo4j | No (Phase 5+) | Graph edges buffered in memory/JSONL |

## Data Collection (Axis 1)

### RAG Ingester (active, machine-local — not in repo)
Windows scheduled task "FakeNews-Ingester" on the dev machine runs every 6h, polling each feed's
latest window (~10-20 items/feed). This keeps the KB current but does NOT grow
it meaningfully on its own — upserts are idempotent by URL hash, so re-polling
the same "latest 10" only adds points when a source has genuinely published
something new since the last run.
Manual: `python -m rag.ingester`

### Historical Backfill
`python -m rag.backfill [--max-pages N] [--delay S]` — paginates deep into
each site's archive. This is what actually grows the corpus; the recurring
ingester only watches the front door. Checkpointed in
`data/backfill_checkpoint.json`: Ctrl-C safe, resumes from last page per
source. A source checkpointed at `99999` is marked complete/skipped (used for
sources whose RSS pagination doesn't terminate cleanly, e.g. always returning
the same latest N items regardless of `?paged=`) — reset that key to `0` to
force a re-run.

Windows scheduled task "FakeNews-Backfill" runs weekly (Sun 3am,
`--max-pages 20`) to catch gaps the ingester's latest-window misses.

### Known dead feeds (fixed 2026-08-17)
`hindi.altnews.in` and `telugu.factly.in` returned zero results for 2+ months
(genuine site-side outage/unreachability, not a bot block — verified via raw
TCP connect and HTTP 521 from Cloudflare). Both orgs consolidated Hindi/Telugu
content onto their main domains instead:
- AltNews Hindi → `https://www.altnews.in/hindi/feed/`
- Factly Telugu → `https://factly.in/category/telugu/feed/`
If a feed silently stops contributing again, check `logs/ingester.log` for
per-feed HTTP status — a 100% failure rate across many runs usually means the
URL moved, not a transient outage.

### Telegram Monitor (blocked)
Telegram banned in India as of June 2026. `telegram_monitor.py` ready
when ban lifts. Replaces Twitter (paid API, $100/mo — student budget).

### Twitter Stream (parked)
`sources/twitter_stream.py` — requires paid API. Ready if access materialises.
WhatsApp has no API — documented blind spot.

## What Accumulates Over Time
| Component | File | Data | Used by |
|---|---|---|---|
| RAG knowledge base | rag/ingester.py | Qdrant vectors of fact-checker verdicts | rag/rag_scorer.py |
| Historical backfill | rag/backfill.py | 30K+ historical fact-checks | rag/rag_scorer.py |
| Graph edges | sources/telegram_monitor.py | Neo4j/JSONL share edges | TGNN (Phase 6) |

## Fact-Checker Sources (as of 2026-08-17)
10 feeds → 14, added Fact Crescendo (English + Tamil + Marathi + Gujarati).
Fact Crescendo is the first dedicated fact-checker for Tamil and Gujarati in
this system — both upgraded from `weak` to `partial` coverage in
`LANG_COVERAGE_MAP` (config/settings.py) and `LANG_COVERAGE` (rag/ingester.py).
Marathi added for corpus depth, but the language detector (nlp/language_detector.py)
can't distinguish Marathi from Hindi (both Devanagari, no separate script
range) — Marathi queries still route through the Hindi/strong coverage path.
Punj पंजाबी remains uncovered (`weak`) — no dedicated Punjabi fact-checker found.
