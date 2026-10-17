# NetSentry — Demo-State Assessment (2026-10-15, arpan @ a0042b4)

Viewer/tester perspective: what the app does, what is live, what is preset, and how far ahead of `main` it is.

## 1. Preset vs live vs variable

| Viewer sees | Source | Verdict |
|---|---|---|
| 50 demo headlines on first load | `run.py` synthetic `NewsItem`s via `seed_demo_stories()` | PRESET — in-memory, not KB articles |
| Homepage "recently processed" cards | `GET /v1/stories/top?n=3`, static HTML fallback | VARIABLE — seeds + tester's own `/v1/check` submissions |
| Claim-check verdicts | `POST /v1/check` → live detector pipeline | LIVE computation, but over mostly-preset backing data |
| Evaluator stat cards (84.2K / 14 / 1.2K / 48.2K) | Hardcoded in `evaluator.html`, overwritten by `GET /v1/stats` when reachable | PRESET until API responds |
| Monitoring sidebar (1.2M / 845K / 3.4M, claims-scanned 8,402) | Hardcoded, no JS binding | PRESET (dead statics) |
| RAG fact-check grounding | Qdrant `indian_fakenews_kb` (384-dim MiniLM) | LIVE if KB populated; heuristic fallback otherwise |

**Nothing runs on a schedule in the demo.** `api/main.py` lifespan starts no background tasks; live RSS polling needs `--with-pipeline` (absent from `Dockerfile:23` and compose); RAG ingester/backfill are one-shot CLI + external Windows scheduled tasks. Compose ships no scheduler service.

## 2. Article counts (cited, separated)

- **Seed demo data:** 50 synthetic stories (25 fake / 15 real / 10 unlabeled; en/hi/ta/bn/te/mr/gu/pa).
- **Actual KB points:** 173 (Aug baseline) → **4,263** after `--max-pages 10` probe (4,830 upserted) — recorded in untracked `STATUS.md:116-118`, no committed log corroborates. Full ~30K backfill was documented as still running in-container.
- **Theoretical capacity:** 700 items/ingester pass (14 feeds × 50, 1 point each); backfill unbounded by default.
- **Stale:** the "1,600+ articles" figure in GUIDE/README/report/TEAMMATES/project is historical; live KB is **22,962** points (verified 2026-10-16, `docs/progress.md` G-2g).
- **Live truth:** `GET /v1/stats kb_fact_check_count` (Qdrant `points_count`).

## 3. How far ahead of `main` (viewer-visible)

`main` already has the frontend redesign. It has **no Dockerfile, no compose, no trained classifier, no RAG switch**. arpan adds:

1. **Model-driven verdicts** — sklearn classifier (acc/macro-F1 **0.940**, 8,077-row test) replaces caps/`!` heuristic; heuristic kept as fallback (`models/detector.py:177-179`).
2. **Floor-applied explanations** — Tier-0/RAG-confirmed verdicts show ≥70% confidence + "Floor applied…" prefix instead of contradictory low numbers.
3. **One-command demo** — `docker compose up` → API + Postgres/Redis/Qdrant, RAG on, seed demo.
4. **Cleaner KB verdicts** — regex + negation-guard + optional Groq verdict extraction in ingester; TLS re-enabled.
5. **Honest statics** — banner points at `/monitoring`, Streamlit dead-ends removed; raw FAKE/REAL/UNVERIFIED labels, a11y fixes, `localStorage` API-key override.
6. **Regression armor** — 400 tests, coverage gate 60% (CI), transformer-stack pins + regression test, ruff clean.

Weights/thresholds/floors identical on both sides; no API route changes.

## 4. Demo-script implications

- Stock `docker compose up` → viewer gets 8 seeds + their own checks only. Say so upfront, or start with `--with-pipeline` for live RSS flavor (5-min poll).
- `/v1/stats` KB count is the honest ingestion number to quote live — verify it before showtime (`docker exec` or stats tab).
- Open (pre-showcase): rotate Groq key; Windows full-process coverage flake (CI gate unaffected). Newschecker Tier-0/ingester alignment verified 2026-10-16.
