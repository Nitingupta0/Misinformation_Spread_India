<div align="center">

# NetSentry

### Early-warning system for misinformation in India

Multilingual claim verification · RAG-backed fact-check retrieval · temporal virality signals · coordinated-amplification detection

[![CI](https://github.com/Nitingupta0/Misinformation_Spread_India/actions/workflows/ci.yml/badge.svg)](https://github.com/Nitingupta0/Misinformation_Spread_India/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Tests](https://img.shields.io/badge/tests-320%20passing-brightgreen)
![Languages](https://img.shields.io/badge/languages-9%20Indian%20languages-orange)
![License](https://img.shields.io/badge/license-MIT-blue)

<img src="docs/assets/home.png" alt="NetSentry claim checker" width="860">

</div>

---

## Why this exists

India's information ecosystem is multilingual, mostly mobile and largely closed (WhatsApp forwards, regional-language media). Most fact-checking tooling is English-first, scores each post in isolation, and can't say *how sure it is*. NetSentry is built around three ideas:

1. **Fuse independent signals** instead of trusting one model: content (RAG against published fact-checks), source credibility, cross-source disagreement, and how the story is spreading.
2. **Be honest about uncertainty.** Verdicts in languages with thin fact-checker coverage (Tamil, Marathi, Gujarati, Punjabi) carry reduced confidence and an explicit `coverage_warning`; high-risk breaking stories without a trusted-outlet confirmation are withheld as `UNVERIFIED` rather than guessed.
3. **Always answer.** Postgres, Redis, Qdrant, the LLM and even the embedding model are optional – every one falls back to a safe path so the system stays usable in a demo, a classroom or a degraded production.

## Screenshots

| Verdict with plain-language explanation | Monitoring dashboard (live flagged stories) |
|---|---|
| <img src="docs/assets/verdict.png" alt="Verdict view"> | <img src="docs/assets/monitoring.png" alt="Monitoring dashboard"> |

<details>
<summary>Evaluator / system diagnostics view</summary>

<img src="docs/assets/evaluator.png" alt="Evaluator view" width="860">
</details>

## Quick start

**Fastest – one command, whole stack (API, Qdrant, Postgres, Redis):**

```bash
docker compose up --build
# → http://localhost:8000        web app
# → http://localhost:8000/docs   interactive API docs
```

**Local, no external services needed:**

```bash
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py --seed-demo                            # or: make demo
```

Open <http://localhost:8000>. With no database, Redis or Qdrant running the API starts in *degraded* mode (in-memory store, no cache) and is fully usable. The first request downloads the multilingual embedding model (~120 MB); if it can't be fetched, scoring falls back to the heuristic path and says so.

### Try the API

`run.py` uses the development key `demo-key-2026` unless you set `API_MASTER_KEY`.

```bash
curl -s -X POST http://localhost:8000/v1/check \
  -H "X-API-Key: demo-key-2026" -H "Content-Type: application/json" \
  -d '{"text": "BREAKING!!! Free laptops for ALL students, share before they delete this!!!"}'
```

```jsonc
{
  "label": "FAKE",                    // FAKE | REAL | UNVERIFIED
  "confidence": 0.208,
  "language": "en",
  "coverage_warning": null,           // set for weak-coverage languages
  "explanation": "We didn't find a fact-check that names this exact claim, but the way it's written and spreading matches patterns we usually see in false claims…",
  "sources": [{ "name": "User submission", "tier": 3 }],
  "tgnn_score": 0.352,                // temporal-risk heuristic (see Known limitations)
  "cib_detected": false
}
```

| Endpoint | Purpose |
|---|---|
| `POST /v1/check` | Verify a claim on demand (language auto-detected) |
| `GET /v1/stories/top` | Highest-risk recent stories |
| `GET /v1/stories/{id}` | One verdict |
| `GET /v1/stats` | Knowledge-base and feed statistics |
| `GET /v1/health` | Unauthenticated liveness + dependency status |

> ⚠️ The development key and the web UI's built-in key are for local demos. Set a real `API_MASTER_KEY` (and issue per-client keys via the database) before exposing the API publicly.

## How it works

```mermaid
flowchart LR
    subgraph Ingest
        RSS["33 sources · 4 credibility tiers<br/>fact-checkers · mainstream · regional · social"] --> DEDUP["Embedding-based dedup"]
        DEDUP --> LANG["Language ID<br/>(en hi bn ta te mr gu pa + code-mixed)"]
    end
    LANG --> DET
    subgraph DET["FakeNewsDetector"]
        C["Content<br/>RAG → LLM → heuristic"]
        T["Temporal risk<br/>graph features"]
        S["Source credibility"]
        X["Cross-source<br/>disagreement"]
    end
    C & T & S & X --> FUSE["Fusion<br/>0.35·C + 0.20·T + 0.30·S + 0.15·X"]
    FUSE --> RULES["Tier-0 fact-checker override<br/>→ high-risk source gate<br/>→ coverage-adjusted confidence"]
    RULES --> VERDICT["FAKE · REAL · UNVERIFIED<br/>+ explanation + coverage_warning"]
    LANG --> CIB["Coordination detection<br/>(behavioural-trace clustering)"] --> FUSE
    VERDICT --> API["FastAPI /v1"] --> UI["Web app · Monitoring · Evaluator"]
```

- **Content** – multilingual MiniLM embeddings query a Qdrant knowledge base of published fact-checks; mid-similarity matches can optionally be arbitrated by an LLM (Groq).
- **Source tiers** – Tier 0 fact-checkers (AltNews, BOOM, Factly, Vishvas News…) can hard-override a verdict; PIB Fact Check is deliberately signal-only since it is government-run.
- **Source gate** – electoral, communal, security, health, financial and disaster stories need a Tier 1 outlet before a `FAKE`/`REAL` call is made.
- **Coordination (CIB)** – per-account behavioural traces (shared domains, hashtags, active hours, retweets) are clustered by cosine similarity to flag amplification rings.
- **Research layer** – leave-one-event-out evaluation on PHEME with early-window truncation, a centroid baseline and a TGN-style temporal encoder (`ml/`).

Design details: [`docs/approach.md`](docs/approach.md) · deployment: [`docs/deployment.md`](docs/deployment.md) · execution guide: [`docs/run.md`](docs/run.md).

## Repository layout

```text
api/        FastAPI app, routes, auth / rate-limit / audit middleware, public serializers
models/     FakeNewsDetector: score fusion, overrides, source gate
rag/        Knowledge base, scorer, fact-checker ingesters and backfill
nlp/        Language detection, multilingual embeddings
sources/    RSS fetcher, Twitter/X and Telegram monitors
actors/     Coordination detection (traces → similarity → clusters)
graph/      Temporal interaction graph builder
ml/         PHEME loader, LOEO eval, baseline and TGN training, inference
db/         Postgres store, Redis cache, models
config/     Settings (env-driven) and the source registry
web/        Static frontend (prebuilt Tailwind; no CDN at runtime)
scripts/    CLI entry points: build_cache, train_baseline, train_tgn, run_coordination
tests/      320 tests: unit, integration, blackbox, smoke, quality
docs/       Research notes, plan, progress log, deployment guide
```

## Development

```bash
make test     # full suite (no external services required)
make lint     # ruff
make css      # rebuild web/assets/css/tailwind.css after editing the UI
make help     # everything else
```

Research workflow (needs the [PHEME](https://figshare.com/articles/dataset/PHEME_dataset_of_rumours_and_non-rumours/4010619) archive under `data/pheme/`):

```bash
python scripts/build_cache.py            # cache threads
python scripts/train_baseline.py         # LOEO baseline → data/processed/baseline_metrics.json
python scripts/train_tgn.py              # TGN encoder (needs torch + torch-geometric)
python scripts/run_coordination.py       # coordination clusters
```

Evaluation protocol: leave-one-event-out; early windows of 30/60/120 minutes and 10/25/50 interactions; per-event tertile virality labels; Macro-F1, accuracy, expected calibration error and time-to-peak MAE.

Contributions are welcome – see [CONTRIBUTING.md](CONTRIBUTING.md).

## Known limitations

We'd rather you read these here than discover them:

- **Temporal scores are heuristic.** `tgnn_score` / `virality_score` come from deterministic graph features (`ml/temporal/inference.py`), not the trained TGN; the UI labels the signal "Temporal Risk". The TGN/baseline are research code, not yet wired into live scoring.
- **No trained content classifier yet.** When RAG finds nothing, content scoring falls back to a caps/exclamation heuristic. Expect weak results on claims with no fact-check coverage.
- **RAG verdicts use keyword heuristics** at ingest time; a better extractor is planned.
- **Data-source blind spots.** WhatsApp has no public API, X/Twitter's API is paid, and the Telegram monitor is built but not live.
- **Dashboard placeholders.** Some tiles on the monitoring page (e.g. per-tier volumes) are illustrative design values, not live metrics.
- **Weak-language honesty.** Tamil, Marathi, Gujarati and Punjabi verdicts are intentionally down-weighted and flagged.

## Team

Built by [Nitin Gupta](https://github.com/Nitingupta0) and [Arpan Goyal](https://github.com/NobleChicken97) as a capstone project at Thapar Institute of Engineering and Technology.

## License

[MIT](LICENSE)
