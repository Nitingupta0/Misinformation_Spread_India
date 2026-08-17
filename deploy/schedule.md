# Deployment Guide

## Quick Start (Demo)
```bash
# 1. Start Qdrant (Docker must be running)
docker start qdrant

# 2. Copy env file and set API key
copy .env.example .env
# Edit .env: set API_MASTER_KEY=your-key

# 3. Launch platform with demo data
python run.py --seed-demo

# 4. Open dashboard (separate terminal)
streamlit run dashboard/streamlit_app.py
```

## Services Overview

| Component | Command | Purpose |
|---|---|---|
| API server | `python run.py` | FastAPI backend on port 8000 |
| API + pipeline | `python run.py --with-pipeline` | API + background RSS polling |
| API + demo data | `python run.py --seed-demo` | Pre-seeds stories for demo |
| Dashboard | `streamlit run dashboard/streamlit_app.py` | Streamlit eval UI |
| Ingester | `python -m rag.ingester` | One-shot fact-checker ingestion |
| Backfill | `python -m rag.backfill` | Historical fact-checker backfill |
| General news ingester | `python -m rag.general_ingester` | One-shot Tier 1/1.5/2 mainstream news ingestion |
| Telegram monitor | `python sources/telegram_monitor.py` | Live Telegram edge recording |

## Prerequisites
```bash
pip install -r requirements.txt
docker run -d --name qdrant -p 6333:6333 -v d:/Capstone/qdrant_data:/qdrant/storage qdrant/qdrant

# Postgres and Redis — dedicated to THIS project. Do not reuse rag_postgres /
# rag_redis (ports 5432/6379) — those belong to a different project.
docker run -d --name fakenews-postgres -e POSTGRES_DB=fakenews -e POSTGRES_USER=fakenews -e POSTGRES_PASSWORD=fakenews_dev_pw -p 5433:5432 -v fakenews_pg_data:/var/lib/postgresql/data postgres:16-alpine
docker run -d --name fakenews-redis -p 6380:6379 -v fakenews_redis_data:/data redis:alpine
```

## Environment Variables
See `.env.example` for all configurable values.

## Infrastructure Status

| Service | Required | Notes |
|---|---|---|
| Qdrant | Yes (for RAG) | `docker start qdrant`, port 6333 |
| PostgreSQL | No | `docker start fakenews-postgres`, port 5433 (falls back to in-memory store if down) |
| Redis | No | `docker start fakenews-redis`, port 6380 (falls back to no-cache, rate-limit fail-open) |
| Neo4j | No (Phase 5+) | Graph edges buffered in memory/JSONL |

## Data Collection (Axis 1)

### RAG Ingester (active)
Windows scheduled task "FakeNews-Ingester" runs every 6h, polling each feed's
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

### General News Ingester (active, separate collection)
Windows scheduled task "FakeNews-GeneralNews" runs every 6h (offset from
FakeNews-Ingester), polling Tier 1/1.5/2 sources from `config/sources.py`
(The Hindu, Indian Express, NDTV, PIB Fact Check, Hindustan Times, Times of
India, India Today, Aaj Tak, Sakshi — 9 of the 17 registered feeds are live
as of 2026-08-18, the other 8 are dead with no working alternate found; see
inline notes in `config/sources.py`).
Manual: `python -m rag.general_ingester`

Writes to a **separate Qdrant collection** (`indian_general_news`), not
`indian_fakenews_kb`. This is deliberate: `rag/knowledge_base.py`'s search has
no tier filter and feeds straight into the FAKE/REAL verdict logic in
`rag/rag_scorer.py` — a mainstream news article has no genuine fact-check
verdict, so mixing it into the fact-checker collection would corrupt that
signal (e.g. a real, corroborated headline could get tagged UNVERIFIED at
high confidence via the band-1 similarity path). Not yet wired into
`models/detector.py`'s cross_source_score / story-presence signal — that's a
separate decision against the frozen score formula, deliberately left for
later.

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
Punjabi remains uncovered (`weak`) — no dedicated Punjabi fact-checker found.
