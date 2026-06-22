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
| Telegram monitor | `python sources/telegram_monitor.py` | Live Telegram edge recording |

## Prerequisites
```bash
pip install -r requirements.txt
docker run -d --name qdrant -p 6333:6333 -v d:/Capstone/qdrant_data:/qdrant/storage qdrant/qdrant
```

## Environment Variables
See `.env.example` for all configurable values.

## Infrastructure Status

| Service | Required | Notes |
|---|---|---|
| Qdrant | Yes (for RAG) | `docker start qdrant` |
| PostgreSQL | No | Falls back to in-memory store |
| Redis | No | Falls back to no-cache, rate-limit fail-open |
| Neo4j | No (Phase 5+) | Graph edges buffered in memory/JSONL |

## Data Collection (Axis 1)

### RAG Ingester (active)
Windows scheduled task "FakeNews-Ingester" runs every 6h.
Manual: `python -m rag.ingester`

### Historical Backfill
`python -m rag.backfill` — fetches years of fact-checker archives.
Checkpointed: Ctrl-C safe, resumes from last page.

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
