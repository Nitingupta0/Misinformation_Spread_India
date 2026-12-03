# NetSentry — India Fake News Detection Platform: Complete Project Guide

> **How this guide was produced:** written on 2026-08-21 after reading every Python module, config, route, test fixture, doc file, and the git history in this repository. Every factual claim below was verified directly in the code unless it is explicitly marked **Open question**. Stale or contradictory documentation is called out rather than repeated.
>
> **Current-state note (2026-09-23):** The supported frontend is the API-served vanilla `web/` implementation. Earlier React/Streamlit references are historical migration evidence unless explicitly marked current.

---

## 1. WHAT THIS PROJECT IS

**NetSentry** (consumer-facing name *"Sach Check"* in the design docs) is a university capstone project (CPG-321, Thapar Institute of Engineering and Technology, Patiala — team listed in `docs/novelty.txt`) that merges two halves into one Python codebase. The first half is a **production web platform**: anyone can paste a suspicious claim — a headline, a tweet, or a WhatsApp forward — in any of nine Indian languages, and a FastAPI backend checks it against a vector knowledge base of 22,978 fact-check vectors (verified 2026-10-17) from real Indian fact-checkers (AltNews, BOOM Live, Factly, Vishvas News, Newschecker, Fact Crescendo), weighs the credibility of the sources carrying the story, looks at how fast the story is spreading, and returns an honest verdict — the API labels it `FAKE` / `REAL` / `UNVERIFIED`, while the design spec's user-facing wording is "Likely false / Likely true / Not enough evidence" (the shipped dashboard renders the raw API label) — with a plain-language explanation and a link to the underlying fact-check. The second half is a **research ML pipeline**: a temporal-graph model that forecasts how viral a story will become from only its first minutes of propagation, plus an unsupervised detector for coordinated groups of accounts amplifying it, evaluated on the academic PHEME dataset with leave-one-event-out splits. Everything runs from one command (`python run.py --seed-demo`), degrades gracefully when any external service (Postgres, Redis, Qdrant, Groq LLM) is missing, and is served with a vanilla HTML/JS frontend at `/`, `/evaluator`, and `/monitoring`.

---

## 2. THE PROBLEM

### The core problem
False information on social media spreads measurably faster than human fact-checkers or platform moderators can respond (`docs/novelty.txt` cites Vosoughi et al. 2018). By the time a story is debunked, the informational damage is done. Automated tools that exist today fall into two families, and both arrive too late or too narrow:

| Existing approach | Why it isn't enough |
|---|---|
| Post-level / user-level classifiers | Label individual tweets *after* a cascade has matured; no forward-looking risk signal |
| Retrospective cascade analysis | Needs the *full* propagation graph, which only exists after a story has peaked |
| Virality forecasting research (CasCN, TGNF, TTT) | Treats forecasting as an isolated problem; no coordination signal; English-only benchmarks |
| Coordination detection research (Pacheco et al., Cinelli et al.) | Post-hoc forensic analysis; never coupled to a virality forecaster or a live product |

A 2023 survey of GNN-based fake-news detection (cited in `docs/novelty.txt` and `docs/approach.md`) explicitly names *early detection on dynamic graphs* as an open challenge.

### Why India specifically
- **Scale:** ~800M internet users who rely on social platforms as a primary news source (figure asserted in `docs/novelty.txt`; **Open question:** not independently verified in this repo).
- **Platform blind spots:** WhatsApp is India's #1 misinformation vector but has no public API — a permanent, documented blind spot (`sources/twitter_stream.py` header, `docs/deployment.md`). Twitter/X's API is paid ($100/mo per docs — student budget), and Telegram has been blocked in India since June 2026 per `docs/deployment.md` (**Open question:** external claim, not verifiable from code).
- **Language inequality:** fact-checker coverage is strong in English/Hindi but thin-to-absent in Tamil, Marathi, Gujarati, and Punjabi. Most systems would either silently return junk verdicts in those languages or hide the uncertainty. Real harm is documented in low-trust forwarding environments: mob violence triggered by forwards, vaccine hesitancy, election-time manipulation (`docs/novelty.txt`).
- **Regulatory context:** India's IT Rules 2021 impose traceability obligations on platforms surfacing content verdicts — hence the audit-log middleware (`api/middleware/audit_log.py`).

### The two failure modes this project refuses
1. **Calling breaking news FAKE too early.** A genuine disaster or celebrity death spreads exactly like coordinated disinformation — high velocity, low-credibility channels. Naive detectors label real tragedies fake. This is generalized in the code as the "source gate" (§4.6).
2. **Falsely confident verdicts in weakly-covered languages.** A Tamil claim cannot be checked as reliably as an English one; presenting equal confidence would be dishonest. This became the "weak-language honesty rule."

---

## 3. THE SOLUTION

NetSentry solves this with one scoring pipeline fed by continuously-ingested evidence, wrapped in deliberate honesty mechanisms, and exposed through three thin UI surfaces.

### End-to-end, what actually happens

**1. Build the evidence base (background, always running).**
- An ingester (`rag/ingester.py`) polls 14 fact-checker RSS feeds every 6 hours (Windows scheduled task per `docs/deployment.md`) and upserts each article — title, content, extracted verdict, language, credibility — as a 384-dim embedding into a Qdrant collection (`indian_fakenews_kb`).
- A checkpointed historical backfill (`rag/backfill.py`) paginates deep into each site's archive (WordPress REST API where available, `?paged=N` RSS otherwise) to grow the corpus toward 30K+ articles (live count lives in Qdrant; verified 2026-10-17: **22,978** points).
- Separately, an RSS fetcher (`sources/fetcher.py`) polls 32 news/fact-check feeds (from a 35-source registry) every 5 minutes when run with `--with-pipeline`, producing scored stories for the monitoring feed.

**2. Score any submitted claim (the `/v1/check` path).**
1. Detect the language from Unicode script ranges + a Hinglish-marker heuristic (`nlp/language_detector.py`), and attach a *coverage grade* (strong/partial/weak/none).
2. Embed the claim and match it against already-scored story clusters so paraphrases reuse prior evidence instead of being scored in isolation (`pipeline.py::_find_matching_cluster`, cosine ≥ 0.70).
3. Run `FakeNewsDetector.detect()` (`models/detector.py`), which computes four independent signals and fuses them with frozen weights:
   `final = 0.35·content + 0.20·temporal + 0.30·source_untrustworthiness + 0.15·cross_source_disagreement`
   - **content (0.35):** RAG lookup in Qdrant — near-exact match (>0.92 sim) uses the fact-checker verdict directly; mid-band (0.40–0.92) asks the Groq LLM to adjudicate with top-3 context; no match falls through to the trained content classifier, then a caps/exclamation heuristic as last resort.
   - **temporal (0.20):** deterministic burst/cascade features from the cluster's spread timestamps (honestly labeled "Temporal Risk", not a trained-model output).
   - **source (0.30):** `1 − average credibility` across the cluster's sources.
   - **cross-source (0.15):** normalized disagreement between the highest and lowest credibility tiers carrying the story.
4. Apply post-fusion rules: Tier-0 fact-checker hard overrides (FAKE floor 0.85 / REAL ceiling 0.25), confident-RAG floors (0.65/0.30), then the **source gate** — a high-risk-topic story scoring ≥0.60 with no Tier-1 confirmation is held at UNVERIFIED and rechecked every 30 min for up to 2 h instead of being labeled FAKE.
5. Penalize confidence by language coverage (×1.00 strong … ×0.60 none) and generate a grounded, human-readable explanation naming the actual fact-checker or finding.
6. Serialize to a `PublicVerdict` that strips all internals (embeddings, debug strings, internal source keys) and adds a public `coverage_warning` for weak languages.

**3. Serve three pure-client surfaces.**
- `/` — public claim checker + recent feed (vanilla HTML + Tailwind CDN + anime.js).
- `/evaluator` — technical view: live stats, fusion weights, tier table, manual injection with `debug=true` score breakdowns and what-if overrides (`heuristic=STRICT_SOURCE|TEMPORAL_ONLY`, `threshold=`, `strict=`).
- `/monitoring` — ops dashboard: deep scan, strict-mode toggle, flagged-stories feed, system overview.
All three call only the public `/v1/*` API with an `X-API-Key`; zero business logic lives in the browser.

**4. Keep the research claim defensible.**
The `ml/`, `graph/`, and `actors/` packages implement the paper-facing contributions: temporal graph construction from interaction events, early-window truncation (first X minutes / first K interactions), leave-one-event-out evaluation on PHEME, a centroid baseline and a TGN-style GRU-memory encoder with multi-task heads (virality class + time-to-peak), and coordination detection from behavioral-trace similarity graphs. Baseline metrics are committed as evidence (`docs/baseline_metrics.json`: best Macro-F1 ≈ 0.489 at the 30-minute window).

**5. Fail soft, everywhere.**
Postgres down → in-memory mirror. Redis down → cache misses + rate limiting fails open. Qdrant/Groq/torch missing → heuristic fallbacks. The pipeline loop catches every exception and never dies. This "graceful-degradation mandate" is the project's founding engineering rule (`docs/report_deepseek.md` §8).

## 4. ARCHITECTURE & FLOW

### 4.1 Process model & entry points

Everything runs in **one Python process** (single uvicorn event loop). There is no Celery, no worker fleet, no message queue — background work is just `asyncio` tasks inside the API process.

| Command | What it does |
|---|---|
| `python run.py` | API only (`run.py::main`). Flags: `--host` (default `0.0.0.0`), `--port` (8000), `--with-pipeline`, `--seed-demo`. If `API_MASTER_KEY` is unset it injects `"demo-key-2026"` with a logged warning (in `run.py::main`). |
| `python run.py --seed-demo` | Same, then seeds 50 hand-written demo stories (English/Hindi/Tamil/Bengali/Telugu/Marathi/Gujarati/Punjabi fake+real+unverified) through the real `process_item()` path (`run.py::seed_demo_stories`) before serving traffic. |
| `python run.py --with-pipeline` | Additionally spawns the RSS polling loop + source-gate recheck loop as asyncio tasks (`run.py::main`, `pipeline.py::run_pipeline`). |
| `python -m rag.ingester` | One-shot fact-checker ingestion into Qdrant (scheduled externally every 6 h). |
| `python -m rag.backfill [--max-pages N] [--batch-size B] [--delay S]` | Checkpointed historical archive crawl. |
| `python sources/telegram_monitor.py` | Telegram channel monitor (**not live** — blocked in India per docs). |
| `scripts/build_cache.py`, `scripts/train_baseline.py`, `scripts/train_tgn.py`, `scripts/run_coordination.py` | Research-side CLIs. **Resolved:** these scripts now bootstrap via `scripts/_bootstrap.py` and import `ml.*`/`actors.*`; no `netsentry.*` imports remain (`tests/test_script_entrypoints.py` guards the CLIs). |

`run.py` wires seeding/pipeline by *wrapping* FastAPI's lifespan context rather than modifying `api/main.py` — a clean hook that keeps the app importable by tests without side effects.

**Historical stale artifact:** `run.py:187` previously printed `Dashboard: streamlit run dashboard/streamlit_app.py`; the current supported monitoring route is `/monitoring` on the API server.

**Demo API key — client and server must agree.** Three places default to the same demo key `demo-key-2026`: `run.py` injects it when `API_MASTER_KEY` is unset (`run.py:577-579`), `docker-compose.yml` supplies it via `${API_MASTER_KEY:-demo-key-2026}` (`docker-compose.yml:46`), and the browser client falls back to it (`DEFAULT_DEMO_KEY` in `web/assets/js/main.js`, applied only on `localhost`/`127.0.0.1`/`::1` and overridable via `localStorage['netsentry-api-key']`). If you point `API_MASTER_KEY` at anything else — via the environment or a local `.env` — without updating the client constant *or* inserting a matching row in `api_keys`, every authed call from the shipped dashboard returns a bare 401 (`{"detail": "Invalid or missing API key"}`). The audited deployment hit exactly this case (master key differed from the client constant and `api_keys` was empty), so no dashboard request could authenticate (verified 2026-10-17; audit finding H-7).

### 4.2 HTTP surface — every route

All defined in `api/main.py`; routers registered at lines 82–85.

| Route | Auth | Purpose |
|---|---|---|
| `GET /` | none | Serves `web/index.html` — public claim checker |
| `GET /evaluator` | none | Serves `web/evaluator.html` — technical/debug view |
| `GET /monitoring` | none | Serves `web/monitoring.html` — ops dashboard |
| `GET /soon` | none | Placeholder page for unwired buttons |
| `/assets/*` | none | Static mount, only attached if `web/assets/` exists (`api/main.py:87-88` — this conditional was a CI fix) |
| `GET /v1/health` | **none** (deliberate) | Uptime probe: `{status, api_version, postgres: up\|degraded, redis: up\|degraded}` |
| `POST /v1/check` | key + rate limit | Body `{text: 10–5000 chars, url?, lang?}`. Query params: `debug` (bool), `heuristic=DEFAULT_FUSION\|STRICT_SOURCE\|TEMPORAL_ONLY`, `threshold` (0–1), `strict` (bool). Returns a `PublicVerdict`. |
| `GET /v1/stories/top?n=1..100&lang=&debug=` | key + rate limit | Top-n stories by final score desc, optional language filter. Redis-cached 60 s under key `top:{n}:{lang}:{debug}` (`api/routes/stories.py:45-63`). |
| `GET /v1/stories/{story_id}?debug=` | key + rate limit | One verdict by cluster ID; 404 if absent. |
| `GET /v1/stats` | key + rate limit | KB size (live Qdrant count), fact-checker org list (deduped from Tier-0 keys), feed counts, fusion weights, thresholds (`api/routes/stats.py`). Auth-gated since the 2026-12-03 security pass (it publishes fusion weights and thresholds). |
| `POST /v1/virality` | key + rate limit | **Virality research surface (not a veracity verdict).** Body `{events: [{timestamp, user_id, tweet_id, in_reply_to_tweet_id?, kind?, text?, mentions?, user?}] (min 1), window_type?, window_value?}`. Returns `{window_type, window_value, virality_class, virality_label, probabilities{low,medium,high}, cascade_size, feature_names, model, disclaimer}`. 401 no key, 422 bad body/unknown window, 503 if the model artifact is absent (`api/routes/virality.py`). |
| `GET /v1/virality/benchmark` | key + rate limit | LOEO benchmark for the shipped virality model: per-window centroid vs logistic mean macro-F1 plus `overall_mean_macro_f1` (logistic **0.690** vs centroid 0.3935). `disclaimer` + `model` metadata included (`api/routes/virality.py`). |
| `POST /v1/ingest` | key + rate limit | Demo live-ingestion surface: `{title, content, source_key, source_name?, source_tier?, source_credibility?, label?, language?, url?, spread_count?}`. Runs the same `pipeline.process_item` path and returns the verdict, 8-stage trace, graph, items and actors (`api/routes/ingest.py`). |
| `GET /v1/ingest/timeline` | key + rate limit | Recorded demo ingest events with per-step snapshots. |
| `GET /v1/ingest/graph` | key + rate limit | Temporal graph nodes/edges, feature vector, normalized components and live heuristic arithmetic for a cluster. |
| `GET /v1/ingest/state` | key + rate limit | Current cluster's items, coordination actors and graph. |
| `GET /v1/ingest/scenario` | key + rate limit | The shipped scenario definitions (`rumor_arc` 7 steps, `bill_arc` 20 steps). |
| `POST /v1/ingest/replay` | key + rate limit | Re-ingest a named scenario in order (deterministic replay). |
| `POST /v1/ingest/reset` | key + rate limit | Clear the in-memory demo timeline (clusters unchanged). |
| `GET /v1/ingest/sources` | key + rate limit | Valid `source_key` values, names, tiers and credibility. |
| `GET /docs`, `/redoc` | none | OpenAPI UI (FastAPI default). |

Error contract: any unhandled exception returns `{"detail": "Internal error", "api_version": "v1"}` with status 500 — never a stack trace (`api/main.py:124-131`). CORS allows only GET/POST with `X-API-Key`/`Content-Type` headers from `CORS_ORIGINS` (default localhost dev ports).

### 4.3 Middleware & auth stack

Request order: **CORSMiddleware → AuditLogMiddleware → route handler**, where auth/rate-limiting are FastAPI *dependencies* (not middleware):

1. **AuditLogMiddleware** (`api/middleware/audit_log.py`): one structured JSON line per request — ts, method, path, status, latency_ms, client_ip, api_key_owner. Wrapped in try/except so logging can never break a response. Justified in-code as the IT Rules 2021 traceability trail.
2. **Auth** (`api/middleware/auth.py`): `require_api_key` reads `X-API-Key`. Lookup order: master-key env bypass (tier `partner`, 10,000 req/min) → `ApiKeyRow` lookup by SHA-256 hash in Postgres (revoked keys rejected). **Asymmetry worth knowing:** if Postgres is down, auth fails **CLOSED** (401 for everyone except master key) while rate limiting fails **OPEN** — availability of the public service beats strictness, but unauthenticated access is never granted.
3. **Rate limiting** (`api/middleware/ratelimit.py` + `db/redis_cache.py:80-100`): sliding per-minute window counter in Redis (`INCR ratelimit:{key_hash}:{minute-window}`, expire 90 s). Exceeded → 429 with `Retry-After: 60`. Redis down → allow + warn. Enforcement runs **after** auth (`rate_limited_key` depends on `require_api_key`), so an invalid key is rejected with a 401 before the counter increments, and the master key is exempt at tier `partner` (10,000 req/min). Verified working 2026-10-17 with a temporary `rate_limit_per_minute = 5` key: 12 rapid requests returned `{200: 5, 429: 7}` in 0.9 s, with `Retry-After: 60` on the rejections. (An earlier audit probe that reported the limiter "never engaged" was invalid — it authenticated with the exempt 10,000/min master key, and invalid keys are rejected 401 before the counter increments. The temporary key row was removed afterwards.)

### 4.4 Data flow: `POST /v1/check` (the main path)

```
client ──▶ POST /v1/check {text}
   │
   ├─ api/routes/check.py:99-137
   │    item_id = sha256("check:"+text)[:16]
   │    NewsItem(source="unverified_twitter", credibility=0.30, tier=3)
   │      ← every user submission enters as a Tier-3 source BY DESIGN
   │
   ├─ pipeline.process_item()                      (pipeline.py:80-106)
   │    1. annotate_language(title+" "+content, hint)
   │         → language code + coverage grade        (nlp/language_detector.py)
   │    2. _find_matching_cluster()
   │         embed("title content[:200]") via MiniLM
   │         cosine vs cached cluster centroids
   │         match if ≥ 0.70  (CHECK_MATCH_SIMILARITY_THRESHOLD,
   │          pipeline.py:44-50 — lower than the batch-dedup 0.82 because a short
   │          claim vs a long article measures ~0.73–0.78 when genuinely the
   │          same story; unrelated pairs measure <0.15)
   │    3. FakeNewsDetector.detect(cluster)          ← §4.6
   │    4. update _cluster_items / _cluster_centroids caches
   │    5. store.save_result(result, items)
   │
   ├─ optional _apply_debug_overrides()             (check.py:45-95)
   │    TEMPORAL_ONLY → final = temporal_score
   │    STRICT_SOURCE → final = 0.6·source + 0.4·content
   │    threshold=X overrides FAKE_THRESHOLD; strict=true lowers it to 0.45
   │    heuristic/threshold honored ONLY with debug=true; strict always
   │
   └─ serializers.to_public_dict(result, lang, debug)  → PublicVerdict JSON
```

The cluster-match step (step 2) is what makes paraphrase submissions reuse prior evidence — without it, every submission would be a single-item cluster where temporal and cross-source scores are structurally zero (both need ≥2 items), capping the fused score below the FAKE threshold forever (the comment block at `pipeline.py:57-66` documents exactly this failure mode).

### 4.5 Data flow: batch pipeline + source-gate recheck

`pipeline.run_pipeline()` (`pipeline.py:203-233`) runs two immortal loops side by side (`asyncio.gather`, every exception caught and logged, never dies):

- **Fetch/process loop** every `POLL_INTERVAL_SECONDS` = 300 s:
  `fetch_all_sources()` (`sources/fetcher.py:157-172`) hits all 32 RSS feeds concurrently (TCPConnector limit 20, 30 s timeout, first 30 entries per feed) → `process_batch()`: annotate languages on every item → `deduplicate(items)` (greedy embedding clustering, cosine ≥ 0.82, `core/deduplicator.py:38-76`; URL-identity fallback if embeddings unavailable) → `detector.detect(cluster)` per cluster via `asyncio.gather(..., return_exceptions=True)` → persist.
- **Recheck loop** every `SOURCE_GATE_RECHECK_SECONDS` = 1800 s (`pipeline.py:156-196`): pulls all stories flagged `awaiting_tier1_confirmation` from the store; if older than `SOURCE_GATE_MAX_WAIT_SECONDS` = 7200 s → archived as UNVERIFIED with an explanatory note appended; else if the cluster now contains any item with `source_tier ≤ 1` (a real outlet picked the story up during normal polling) → re-runs detection on the enlarged cluster and saves the new verdict.

### 4.6 The detector: four scorers → fusion → overrides → source gate

`models/detector.py::FakeNewsDetector.detect()` (lines 328–531). Every sub-scorer is individually wrapped in try/except — a component failure degrades that signal to a default (0.0 or 0.5), never aborts detection.

**Sub-scorers:**

| Scorer | Input | Output | Failure default |
|---|---|---|---|
| `ContentScorer` | cluster representative (highest-credibility item) | (score, rag_verdict, rag_confidence, matched_source/url/title) | 0.0 |
| `TemporalScorer` | spread timestamps + counts across cluster | (score, tgnn_score, virality_score) | 0.0 |
| `SourceScorer` | items' credibility values | (1 − mean credibility, breakdown list) | 0.5 |
| `CrossSourceScorer` | items' tiers | (max_tier − min_tier)/3 clamped; 0 if <2 items or same tier | 0.0 |

ContentScorer's fallback ladder (`detector.py:95-180`):
1. **RAG verdict** via `RAGScorer.score()` (§4.7) — primary.
2. If RAG unavailable/no-signal but the cluster contains Tier-0 fact-checker articles: `1 − avg(Tier-0 credibility)`.
3. **Trained content classifier** (`models/content_classifier.py`) — logistic regression on multilingual embeddings (English-trained, cross-lingual transfer to other scripts), used when the artifact exists and RAG/Tier-0 have no signal.
4. Last resort: caps/exclamation heuristic `min(caps_ratio×2 + (!+?)×0.05, 1)`.

TemporalScorer tries `ml/temporal/inference.py::TemporalInference` first (deterministic graph features — see §4.10); its fallback computes shares-per-hour normalized by 500/h ≈ viral (`detector.py:192-214`).

**Fusion** (`detector.py:366-372`): `final = clamp(0.35·content + 0.20·temporal + 0.30·source + 0.15·cross)` — weights live in `config/settings.py:51-54` with an import-time assert that they sum to 1.0, and a "DO NOT CHANGE without user approval" comment.

**Post-fusion rule chain, in order:**
1. **Tier-0 hard override** (`models/detector.py:402`): scan items for the first one whose source passes `is_tier0_override_eligible()` (`config/sources.py:298-303`: tier==0 AND is_fact_checker AND NOT is_government — this flag is precisely how PIB Fact Check stays a signal-only source). Label `fake/misleading` → `final = max(final, 0.85)`, verdict FAKE; `real/true/verified` → `min(final, 0.25)`, verdict REAL. First match wins.
2. **RAG-verdict floor/ceiling** (`detector.py:388-394`): only when no Tier-0 verdict exists and `rag_confidence ≥ 0.70`: RAG FAKE → `max(final, 0.65)`; RAG REAL → `min(final, 0.30)`. The rationale comment in `config/settings.py:71-79` is important: a single-item submission mathematically caps at `0.35×0.9 + 0.30×0.7 = 0.525` (temporal and cross-source are structurally 0), which can *never* reach the 0.60 FAKE threshold — so a confident RAG/Groq verdict must be allowed to clear the bar on its own.
3. **Label thresholds**: `≥ 0.60` FAKE, `≤ 0.35` REAL, else UNVERIFIED (env-overridable).
4. **Confidence**: `|final − 0.5| × 2 × coverage_multiplier` (strong 1.00 / partial 0.90 / weak 0.75 / none 0.60).
5. **Topic tags**: keyword scan against `HIGH_RISK_TOPICS` (electoral, communal, security, health, financial, celebrity, disaster — bilingual EN/HI keyword lists, `config/settings.py:119-148`).
6. **Source gate** (`apply_source_gate`, `detector.py:289-314`): if `final ≥ FAKE_THRESHOLD` AND topic is high-risk AND no cluster item has `source_tier ≤ 1` → relabel UNVERIFIED, set `awaiting_tier1_confirmation=True`, append a `[SOURCE GATE: ...]` debug bracket. This is the anti-"celebrity death" mechanism: breaking genuine news looks exactly like disinformation in its first minutes, so the FAKE label is withheld until a credible outlet confirms or 2 hours elapse.
7. **Coordination signals** (`detector.py:516-526`): best-effort call into `actors/detector.py::detect_actors`; if a suspicious actor cluster is found, sets `cib_detected=True`, records `actor_cluster_id`, appends a plain-language sentence. Failures are swallowed.

**Explanation generation** (`detector.py:420-477`) builds human-readable sentences grounded in the *final* label (not the raw RAG sub-signal, which could contradict the label after fusion), quotes the actual matched fact-check headline (truncated at 140 chars), adds low-credibility-channel / fast-spread observations when those scores are high, and always ends with a language-coverage honesty sentence. The serializer later strips `[SOURCE GATE: ...]` brackets from the public copy (`api/serializers.py:27,67`).

### 4.7 RAG subsystem

Write path (two entry points, one shared format):
- `rag/ingester.py` — 14 `FeedSource` entries (counted in source), fetches latest window per feed, extracts a verdict from title/content with keyword heuristics (`extract_verdict`), embeds `"{title} {content[:200]}"` with `paraphrase-multilingual-MiniLM-L12-v2` (384-dim), upserts into Qdrant collection `indian_fakenews_kb`. IDs are SHA-256 URL hashes → upserts are idempotent.
- `rag/backfill.py` — deep-archive crawler: WordPress REST API (`/wp-json/wp/v2/posts`) where available, `?paged=N` RSS otherwise. Checkpoints per source+page in `data/backfill_checkpoint.json` (Ctrl-C safe; a checkpoint value of 99999 marks a source complete/skipped). Embeds in batches of 64. Reuses ingester constants/functions so points stay idempotent.

Read path (`rag/rag_scorer.py::RAGScorer.score`, lines 72–149):
1. Re-detect language + coverage; look up multiplier.
2. Embed claim (same canonical text format as ingestion — enforced by `rag/embedder.py::build_rag_text`).
3. Qdrant `query_points`, top_k=5 (`rag/knowledge_base.py:54-88`).
4. Band on max similarity:
   - `> 0.92` → use top hit's verdict directly, no LLM. Verdict→fake_score mapping: fake/false/misleading/fabricated → 0.9; real/true/verified/correct → 0.1; else 0.5. Confidence = sim × coverage_mult.
   - `0.40 – 0.92` → ask Groq (`llama-3.3-70b-versatile`, temperature 0, max_tokens 100) with the claim + top-3 matches as context, demanding strict JSON `{"verdict", "confidence"}`; parser tolerates prose/fences around the JSON. Groq unset/down/non-200/unparseable → fall back to similarity-blended score `0.5 + (fake_score − 0.5) × sim`.
   - `< 0.40` → return None → ContentScorer falls through to its fallback ladder.
5. Every failure mode logs a warning and returns None/[] — RAG can never crash detection.

### 4.8 Ingestion & collection subsystems

- `sources/fetcher.py` — the RSS poller described above; also defines `NewsItem`, the frozen dataclass contract used everywhere (id/title/content/url/source_key/source_name/source_credibility/source_tier/published_at/language/rag_language_coverage/topic_tags/spread_count/spread_timestamps/label).
- `sources/twitter_stream.py` (~19 KB) — **parked**: full X API client + graph-store writer (`NewsNode`, `UserNode`, `ShareEdge`, `GraphStoreWriter`) requiring a paid bearer token. Its node/edge classes are imported by the Telegram monitor, so the file stays load-relevant even parked.
- `sources/telegram_monitor.py` — dual-purpose design: score new channel posts through the detector AND record forward chains as ShareEdges for future TGN training data. Uses Telethon with a persistent session in `data/telegram.session`. Not runnable in India per docs (June 2026 ban) — **Open question:** external claim, unverifiable from code.
- WhatsApp: no monitor exists anywhere in the tree; documented permanent blind spot.

### 4.9 Persistence layer

**Postgres** (`db/postgres_store.py`, `db/models.py`, SQLAlchemy 2.0 async + asyncpg):
- Tables: `news_items` (PK `id:String(16)`, FK `cluster_id` → detection_results), `detection_results` (PK `cluster_id`, indexed `label`, `final_score`, `awaiting_tier1_confirmation`, `language`, `scored_at`; composite index `ix_results_label_score(label, final_score DESC)` for the top-N query), `api_keys` (PK `key_hash`, tier free|pro|partner, revoked flag).
- `connect()` runs `Base.metadata.create_all` — schema is created at startup, no Alembic migrations in practice despite alembic being a declared dependency.
- **In-memory mirror:** every write goes to `_mem_results`/`_mem_pending` dicts *first*, then attempts the DB write; reads prefer memory. DB down → everything still works within the process. This is why the next point matters:
- **`shared_store` singleton** (`postgres_store.py:266-273`): `pipeline.py` and `api/main.py` must share one instance, because in degraded mode two instances would hold *different* in-memory mirrors and `/v1/check` results would be invisible to `/v1/stories/top`.

**Redis** (`db/redis_cache.py`): generic JSON cache (60 s TTL on top-stories responses) + the rate-limit counters. Fully optional.

**Qdrant**: the fact-checker KB (§4.7). Optional at runtime — absence disables the primary content signal, not the platform.

**Neo4j**: declared in settings and requirements, referenced by deployment docs as "Phase 5+", but **no code in the repo connects to it** — graph edges are meant to buffer in memory/JSONL per `docs/deployment.md:52`.

### 4.10 Research half: `ml/`, `graph/`, `actors/`

**Data pipeline (PHEME):**
`ml/data/loader.py::load_pheme_rnr` walks `data/pheme/pheme-rnr-dataset/{event}/{rumours|non-rumours}/{thread_id}/` for the five PHEME events (charliehebdo, ferguson, germanwings-crash, ottawashooting, sydneysiege), normalizing each thread into a dict (source tweet + reactions + annotations + structure). The dataset is present locally (`data/pheme/...` + a 242 MB tarball) and pre-compiled into `data/processed/pheme_cache.pkl` (253 MB, verified present).

**Evaluation protocol:**
- `ml/data/truncate.py` — early-window truncation: keep events within the first N minutes, or the first N interactions.
- `ml/eval/loeo.py` — leave-one-event-out splits: 5 splits, each holding out one entire event (tests cross-event generalization, much harsher than random splits).
- `ml/eval/virality.py` — per-event tertile binning (33rd/66th percentile of reaction counts) → low/medium/high virality classes. Per-event thresholds neutralize the fact that some events are simply bigger.
- `ml/eval/metrics.py` — Macro-F1, accuracy, MAE (time-to-peak hours), expected calibration error (10 bins).

**Models:**
- Baseline (`ml/temporal/baseline.py`): 14 handcrafted graph features (`ml/data/features.py`: node/user/tweet counts, edge counts by type, cascade_size, depth, span, inter-event delta stats) → nearest-centroid classifier + constant-mean regressor. Committed evidence: `docs/baseline_metrics.json` — best Macro-F1 **0.489** at the 30-minute time window (accuracy 0.515, ECE 0.116); count-windows score worse (0.30–0.33); MAE is a flat 1.44 because the regressor predicts the training mean.
- TGN (`ml/temporal/tgn.py`): hand-rolled encoder — linear node projection to hidden 64, cosine `TimeEncoder(16)`, message MLP over `[src_mem, dst_mem, edge_feats, time_emb]`, **GRUCell memory updates applied to the destination node in timestamp order**, mean-pooled readout. `MultiTaskHead` (`ml/temporal/heads.py`): shared MLP → 3-class classifier + scalar regressor. Training loss = CrossEntropy + 0.1 × MSE(time-to-peak). Sweeps windows {30,60,120 min} × {10,25,50 interactions} across LOEO splits and writes `data/processed/tgn_metrics.json`. **That file does not exist** (verified: `data/processed/` holds `baseline_metrics.json`, `content_classifier_metrics.json`, `temporal_benchmark.json`, `pheme_cache.pkl`) — the TGN training scaffold has not produced committed results.
- Production bridge (`ml/temporal/inference.py`): `TemporalInference.score_cluster()` converts a StoryCluster to a temporal graph (`ml/adapters.py` synthesizes pseudo-Twitter events from NewsItems, including synthetic "spread user" events from `spread_timestamps`), extracts features, and computes `tgnn_score = clamp(0.35·rate_norm + 0.40·cascade_norm + 0.25·depth_norm)`. `temporal_score` is an **alias of tgnn_score** — deterministic heuristic, explicitly NOT the trained TGN (honesty decision B-1b, enforced by test `test_temporal_inference_is_deterministic_heuristic`).

**Graph builder** (`graph/builder.py`): threads → heterogeneous graph with user and tweet nodes; edge types authored / reply / reply_user / mention; missing reply parents degrade to a star cascade around the source tweet so sparse PHEME layouts still produce usable graphs; emits cascade_size/depth/span_seconds.

**Coordination detection** (`actors/`):
1. `traces.py::build_user_traces` — per-user behavioral profile: hashtag/domain/url/mention/retweet frequency maps + active-hour histogram + event count + time bounds.
2. `cluster.py::vectorize_trace` — sparse dict vector (`prefix:key` → weight); pairwise cosine over shared keys; edges kept above `min_similarity` (default 0.1 at graph level, 0.5 in production wiring), sorted by similarity, optionally trimmed by `top_frac`.
3. Connected-components clustering is the default (explicitly labeled "Phase 0 baseline"); an opt-in Louvain path (`method="louvain"` via `nx.community.greedy_modularity_communities`) is also implemented, clusters need ≥2 members, `suspicion_score = min(1, avg_similarity × (1 + 0.1×(size−2)))`.
4. `detector.py::detect_actors(min_similarity=0.5, top_frac=0.5)` adapts NewsItems into pseudo-events (`adapters.py`) and is invoked at the tail of every `detect()` call.

### 4.11 Frontend surfaces

Pure static files served by FastAPI — zero build step, zero business logic client-side:

- `web/index.html` — Tailwind CSS via CDN (`cdn.tailwindcss.com?plugins=forms,container-queries`), anime.js 3.2.2 via jsDelivr, `assets/js/tailwind-config.js`, `assets/js/main.js`.
- `web/assets/js/main.js` (366 lines) — the entire client: API key from `localStorage` with `DEFAULT_DEMO_KEY` fallback (`main.js:4-18`), `apiGet/apiPost` wrappers sending `X-API-Key`, raw verdict labels (`FAKE`/`REAL`/`UNVERIFIED`, `main.js:50-68`), and init functions for mobile nav, FAB focus, evaluator health/stats/injection/logs, monitoring tabs/deep-scan/strict-toggle/story-volume slider.
- `web/evaluator.html` — manual injection form wired to `/v1/check?debug=true` with `heuristic`/`threshold` params; renders `score_breakdown`.
- `web/monitoring.html` — FLAGGED tab (`/v1/stories/top`, n driven by the Ingest_Vol slider), OVERVIEW tab (`/v1/stats`), Deep Scan (`/v1/check` with strict toggle).
- Buttons with no backend route to `/soon` ("Way too eager for our product ? You will have to wait as it is in active developement !!").

### 4.12 Package map

```
run.py               entry point + demo seeder
pipeline.py          orchestrator: process_item / process_batch / recheck / run_pipeline
config/              settings.py (all constants, env overrides) · sources.py (35-source registry)
core/deduplicator.py StoryCluster + embedding clustering
nlp/                 language_detector.py (script ranges + Hinglish markers) · multilingual_embedder.py (MiniLM singleton)
rag/                 ingester.py · backfill.py · knowledge_base.py (Qdrant read) · rag_scorer.py (bands + Groq) · embedder.py
models/detector.py   DetectionResult + 4 scorers + fusion + overrides + source gate
db/                  models.py (ORM) · postgres_store.py (+in-memory mirror, shared_store) · redis_cache.py
api/                 main.py · routes/{check,stories,stats,virality,ingest}.py · middleware/{auth,ratelimit,audit_log}.py · serializers.py
sources/             fetcher.py (RSS) · twitter_stream.py (parked) · telegram_monitor.py (blocked)
ml/                  data/ (PHEME loader, truncation, features, datasets) · eval/ (LOEO, virality, metrics) · temporal/ (baseline, tgn, heads, inference) · adapters.py
graph/               builder.py (temporal graphs) · adapters.py
actors/              traces.py · cluster.py · detector.py · adapters.py
alerts/              placeholder (__init__.py only — nothing implemented)
scripts/             build_cache.py · train_baseline.py · train_tgn.py · run_coordination.py   (bootstrap via scripts/_bootstrap.py)
web/                 index/evaluator/monitoring/soon.html + assets/{css,js,images}
tests/               unit · ml · nlp · rag · smoke · blackbox · integration · quality + root-level suites — 501 tracked tests (excludes 169 uncommitted e2e tier tests)
```

---

## 5. KEY DECISIONS

For each major choice: what was chosen, what the realistic alternatives were, and why this one won (evidence: code comments, docs, git history).

**5.1 FastAPI + async Python (vs Flask/Django, microservices)**
Chosen: single-process FastAPI app with asyncio background tasks. Alternatives: Flask (sync — feed fetching of 30 sources would need threads), Django (heavier ORM/admin not needed), separate worker processes + queue (ops burden a student project can't babysit). Won because the workload is almost entirely I/O-bound (RSS fetches, Qdrant/Groq/DB calls) and asyncio handles it with one dependency-free process; `asyncio.gather(return_exceptions=True)` gives fan-out resilience in ~5 lines.

**5.2 One multilingual embedder: `paraphrase-multilingual-MiniLM-L12-v2` (384-dim)**
Alternatives: fine-tuned MuRIL/IndicBERT (listed in novelty.txt as the ambition; rejected per `TEAMMATES.md:74` — "No GPU, 16GB RAM laptop. Fine-tuning would take 12+ hours and likely crash"); per-language models (operational nightmare); TF-IDF (see 5.3). Won because it covers all nine target languages + Hinglish out of the box, is small enough for CPU inference, and one vector space lets dedup, cluster-matching, and RAG share infrastructure. MuRIL survives as an optional future path (todos.md C-4).

**5.3 Embedding-based deduplication (TF-IDF explicitly forbidden)**
`core/deduplicator.py` and `sources/fetcher.py` docstrings both state the rule: TF-IDF whitespace tokenization silently fails on Devanagari/Tamil/etc. (no whitespace word boundaries in the relevant sense and vocabulary sparsity), producing silent garbage instead of errors. Cosine similarity on multilingual embeddings works across scripts and even cross-language paraphrases. Two calibrated thresholds: 0.82 for article-vs-article batch dedup, 0.70 for short-claim-vs-article matching (empirically justified in `pipeline.py:44-50`).

**5.4 Qdrant as the vector KB (vs pgvector, FAISS, Chroma, Elasticsearch)**
Chosen: Qdrant in Docker. Alternatives: pgvector (couples KB to the optional Postgres — violates graceful degradation since RAG should survive a Postgres outage), FAISS (library, not a service; no payload filtering/persistence story for a demo), Chroma (fine, but Qdrant's docker one-liner + async client won). The decisive property: Qdrant down → `KnowledgeBase.search` returns `[]` → RAG returns None → heuristics take over. The KB is an *enhancement*, not a dependency.

**5.5 Groq `llama-3.3-70b-versatile` for mid-band adjudication only**
The LLM is deliberately scoped: it arbitrates only the ambiguous 0.40–0.92 similarity band, must answer in strict JSON, temperature 0, 100 tokens. Alternatives: OpenAI/Claude APIs (paid — student budget), local LLM (RAM constraints), LLM-as-primary-judge (slow, costly, non-deterministic for every check). Won because it's free-tier, fast, and the band design means the system is fully functional with `GROQ_API_KEY` unset.

**5.6 Weighted linear fusion + hard overrides instead of a trained classifier**
The core scoring decision. Alternatives: end-to-end ML classifier (needs labeled Indian multilingual data that doesn't exist at required coverage — TEAMMATES.md Task 1/2 exist precisely to build this later), pure LLM judgment (non-deterministic, unexplainable, costly), pure RAG (fails outside KB coverage). Won because: (a) every input to the formula is inspectable and explainable to a regulator/journalist; (b) hard overrides encode *ground truth* (fact-checker verdicts) above model opinion; (c) weights are frozen and version-controlled with an assert. The planned upgrade path (logistic regression on frozen embeddings, `models/train_classifier.py`) slots into ContentScorer's fallback slot without touching fusion.

**5.7 Four-tier source registry with a government exclusion flag**
Tier 0 fact-checkers (hard override) / Tier 1 majors / Tier 2 mainstream+regional / Tier 3 social. The subtle decision: PIB Fact Check is government-run, so `is_government=True` permanently bars it from Tier-0 override eligibility regardless of its tier number (`config/sources.py:204-215`, `is_tier0_override_eligible`). Alternative: trust any "fact-checker" label. Won because a state actor's fact-checks shouldn't be able to hard-override verdicts about the state itself — an integrity-preserving design choice, documented in TEAMMATES.md rule #3.

**5.8 The source gate (withhold FAKE pending confirmation)**
Alternative: publish the raw fused score immediately (faster, simpler). Rejected because high-risk breaking news (disasters, celebrity deaths, election claims) is indistinguishable from coordinated disinformation in its first hour — labeling genuine tragedies FAKE is the worst possible failure for a public-trust tool. Cost: latency (30-min rechecks, 2-h horizon) — accepted for high-risk topics only, keyed off bilingual keyword tags.

**5.9 Weak-language honesty multipliers**
Coverage grades (strong/partial/weak/none) multiply confidence by 1.00/0.90/0.75/0.60 and force a public `coverage_warning` in the serializer (required, not optional). Alternative: uniform confidence (dishonest in Tamil where fact-checker coverage is thin) or refusing to answer (abandoning exactly the users who most need the tool). This is the project's signature ethical stance and it's enforced at three layers: detector confidence, RAG scorer, serializer warning.

**5.10 Graceful degradation everywhere — with asymmetric failure policy**
Every external service is optional at runtime: Postgres → in-memory mirror; Redis → cache misses + rate-limit fail-open; Qdrant/Groq/torch → heuristic fallbacks; pipeline loops catch-all-and-continue. The asymmetry (auth fail-CLOSED, rate-limit fail-open) is deliberate and documented in §4.3. Alternative: require the full stack (cleaner architecture, fragile demos). Won because the founding engineering rule (`docs/report_deepseek.md` §8) is that a live demo must survive a dead Docker daemon.

**5.11 Vanilla HTML/JS frontend (after deleting React AND Streamlit)**
Git history shows the journey: original phase-1 frontend → Nitin's Vite/React merge → Streamlit dashboard → final consolidation to four static HTML pages served by FastAPI (commit `frontend redesign done`, progress.md cleanup notes). Alternatives kept losing because: React needed a build pipeline and node_modules for what is fundamentally three forms calling one API; Streamlit couldn't do the custom brutalist design and added a second server. Won on: zero build step, zero JS dependencies beyond CDN Tailwind/anime.js, trivially hosted by the API itself.

**5.12 Hand-rolled TGN-style encoder + LOEO evaluation**
Alternatives: torch-geometric's TGN library implementation (torch-geometric is even in requirements.txt), published CasCN/TGNF/TTT codebases. Chosen hand-rolling a minimal GRU-memory encoder because: full reproducibility on CPU, no dependency-version roulette near a deadline, and the research contribution is the *evaluation protocol* (early-window truncation × LOEO × per-event tertiles) more than the architecture. Honest caveat encoded in the codebase itself: the trained TGN has no committed metrics (`tgn_metrics.json` absent), so production uses the deterministic feature-based scorer instead (decision B-1b, below).

**5.13 Deterministic heuristic temporal signals in production (B-1b)**
Decision recorded in progress.md (2026-08-18): wire the *unvalidated* TGN into live scoring, or rename the field? Chose rename: UI says "Temporal Risk", serializer docstring states the fields are heuristic signals, a test pins determinism. Alternative (wiring the TGN) risked shipping an unevaluated model days before the viva. This is rare and commendable: the codebase refuses to overclaim its own ML.

**5.14 Connected components as the default coordination clustering (Louvain now implemented)**
`actors/cluster.py` keeps connected components as the default (docstring marked "Phase 0 baseline") because they need zero dependencies and are deterministic, but it now also ships an opt-in Louvain path (`method="louvain"` via `nx.community.greedy_modularity_communities`, todos.md C-2 complete). The trace/edge contracts (the actual contribution) don't change either way.

---

## 6. PREREQUISITE KNOWLEDGE

A zero-background reader should learn these, roughly in this order. Each item lists what to learn and where this project exercises it.

**Stage 1 — Python foundations**
1. Modern Python: type hints, dataclasses (`NewsItem`, `DetectionResult`, `PublicVerdict` are all dataclasses), `typing.Optional/Literal`.
2. `asyncio`: coroutines, `await`, `asyncio.gather(..., return_exceptions=True)`, background tasks, `asyncio.Lock` — the whole codebase is async; understand why I/O-bound work benefits.
3. Virtual environments + pip/uv (`requirements.txt`, `.venv`).

**Stage 2 — Web services**
4. HTTP/REST basics: methods, headers, status codes, JSON bodies.
5. FastAPI: routes, Pydantic request models, dependency injection (`Depends(rate_limited_key)` chains auth→rate-limit), middleware, lifespan events, static file serving, OpenAPI docs.
6. CORS — why `api/main.py` whitelists origins/headers.

**Stage 3 — Data stores**
7. Relational basics + PostgreSQL: tables, PK/FK, indexes (see the composite index on label+score), upserts.
8. SQLAlchemy 2.0 async ORM: `Mapped`/`mapped_column`, async sessions, `create_all`.
9. Redis: get/set with TTL, INCR counters — maps directly to the 60 s response cache and sliding-window rate limiter.
10. Docker fundamentals: enough to run `docker run` for qdrant/postgres/redis and understand "service down" scenarios.

**Stage 4 — NLP essentials**
11. Text embeddings: what a 384-dim vector is, cosine similarity, why semantic similarity ≠ keyword overlap.
12. Sentence-transformers: loading `paraphrase-multilingual-MiniLM-L12-v2`, encoding batches.
13. Multilinguality + Unicode: script ranges (Devanagari vs Bengali vs Tamil blocks), why Hinglish breaks standard detectors, code-mixing.
14. The RAG pattern: embed → vector search → context-augmented LLM call; similarity-band routing (>0.92 / 0.40–0.92 / <0.40 here).
15. Vector databases: collections, points, payloads, top-k search (Qdrant specifics).
16. LLM API usage: chat-completions shape, temperature, structured-output prompting (strict JSON), graceful parse failures.

**Stage 5 — Classical ML**
17. Classification vs regression; train/test discipline.
18. Metrics used here: precision/recall/F1 (and why Macro-F1 for imbalanced classes), MAE, calibration/ECE.
19. Cross-validation → leave-one-event-out (group-wise holds-out; why random splits leak event-specific signal).
20. Quantile binning (per-event tertiles for virality labels).
21. scikit-learn basics (centroid classifiers, logistic regression — the baseline and the planned classifier both use them).

**Stage 6 — Graphs & deep learning**
22. Graph concepts: nodes/edges, cascades/diffusion trees, depth/span, connected components.
23. PyTorch fundamentals: tensors, `nn.Module`, training loop, optimizer, loss composition (CE + weighted MSE).
24. Sequence models: GRU cells (the TGN memory updater), embeddings, MLP heads, multi-task learning.
25. Temporal GNNs conceptually: time encoders, message functions, memory updates — enough to read `TGNEncoder.__call__` line by line.
26. (Awareness level) community detection: connected components vs Louvain modularity.

**Stage 7 — Domain & ops**
27. Misinformation-domain concepts: fact-checking workflows, source credibility tiers, coordination/inauthentic behavior (CIB), the PHEME benchmark, veracity vs virality as orthogonal axes.
28. RSS/feedparser, aiohttp client patterns, polite crawling (delays, checkpoints, idempotent upserts).
29. Windows Task Scheduler / cron for the ingester cadence; GitHub Actions basics (CI config exists in `.github/`).
30. Testing with pytest: fixtures, monkeypatch/mock of external services (`tests/conftest.py` mocks Qdrant/Postgres/Groq entirely), async tests.

Time estimate for a motivated beginner: stages 1–3 ≈ 2–3 weeks, stage 4 ≈ 2 weeks, stage 5 ≈ 1 week, stage 6 ≈ 2–3 weeks, stage 7 ≈ 1 week — roughly two months to fully understand every module.

## 7. EXPLAIN IT TWO WAYS

### 7a. To a 10-year-old

Imagine your friend shows you a message on their phone: *"School is cancelled forever!!! Share this with everyone before they hide it!!!"* Is it true? You don't know — but grown-ups on the internet argue about messages like this all day, and sometimes scary lies spread really fast and hurt people.

NetSentry is like a **robot detective for rumors**. Here's how it works:

1. **The robot reads a LOT.** Every day, special truth-detector teams in India (like fact-checker clubs) write reports saying "this rumor is FALSE" or "this one is TRUE." The robot saves all those reports in a giant library in its memory.
2. **You ask it a question.** You paste the weird message into its website.
3. **It checks the library.** Has any truth-detector club already written about this exact story? If yes — instant answer, and it tells you *who* said it and gives you the link.
4. **If nobody wrote about it yet**, it looks for other clues: Is the message SHOUTING WITH LOTS OF !!! ? Is it spreading super-duper fast? Are trustworthy newspapers (the kind that check facts before printing) also talking about it? Each clue gets points, the points get added up, and out comes an answer: **"Probably False," "Probably True,"** or — and this is the smart part — **"I Don't Have Enough Evidence Yet."**
5. **It's honest about not knowing.** If the message is in a language where there aren't many truth-detector clubs (like some Indian languages), the robot says: "Careful, I'm less sure about this one." It would rather say "I don't know" than guess wrong.

And there's a second robot game inside: watching how stories jump from person to person, like tracking how a sneeze spreads through a classroom — if a tiny group of accounts all push the same story at the same time like they planned it, the robot flags that too.

### 7b. To a domain expert

NetSentry is a two-track system sharing one async Python process. Track one is a production claim-verification service: claims are embedded with `paraphrase-multilingual-MiniLM-L12-v2` into a shared 384-dim space used for both greedy transitive-closure clustering of fetched articles (cosine ≥ 0.82) and asymmetric short-claim-to-cluster matching (≥ 0.70), then scored by a late-fusion ensemble — content (RAG over a Qdrant KB of ~22,978 Indian fact-checker vectors (verified 2026-10-17) with three-band routing: direct verdict >0.92, Groq llama-3.3-70b adjudication 0.40–0.92, heuristic fallback <0.40), temporal burst features, source-credibility inversion over a four-tier registry, and cross-tier disagreement — fused at frozen weights 0.35/0.20/0.30/0.15 with rule-based post-processing: Tier-0 fact-checker verdict floors/ceilings (0.85/0.25) excluding government sources via an explicit flag, RAG-confidence-gated floors (0.65/0.30 @ conf ≥0.70) to overcome the structural score ceiling of single-item clusters, a high-risk-topic source gate that downgrades unconfirmed FAKE calls to UNVERIFIED with a 30-min recheck / 2-h TTL state machine, and language-coverage confidence penalties (×0.60–1.00) surfaced as mandatory public `coverage_warning` fields. Track two is the research contribution: early-window cascade forecasting on PHEME under leave-one-event-out with per-event tertile virality binning, comparing a 14-feature centroid baseline (best Macro-F1 0.489 @ t+30min) against a hand-implemented TGN-style encoder (GRU memory updates in event-timestamp order, cosine time encoding, multi-task classification + time-to-peak regression heads); plus unsupervised coordinated-behavior detection via sparse behavioral-trace cosine similarity graphs and connected-component clustering, wired best-effort into live scoring as CIB flags. Engineering-wise: graceful degradation is systemic (in-memory store mirror behind a process-wide singleton, fail-open rate limiting vs fail-closed auth, optional Qdrant/Groq/torch), the API surface is a minimal authenticated `/v1` contract with audit logging motivated by India's IT Rules 2021 traceability obligations, and — notably — the codebase enforces honesty about itself: production temporal signals are deterministic heuristics explicitly labeled as such because the trained TGN lacks committed evaluation evidence.

---

## 8. HOW TO PITCH THIS IN AN INTERVIEW

**The 60-second narrative:**

> "Misinformation in India spreads faster than fact-checkers can respond, and existing tools have two blind spots: they only label content after a cascade matures, and they're English-centric. I built NetSentry, a platform that gives honest verdicts — `FAKE`, `REAL`, or `UNVERIFIED` on the API — for claims in nine Indian languages. It continuously ingests every article from six Indian fact-checking organizations into a vector knowledge base, so when a user submits a claim we can match it against known debunks, adjudicate ambiguous matches with an LLM, and fuse that with source credibility, spread velocity, and cross-source disagreement signals. The key design constraint was honesty under uncertainty: we penalize confidence in weakly-covered languages, hard-override with fact-checker verdicts but refuse to call breaking high-risk news fake until a credible outlet confirms it, and we never present a heuristic signal as a trained model. On the research side, I evaluated early-window virality forecasting on PHEME under leave-one-event-out — our baseline hits 0.49 Macro-F1 from just the first 30 minutes of propagation — plus unsupervised coordination detection from behavioral-trace similarity graphs. Everything degrades gracefully: kill Postgres, Redis, Qdrant, and the LLM key, and the platform still returns verdicts."

**Deep-dive points an interviewer will likely probe, with your answers ready:**

1. **"Why linear fusion instead of a learned model?"** — No labeled multilingual Indian training data existed; the fusion inputs are individually interpretable (regulator/journalist-friendly); ground-truth fact-checker verdicts are encoded as overrides above the model rather than as training signal. The upgrade path is designed: logistic regression on the frozen embeddings slots into ContentScorer's fallback position without touching weights (TEAMMATES.md Task 2). Being able to explain *why* each weight exists beats an unexplainable 2% F1 gain here.

2. **"Walk me through the source gate."** — High-risk topics (keyword-tagged, bilingual) scoring ≥0.60 with no Tier-1 outlet in the cluster get relabeled UNVERIFIED, enter a recheck queue polled every 30 minutes, and either resolve when polling picks up mainstream coverage (re-detection runs on the enlarged cluster) or archive as UNVERIFIED after 2 hours. Motivation: genuine disasters are temporally indistinguishable from disinformation in hour one; false FAKE labels on real tragedies destroy product trust irrecoverably.

3. **"Your temporal scores — are those your GNN?"** — Answer honestly, because the codebase already does: no. Live `tgnn_score`/`virality_score` come from deterministic graph features (spread rate, cascade size, depth). The TGN-style GRU-memory encoder exists and trains, but has no committed LOEO metrics, so a recorded decision (B-1b) chose labeling honesty over wiring an unevaluated model. Then pivot to what IS validated: the baseline's committed metrics and the evaluation protocol itself (early windows × LOEO × per-event tertiles).

4. **Possible follow-ups:** dedup thresholds (0.82 batch vs 0.70 asymmetric claim-matching — empirical calibration documented in `pipeline.py:44-50`); why auth fails closed while rate limiting fails open; why PIB Fact Check can never trigger overrides (`is_government` flag); idempotent ingestion via URL-hash IDs; the single-process asyncio concurrency model and its limits.

**Impact framing (be careful to stay truthful):** impact = working end-to-end platform + 500 tracked passing tests + committed baseline evidence + honest-uncertainty design, NOT "deployed at scale" or "X users served." Interviewers respect the distinction.

---

## 9. PROJECT STATUS

Verified 2026-12-03: `python -m pytest tests/ --ignore=tests/e2e -q` → **492 passed**, plus `tests/e2e/test_ingestion_demo.py` → **9 passed** = **501 tracked, 0 failed**. The 2026-11-28 baseline was 473.

### Fully built and working
- FastAPI service: all routes (§4.2), auth/rate-limit/audit middleware, CORS, error contract, OpenAPI docs.
- Detection pipeline end-to-end: RSS fetch → language annotation → embedding dedup → cluster matching → 4-scorer fusion → overrides → source gate → coordination flags → persistence → public serialization.
- RAG subsystem: ingester (14 feeds), checkpointed backfill, band-routed scorer with Groq adjudication, coverage multipliers.
- Source-gate recheck loop (30-min cadence, 2-h archive).
- Vanilla frontend: all pages wired to live APIs (no dead buttons; unwired ones route to `/soon`).
- Demo mode: `python run.py --seed-demo` works offline (in-memory store, heuristic fallbacks).
- Research baseline: PHEME loader + cache (253 MB pickle present), LOEO protocol, virality binning, centroid baseline with committed metrics (`docs/baseline_metrics.json`, best Macro-F1 0.489 @ 30-min window).
- Coordination detection: traces → similarity graph → components, wired into live detection.
- Test suite: 501 tracked tests across unit/ml/nlp/rag/smoke/blackbox/integration/quality layers, zero network required (conftest mocks all externals).
- CI workflows exist under `.github/` (branches wired per git log; **Open question:** current pass status of the remote CI not verifiable from this machine).

### Partial
- **TGN training scaffold**: complete trainer code, but no `tgn_metrics.json` — never trained to completion / results not committed.
- **Live temporal signals**: deterministic heuristics standing in for the TGN (deliberate B-1b decision, honestly labeled).
- **Content scoring**: English-trained logistic-regression classifier on the multilingual embedder (~40K rows, cross-lingual transfer for other scripts); the caps/exclamation heuristic remains only as a final fallback when the classifier artifact is absent.
- **Verdict extraction at ingest**: keyword heuristics; improvement planned (todos.md B-4).
- **Telegram/Twitter monitors**: fully written, neither live (Telegram blocked per docs; Twitter paid).
- **Neo4j integration**: declared in config/deps/docs, zero connecting code.

### Missing / broken (verified; resolved items struck)
- ~~`scripts/build_cache.py`, `scripts/train_tgn.py`, `scripts/run_coordination.py` crash on import~~ — FIXED: no `netsentry` references remain; `tests/test_script_entrypoints.py` guards the CLIs.
- ~~`run.py:187` prints a Streamlit dashboard command~~ — FIXED: banner prints `/monitoring`, no Streamlit string in `run.py`.
- ~~`configs/default.yaml` referenced by ML defaults doesn't exist~~ — FIXED: `config/ml_default.yaml` exists and is loaded explicitly by `ml/temporal/baseline.py`/`tgn.py` (there is no `configs/default.yaml`).
- `alerts/` package is an empty placeholder.
- ~~No Docker/compose packaging (todos.md D-1 open)~~ — DONE: `Dockerfile` + `docker-compose.yml` exist, pinned by `tests/test_docker_delivery.py`.
- Punjabi remains `weak` coverage with no dedicated fact-checker found (deployment.md).

### Step-by-step TODO (ordered; merges todos.md Phase B/C/D with verified breakage)

1. ~~Fix the three broken scripts~~ — DONE (see above); smoke-test each before the showcase.
2. ~~Remove the stale Streamlit line from `run.py`'s banner~~ — DONE.
3. B-3: collect labeled datasets → `data/datasets/combined_train.csv` (TEAMMATES.md Task 1 schema), train logistic-regression-on-embeddings classifier, wire into `ContentScorer` behind the existing fallback ladder, add tests.
4. B-4: improve RAG verdict extraction (rule set + optional Groq assist at ingest time) + tests.
5. C-1: restore explicit ML config (`config/ml_default.yaml`) and point loaders at it.
6. C-3: run `train_tgn.py` to completion; commit `data/processed/tgn_metrics.json`; only then decide whether to wire the TGN or keep the heuristic (revisit B-1 with evidence).
7. C-2: Louvain option in `actors/cluster.py` behind the existing edge contracts (+ tests).
8. D-1: docker-compose for api + qdrant + postgres + redis; D-3/D-4: fresh-machine demo runbook + screenshots; D-5: doc consistency sweep (several docs still reference Streamlit/React surfaces).
9. Optional: C-4 MuRIL path, C-5 weighted SourceScorer (needs team approval — weights are frozen by policy).

---

## 10. MY ROLE

Evidence base: `git log` (40 commits, two authors), `docs/novelty.txt` (team roster), `docs/TEAMMATES.md` (task assignments), `docs/progress.md` (work log). Caveat: much of this project was built with AI assistance, so commit authorship reflects who drove the work, not necessarily who typed every line; merged histories can also blur attribution.

**Team** (novelty.txt): Ansh Mehta, Arpan Goyal, Nitin Gupta, Harsimar Singh Chaggar — CPG-321, Thapar Institute, mentored by Dr. Sunita Garhwal.

**You (Arpan Goyal) personally built/drove** (from commit history):
- Project inception and Phase 1 (`Initial commit` 2026-05-29, `project started and stage 1 done`, `minor updates to phase 1`).
- The entire research-side rescue and validation: fixed the broken `tgn.py` (`fixed tgn.py error`), produced and committed the baseline metrics evidence (`Add baseline model metrics report`, `scripts: fix baseline training bootstrap`), signed off PLAN.md phases 8.x.
- The unified-repo migration: adopting the capstone source into the main repository, merging the implementations, resolving merge conflicts (`chore: adopt capstone source code...`, `merged the implementations`, `Resolve merge conflicts, keep local state`).
- All CI/CD: GitHub Actions setup and repeated repair (`CI/CD added/fixed`, conditional asset mount fix, branch wiring).
- The frontend consolidation and redesign: deleting React + Streamlit frontends, the vanilla `web/` redesign, full button-wiring pass, evaluator debug overrides backend + frontend (`frontend redesign done`, progress.md 2026-08-18 entries).
- Quality infrastructure: expanding the suite from 119 → 501 tracked tests across eight layers, structure-enforcement tests, cleanup passes (duplicate dirs, npm artifacts, doc consolidation).
- Process/documentation artifacts: PLAN v2 roadmap, todos tracker, design.md spec, report_deepseek.md analysis verification, skills tooling docs.

**Nitin Gupta built** (his commits): the core production platform Phases 1–4 (`feat: India Fake News Detection Platform — Phases 1-4 complete`, 2026-06-22 — config/NLP/RAG/DB/API/dashboard foundation), the backfill skip-logic and BOOM page-cap fixes, and the RAG-scoring-pipeline overhaul including the dead-feed fixes and dedicated infra (`fix: RAG scoring pipeline, dead fact-checker feeds, dedicated infra`, 2026-08-17). The ML/graph/actors research modules arrived via his merge commit (`Merge remote ML/graph/actors work...`) — **Open question:** whether the underlying module authorship is Nitin's alone or includes other teammates' work absorbed through that merge; the history doesn't say.

**Ansh Mehta & Harsimar Singh Chaggar**: no commits under their identities in this repo. TEAMMATES.md assigns dataset collection (Task 1) to unnamed teammates — **Open question:** their concrete contributions are not visible in git; ask them before claiming division of labor in any report or interview.

**Safe one-line version for interviews/viva:** "I architected the unified repository, owned the research pipeline's evaluation and metrics, built the CI/CD and the final frontend, and grew the test suite to 473 green tests; my teammate Nitin built the original production platform core and the RAG backfill infrastructure, which I then merged, hardened, and validated."

