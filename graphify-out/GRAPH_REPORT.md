# Graph Report - .  (2026-10-15)

## Corpus Check
- 148 files · ~120,863 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 1159 nodes · 2355 edges · 59 communities detected
- Extraction: 58% EXTRACTED · 42% INFERRED · 0% AMBIGUOUS · INFERRED: 980 edges (avg confidence: 0.68)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- [[_COMMUNITY_Detector and Pipeline Core|Detector and Pipeline Core]]
- [[_COMMUNITY_API Blackbox and Graph Builder|API Blackbox and Graph Builder]]
- [[_COMMUNITY_Temporal TGN Models|Temporal TGN Models]]
- [[_COMMUNITY_RAG Knowledge Base|RAG Knowledge Base]]
- [[_COMMUNITY_API Auth and Cache|API Auth and Cache]]
- [[_COMMUNITY_RAG Ingestion Backfill|RAG Ingestion Backfill]]
- [[_COMMUNITY_Social Source Streams|Social Source Streams]]
- [[_COMMUNITY_NLP Language Detection|NLP Language Detection]]
- [[_COMMUNITY_Serializers and API Contract|Serializers and API Contract]]
- [[_COMMUNITY_Temporal Benchmark Scripts|Temporal Benchmark Scripts]]
- [[_COMMUNITY_Data Loading and Training|Data Loading and Training]]
- [[_COMMUNITY_Graph Adapters Signals|Graph Adapters Signals]]
- [[_COMMUNITY_Actor Clustering Virality|Actor Clustering Virality]]
- [[_COMMUNITY_Source Config Registry|Source Config Registry]]
- [[_COMMUNITY_Postgres Persistence|Postgres Persistence]]
- [[_COMMUNITY_Community 15|Community 15]]
- [[_COMMUNITY_Community 16|Community 16]]
- [[_COMMUNITY_Community 17|Community 17]]
- [[_COMMUNITY_Community 18|Community 18]]
- [[_COMMUNITY_Community 19|Community 19]]
- [[_COMMUNITY_Community 20|Community 20]]
- [[_COMMUNITY_Community 21|Community 21]]
- [[_COMMUNITY_Community 22|Community 22]]
- [[_COMMUNITY_Community 23|Community 23]]
- [[_COMMUNITY_Community 24|Community 24]]
- [[_COMMUNITY_Community 25|Community 25]]
- [[_COMMUNITY_Community 26|Community 26]]
- [[_COMMUNITY_Community 27|Community 27]]
- [[_COMMUNITY_Community 28|Community 28]]
- [[_COMMUNITY_Community 29|Community 29]]
- [[_COMMUNITY_Community 30|Community 30]]
- [[_COMMUNITY_Community 31|Community 31]]
- [[_COMMUNITY_Community 32|Community 32]]
- [[_COMMUNITY_Community 33|Community 33]]
- [[_COMMUNITY_Community 34|Community 34]]
- [[_COMMUNITY_Community 35|Community 35]]
- [[_COMMUNITY_Community 36|Community 36]]
- [[_COMMUNITY_Community 37|Community 37]]
- [[_COMMUNITY_Community 38|Community 38]]
- [[_COMMUNITY_Community 39|Community 39]]
- [[_COMMUNITY_Community 40|Community 40]]
- [[_COMMUNITY_Community 41|Community 41]]
- [[_COMMUNITY_Community 42|Community 42]]
- [[_COMMUNITY_Community 43|Community 43]]
- [[_COMMUNITY_Community 44|Community 44]]
- [[_COMMUNITY_Community 45|Community 45]]
- [[_COMMUNITY_Community 46|Community 46]]
- [[_COMMUNITY_Community 47|Community 47]]
- [[_COMMUNITY_Community 48|Community 48]]
- [[_COMMUNITY_Community 49|Community 49]]
- [[_COMMUNITY_Community 50|Community 50]]
- [[_COMMUNITY_Community 51|Community 51]]
- [[_COMMUNITY_Community 52|Community 52]]
- [[_COMMUNITY_Community 53|Community 53]]
- [[_COMMUNITY_Community 54|Community 54]]
- [[_COMMUNITY_Community 55|Community 55]]
- [[_COMMUNITY_Community 56|Community 56]]
- [[_COMMUNITY_Community 57|Community 57]]
- [[_COMMUNITY_Community 58|Community 58]]

## God Nodes (most connected - your core abstractions)
1. `NewsItem` - 78 edges
2. `StoryCluster` - 73 edges
3. `DetectionResult` - 55 edges
4. `RAGScorer` - 35 edges
5. `make_item()` - 32 edges
6. `FakeNewsDetector` - 29 edges
7. `KnowledgeBase` - 28 edges
8. `TemporalInference` - 26 edges
9. `ContentScorer` - 25 edges
10. `RedisCache` - 23 edges

## Surprising Connections (you probably didn't know these)
- `Convert NewsItems into trace-friendly event dictionaries.` --uses--> `NewsItem`  [INFERRED]
  actors\adapters.py → sources\fetcher.py
- `Detect coordinated actor clusters from cluster items.` --uses--> `NewsItem`  [INFERRED]
  actors\detector.py → sources\fetcher.py
- `Public serializer: converts internal DetectionResult objects into PublicVerdict,` --uses--> `DetectionResult`  [INFERRED]
  api\serializers.py → models\detector.py
- `What external API consumers and the widget receive. No internal fields.` --uses--> `DetectionResult`  [INFERRED]
  api\serializers.py → models\detector.py
- `Serialize an internal DetectionResult into the public schema.` --uses--> `DetectionResult`  [INFERRED]
  api\serializers.py → models\detector.py

## Hyperedges (group relationships)
- **Honesty guardrails: source gate + verdict semantics + Phase B** — guide_source_gate, project_verdict_semantics, plan_phase_b_honesty [INFERRED 0.75]

## Communities

### Community 0 - "Detector and Pipeline Core"
Cohesion: 0.05
Nodes (79): fake_item(), hindi_item(), make_item(), mock_embedder(), Shared pytest fixtures for the India Fake News Detection Platform test suite. A, Replace embed_texts with a deterministic stub that returns unit vectors., sample_item(), tier0_fake_item() (+71 more)

### Community 1 - "API Blackbox and Graph Builder"
Cohesion: 0.04
Nodes (46): _append_edge(), build_temporal_graph(), _empty_graph(), _event_tweet_id(), _event_user_id(), _iter_mentions(), _node_id(), _parent_tweet_id() (+38 more)

### Community 2 - "Temporal TGN Models"
Cohesion: 0.05
Nodes (55): _euclidean_distance(), _fit_centroid_classifier(), _fit_mean_regressor(), _iter_windows(), _load_cache(), _load_config(), _mean(), _predict_centroid_classifier() (+47 more)

### Community 3 - "RAG Knowledge Base"
Cohesion: 0.07
Nodes (55): ContentScorer, Returns (content_score, rag_verdict, rag_confidence, matched_source, matched_url, Scores based on content semantics.     Primary signal: RAG verdict from the fac, build_rag_text(), embed_claim(), RAG-specific embedding helper. Embeds claims/stories in exactly the same format, Canonical text format shared by ingester (write path) and scorer (read path)., Embed a claim for Qdrant search. Returns 384-dim vector or None on failure. (+47 more)

### Community 4 - "API Auth and Cache"
Cohesion: 0.04
Nodes (50): AuditLogMiddleware, Usage logging + IT Rules 2021 audit trail. Every public API request is logged a, ApiKeyInfo, hash_key(), _lookup_key(), API-key authentication for public endpoints. Keys are stored as SHA-256 hashes, Look up an API key. Master key (env) bypasses the DB for local dev., FastAPI dependency: validates the API key or raises 401. (+42 more)

### Community 5 - "RAG Ingestion Backfill"
Cohesion: 0.05
Nodes (62): backfill_source(), BackfillSource, fetch_rss_page(), fetch_wp_page(), load_checkpoint(), main(), Historical backfill of fact-checker archives into the Qdrant RAG knowledge base., Fetch one page from WP REST API. Returns (items, total_pages). (+54 more)

### Community 6 - "Social Source Streams"
Cohesion: 0.07
Nodes (46): BaseModel, check_claim(), CheckRequest, On-demand claim checking:   POST /v1/check  {"text": "...", "url": "...", "lang, Score a submitted claim and return its public verdict., Return the highest-credibility item as the cluster representative., NewsItem, main() (+38 more)

### Community 7 - "NLP Language Detection"
Cohesion: 0.06
Nodes (17): annotate_language(), detect_language(), get_coverage(), _is_hinglish(), Language detection and RAG coverage classification for all incoming text. Handl, Return the RAG coverage tier for the given language code., Convenience function: returns (language, rag_language_coverage).     Used by fe, True if text has no Indian script but >= 3 Hindi romanisation markers. (+9 more)

### Community 8 - "Serializers and API Contract"
Cohesion: 0.08
Nodes (20): _apply_debug_overrides(), Recompute final score / label / confidence for evaluator what-if views     and, PublicVerdict, Public serializer: converts internal DetectionResult objects into PublicVerdict,, PublicVerdict as a JSON-ready dict (FastAPI response body)., What external API consumers and the widget receive. No internal fields., Serialize an internal DetectionResult into the public schema., to_public() (+12 more)

### Community 9 - "Temporal Benchmark Scripts"
Cohesion: 0.07
Nodes (37): build_baseline_examples(), Baseline dataset builder for early-window evaluation., Build baseline examples for a single early-window configuration., _truncate_events(), _baseline_for_window(), _heuristic_summary(), _load_json(), _load_threads() (+29 more)

### Community 10 - "Data Loading and Training"
Cohesion: 0.09
Nodes (32): main(), parse_args(), Build dataset cache from raw PHEME data., _extract_veracity(), _find_source_tweet_path(), _has_event_dirs(), _iter_event_dirs(), _iter_label_dirs() (+24 more)

### Community 11 - "Graph Adapters Signals"
Cohesion: 0.1
Nodes (27): _as_utc(), cluster_to_temporal_graph(), _ensure_datetime(), graph_dict_to_records(), items_to_events(), Adapters bridging app-level items to ML temporal graph inputs., Convert NewsItems into trace-friendly event dictionaries., Convert a StoryCluster into the temporal graph thread format. (+19 more)

### Community 12 - "Actor Clustering Virality"
Cohesion: 0.09
Nodes (30): build_similarity_edges(), _connected_components(), cosine_similarity(), detect_coordination(), _float_weight(), _louvain_components(), Similarity graph and clustering., Convert a user trace into a sparse feature vector. (+22 more)

### Community 13 - "Source Config Registry"
Cohesion: 0.08
Nodes (9): get_source(), is_tier0_override_eligible(), Source registry: all news sources, fact-checkers, and social feeds with their c, Look up a source by key; raises KeyError if not found., True only for genuine Tier 0 fact-checkers.     PIB Fact Check (is_government=T, Unit tests for config.settings and config.sources modules. Validates that all se, PIB Fact Check is government and should NOT be tier0 eligible., TestSettings (+1 more)

### Community 14 - "Postgres Persistence"
Cohesion: 0.14
Nodes (16): DeclarativeBase, Base, DetectionResultRow, NewsItemRow, SQLAlchemy 2.0 async ORM models for detection results and news items.  India n, PostgresStore, Async PostgreSQL persistence for detection results and news items. Falls back t, Mark a story as no longer awaiting Tier 1 confirmation. (+8 more)

### Community 15 - "Community 15"
Cohesion: 0.17
Nodes (24): _build_item(), fetch_all_sources(), fetch_source(), _item_id(), _parse_date(), polling_loop(), Async RSS fetcher for all registered sources. Produces NewsItem objects with la, Fetch one RSS feed; return parsed NewsItems. Never raises. (+16 more)

### Community 16 - "Community 16"
Cohesion: 0.22
Nodes (23): $(), apiKey(), appendExecution(), escapeHtml(), executionRow(), initEvaluator(), initHome(), initMobileNav() (+15 more)

### Community 17 - "Community 17"
Cohesion: 0.14
Nodes (20): build_loeo_splits(), _item_id(), Leave-one-event-out split utilities., Build LOEO train/test splits.      Each split holds out one PHEME event and tr, _validate_events(), test_build_loeo_splits_holds_out_each_event(), test_build_loeo_splits_rejects_missing_event(), test_build_user_traces_extracts_coordination_features() (+12 more)

### Community 18 - "Community 18"
Cohesion: 0.12
Nodes (18): ContentScorer RAG Groq heuristic, Frozen fusion weights 0.35/0.20/0.30/0.15, Rationale: every external dependency fails soft, Rationale: PIB signal-only, never Tier-0 override, Rationale: shared store singleton for stories top, Source gate high-risk topics recheck 30min archive 2h, TemporalScorer deterministic heuristic, Tier-0 hard overrides fact-checkers (+10 more)

### Community 19 - "Community 19"
Cohesion: 0.16
Nodes (15): embed_single(), embed_texts(), get_model(), _load_model(), Async-compatible multilingual text embedder using paraphrase-multilingual-MiniLM, Load SentenceTransformer model synchronously (call once at startup)., Get or lazily load the embedding model (thread-safe via asyncio lock)., Embed a list of texts. Returns list of 384-dim float vectors, or None on failure (+7 more)

### Community 20 - "Community 20"
Cohesion: 0.13
Nodes (17): Capstone Agent Instructions, Coordinated Amplification Detection, PHEME 5-Event Dataset, Early Virality Forecasting from Temporal Graph, Rationale: Withhold FAKE Pending Tier-1 Confirmation, Source Gate Withholding Mechanism, Weak-Language Honesty Rule, Phase B Honesty and Accuracy (+9 more)

### Community 21 - "Community 21"
Cohesion: 0.22
Nodes (13): _accuracy(), compute_metrics(), _expected_calibration_error(), _f1_for_class(), _macro_f1(), _mae(), Metrics for classification and regression., Compute Macro-F1, accuracy, MAE, and calibration metrics. (+5 more)

### Community 22 - "Community 22"
Cohesion: 0.14
Nodes (9): Code quality and structure tests. Validates module imports, package structure, a, Verify all core Python packages import cleanly., Verify every Python package directory has __init__.py., Critical project files must exist., Verify the web frontend files are in place., TestImports, TestPackageStructure, TestRequiredFiles (+1 more)

### Community 23 - "Community 23"
Cohesion: 0.15
Nodes (5): Unit tests for actors module — coordination detection (cluster, traces, detector, TestActorsAdapters, TestActorsCluster, TestActorsDetector, TestActorsTraces

### Community 24 - "Community 24"
Cohesion: 0.32
Nodes (11): _content(), _parsed(), test_ci_does_not_reference_stale_branches(), test_ci_enforces_coverage(), test_ci_has_concurrency_control(), test_ci_installs_cpu_torch_to_skip_cuda_wheel(), test_ci_lints_with_ruff(), test_ci_tests_multiple_python_versions() (+3 more)

### Community 25 - "Community 25"
Cohesion: 0.2
Nodes (11): C1 Unified temporal graph framework, Pacheco et al. 2021 coordination framework, Gap G1 no joint virality-coordination modelling, Finding: coordinated accounts at root, faster, Finding: saturation threshold ~50pct, Cinelli et al. CIB Twitter paper, Cascade-Graph Visualiser (D3.js force-directed), Coordination Engine cosine similarity Louvain suspicion (+3 more)

### Community 26 - "Community 26"
Cohesion: 0.22
Nodes (4): Unit tests for graph.builder and graph.adapters modules., Builder should not crash on empty edge lists., TestGraphAdapters, TestGraphBuilder

### Community 27 - "Community 27"
Cohesion: 0.29
Nodes (7): Graceful Degradation Mandate, NetSentry Fake News Detection Platform, Phase C ML Hardening, Content Classifier Training, Production Platform FastAPI Claim Checking, Multi-Criteria Detection Engine, Capstone Testing Suite Report

### Community 28 - "Community 28"
Cohesion: 0.33
Nodes (7): C3 Multi-head virality architecture, PHEME dataset 6000 threads benchmark, Song et al. TGNF 2022 propagation graph, Khoo et al. TTT 2020 LOEO F1 0.72, Leave-One-Event-Out evaluation, Temporal GNN GraphSAGE+MLP+GRU, TGN planned, Temporal benchmark research-only

### Community 29 - "Community 29"
Cohesion: 0.33
Nodes (3): Regression checks for directly executable research scripts., Loading a CLI must not require the deleted ``netsentry`` package., test_research_cli_imports_without_legacy_namespace()

### Community 30 - "Community 30"
Cohesion: 0.4
Nodes (6): Public Claim Verification Portal, Verification Protocol Architecture Section, System Diagnostics Console, Truth Score Heuristic Formula, Live Monitoring Dashboard, NetSentry Shield Mark

### Community 31 - "Community 31"
Cohesion: 0.4
Nodes (1): Evaluation utilities.

### Community 32 - "Community 32"
Cohesion: 0.4
Nodes (5): RAG Ingester and Historical Backfill, Fact Crescendo Source Addition, Nitin to Root Master Merge Plan, Qdrant Vector Database Client, RAG Knowledge Base indian_fakenews_kb

### Community 33 - "Community 33"
Cohesion: 0.4
Nodes (5): Public site hero claim checker, Rationale: Stitch HTML maps 1:1 to vanilla, Single vanilla web/ frontend decision, web/index.html public claims page, web/soon.html placeholder page

### Community 34 - "Community 34"
Cohesion: 0.5
Nodes (1): Structural checks for the local, reproducible Compose demo.

### Community 35 - "Community 35"
Cohesion: 0.5
Nodes (1): Transport-security regressions for external source ingestion.

### Community 36 - "Community 36"
Cohesion: 0.67
Nodes (1): Local script bootstrap for capstone package imports.

### Community 37 - "Community 37"
Cohesion: 0.67
Nodes (3): Local Compose Demo Deployment, Alembic Migration Strategy, Live Docker Compose Infrastructure

### Community 38 - "Community 38"
Cohesion: 0.67
Nodes (3): C2 Early-window simulation methodology, Early-Window Slider (t=30min replay), Graph Builder directed temporal graph

### Community 39 - "Community 39"
Cohesion: 0.67
Nodes (3): Production stack React+D3+FastAPI+Neo4j+Redis, Stack reconciliation: Streamlit now, React after model stabilises, Streamlit prototype dashboard.py

### Community 40 - "Community 40"
Cohesion: 0.67
Nodes (3): Rationale: TF-IDF forbidden, breaks on Devanagari, Weak-language honesty coverage multiplier and warning, C4 Multilingual MuRIL IndicBERT

### Community 41 - "Community 41"
Cohesion: 1.0
Nodes (1): Central configuration for the India Fake News Detection Platform. All threshold

### Community 42 - "Community 42"
Cohesion: 1.0
Nodes (0): 

### Community 43 - "Community 43"
Cohesion: 1.0
Nodes (2): Risk thresholds HIGH>=0.7 MEDIUM>=0.4 LOW, Story Feed ranked by virality risk

### Community 44 - "Community 44"
Cohesion: 1.0
Nodes (0): 

### Community 45 - "Community 45"
Cohesion: 1.0
Nodes (0): 

### Community 46 - "Community 46"
Cohesion: 1.0
Nodes (0): 

### Community 47 - "Community 47"
Cohesion: 1.0
Nodes (0): 

### Community 48 - "Community 48"
Cohesion: 1.0
Nodes (0): 

### Community 49 - "Community 49"
Cohesion: 1.0
Nodes (0): 

### Community 50 - "Community 50"
Cohesion: 1.0
Nodes (0): 

### Community 51 - "Community 51"
Cohesion: 1.0
Nodes (0): 

### Community 52 - "Community 52"
Cohesion: 1.0
Nodes (0): 

### Community 53 - "Community 53"
Cohesion: 1.0
Nodes (0): 

### Community 54 - "Community 54"
Cohesion: 1.0
Nodes (0): 

### Community 55 - "Community 55"
Cohesion: 1.0
Nodes (0): 

### Community 56 - "Community 56"
Cohesion: 1.0
Nodes (0): 

### Community 57 - "Community 57"
Cohesion: 1.0
Nodes (0): 

### Community 58 - "Community 58"
Cohesion: 1.0
Nodes (0): 

## Ambiguous Edges - Review These
- `NetSentry misinformation early-warning system` → `C1 Unified temporal graph framework`  [AMBIGUOUS]
  docs/report.txt · relation: conceptually_related_to

## Knowledge Gaps
- **152 isolated node(s):** `Similarity graph and clustering.`, `Convert a user trace into a sparse feature vector.`, `Compute cosine similarity for two sparse vectors.`, `Build user-user similarity edges from behavioral traces.`, `Build a similarity graph and return user clusters.      The default connected-` (+147 more)
  These have ≤1 connection - possible missing edges or undocumented components.
- **Thin community `Community 41`** (2 nodes): `settings.py`, `Central configuration for the India Fake News Detection Platform. All threshold`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 42`** (2 nodes): `test_docs_archive_contains_plan_and_progress()`, `test_project_docs.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 43`** (2 nodes): `Risk thresholds HIGH>=0.7 MEDIUM>=0.4 LOW`, `Story Feed ranked by virality risk`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 44`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 45`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 46`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 47`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 48`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 49`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 50`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 51`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 52`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 53`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 54`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 55`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 56`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 57`** (1 nodes): `__init__.py`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.
- **Thin community `Community 58`** (1 nodes): `tailwind-config.js`
  Too small to be a meaningful cluster - may be noise or needs more connections extracted.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **What is the exact relationship between `NetSentry misinformation early-warning system` and `C1 Unified temporal graph framework`?**
  _Edge tagged AMBIGUOUS (relation: conceptually_related_to) - confidence is low._
- **Why does `NewsItem` connect `Social Source Streams` to `Detector and Pipeline Core`, `RAG Knowledge Base`, `Serializers and API Contract`, `Graph Adapters Signals`, `Postgres Persistence`, `Community 15`?**
  _High betweenness centrality (0.095) - this node is a cross-community bridge._
- **Why does `DetectionResult` connect `Detector and Pipeline Core` to `API Blackbox and Graph Builder`, `RAG Knowledge Base`, `Social Source Streams`, `NLP Language Detection`, `Serializers and API Contract`, `Postgres Persistence`?**
  _High betweenness centrality (0.055) - this node is a cross-community bridge._
- **Why does `StoryCluster` connect `Detector and Pipeline Core` to `RAG Knowledge Base`, `Social Source Streams`, `NLP Language Detection`, `Temporal Benchmark Scripts`, `Graph Adapters Signals`?**
  _High betweenness centrality (0.048) - this node is a cross-community bridge._
- **Are the 76 inferred relationships involving `NewsItem` (e.g. with `Main orchestration pipeline. Ties together fetching → language detection → dedu` and `Check a new submission against already-known clusters using the same     simila`) actually correct?**
  _`NewsItem` has 76 INFERRED edges - model-reasoned connections that need verification._
- **Are the 70 inferred relationships involving `StoryCluster` (e.g. with `Main orchestration pipeline. Ties together fetching → language detection → dedu` and `Check a new submission against already-known clusters using the same     simila`) actually correct?**
  _`StoryCluster` has 70 INFERRED edges - model-reasoned connections that need verification._
- **Are the 53 inferred relationships involving `DetectionResult` (e.g. with `Main orchestration pipeline. Ties together fetching → language detection → dedu` and `Check a new submission against already-known clusters using the same     simila`) actually correct?**
  _`DetectionResult` has 53 INFERRED edges - model-reasoned connections that need verification._