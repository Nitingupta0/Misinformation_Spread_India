"""
Main orchestration pipeline.
Ties together fetching → language detection → deduplication → detection →
PostgreSQL persistence. Also runs the awaiting_tier1_confirmation recheck loop.

The pipeline is the only place that calls the detector. All consumption
surfaces (API, dashboard, widget) receive results via the API layer (Phase 4);
they never import from this module or models/ directly.

Graceful degradation: PostgresStore falls back to an in-memory mirror when
Postgres is down; the loop never dies.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from config.settings import (
    POLL_INTERVAL_SECONDS,
    RAG_ENABLED,
    SOURCE_GATE_MAX_WAIT_SECONDS,
    SOURCE_GATE_RECHECK_SECONDS,
)
from core.deduplicator import StoryCluster, deduplicate
from db.postgres_store import shared_store
from models.detector import DetectionResult, FakeNewsDetector
from nlp.language_detector import annotate_language
from nlp.multilingual_embedder import cosine_similarity, embed_single
from sources.fetcher import NewsItem, fetch_all_sources

logger = logging.getLogger(__name__)

detector = FakeNewsDetector()
store = shared_store   # single process-wide store, shared with api/main.py

# Cluster membership cache for the recheck loop (cluster_id → items)
_cluster_items: dict[str, list[NewsItem]] = {}
# Cluster centroid cache (cluster_id → representative embedding), used to match
# new /v1/check submissions against already-scored clusters (see process_item).
_cluster_centroids: dict[str, list[float]] = {}

# Lower than the deduplicator's SIMILARITY_THRESHOLD (0.82) by design: that
# threshold is calibrated for full-article-vs-full-article batch dedup, but a
# /v1/check submission is typically a short, title-only claim compared against
# a longer seeded/fetched article. Measured empirically — genuine duplicates
# in that asymmetric shape score ~0.73-0.78, while unrelated stories score
# well under 0.15, so 0.70 keeps a wide margin against false merges.
CHECK_MATCH_SIMILARITY_THRESHOLD = 0.70


# ---------------------------------------------------------------------------
# Single-item processing (used by POST /v1/check)
# ---------------------------------------------------------------------------

async def _find_matching_cluster(item: NewsItem) -> Optional[str]:
    """
    Check a new submission against already-known clusters using the same
    similarity threshold as batch deduplication. Without this, every /v1/check
    call scores a brand-new single-item cluster: temporal_score and
    cross_source_score are structurally zero (both need ≥2 items), capping
    final_score well below FAKE_THRESHOLD even for an exact match to a known
    Tier-0 debunk, and a paraphrase of an already-scored story can land on a
    different verdict than the original.
    """
    if not RAG_ENABLED or not _cluster_centroids:
        return None
    vec = await embed_single(f"{item.title} {item.content[:200]}")
    if vec is None:
        return None
    best_id, best_sim = None, 0.0
    for cluster_id, centroid in _cluster_centroids.items():
        sim = cosine_similarity(vec, centroid)
        if sim > best_sim:
            best_sim, best_id = sim, cluster_id
    return best_id if best_sim >= CHECK_MATCH_SIMILARITY_THRESHOLD else None


async def process_item(item: NewsItem) -> DetectionResult:
    """
    Score a NewsItem. Matches against existing clusters first so a paraphrase
    of an already-scored story reuses that cluster's evidence instead of being
    scored in isolation; falls back to a fresh single-item cluster otherwise.
    """
    lang, coverage = annotate_language(item.title + " " + item.content, hint=item.language)
    item.language = lang
    item.rag_language_coverage = coverage

    matched_id = await _find_matching_cluster(item)
    if matched_id:
        cluster = StoryCluster(cluster_id=matched_id, items=_cluster_items[matched_id] + [item])
    else:
        cluster = StoryCluster(cluster_id=item.id, items=[item])

    result = await detector.detect(cluster)
    _cluster_items[result.cluster_id] = cluster.items

    if RAG_ENABLED:
        centroid_vec = await embed_single(
            f"{cluster.representative.title} {cluster.representative.content[:200]}"
        )
        if centroid_vec is not None:
            _cluster_centroids[result.cluster_id] = centroid_vec

    await store.save_result(result, cluster.items)
    return result


# ---------------------------------------------------------------------------
# Batch processing (called by polling loop)
# ---------------------------------------------------------------------------

async def process_batch(items: list[NewsItem]) -> list[DetectionResult]:
    """Annotate languages → deduplicate → detect each cluster → persist."""
    for item in items:
        lang, coverage = annotate_language(item.title + " " + item.content, hint=item.language)
        item.language = lang
        item.rag_language_coverage = coverage

    clusters = await deduplicate(items)
    logger.info("Processing %d clusters", len(clusters))

    tasks = [detector.detect(cluster) for cluster in clusters]
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[DetectionResult] = []
    for cluster, r in zip(clusters, raw, strict=False):
        if isinstance(r, DetectionResult):
            _cluster_items[r.cluster_id] = cluster.items
            if cluster.centroid is not None:
                _cluster_centroids[r.cluster_id] = cluster.centroid
            await store.save_result(r, cluster.items)
            results.append(r)
        else:
            logger.warning("Detection task raised: %s", r)

    return results


# ---------------------------------------------------------------------------
# Read helpers (the API layer calls these via the store)
# ---------------------------------------------------------------------------

async def get_result(cluster_id: str) -> Optional[DetectionResult]:
    return await store.get_result(cluster_id)


async def get_top_n(n: int = 20, language: Optional[str] = None) -> list[DetectionResult]:
    return await store.get_top_n(n, language)


# ---------------------------------------------------------------------------
# Source-gate recheck loop
# ---------------------------------------------------------------------------

async def recheck_pending() -> None:
    """
    Re-evaluate every awaiting_tier1_confirmation story:
      - if a Tier 1 source now covers the story cluster → re-run detection
      - if older than SOURCE_GATE_MAX_WAIT_SECONDS → archive as UNVERIFIED
    """
    now = datetime.now(timezone.utc)
    pending = await store.get_pending_recheck()
    if not pending:
        return

    logger.info("Rechecking %d source-gated stories", len(pending))

    for result, first_scored in pending:
        cluster_id = result.cluster_id
        age_seconds = (now - first_scored).total_seconds()

        if age_seconds > SOURCE_GATE_MAX_WAIT_SECONDS:
            logger.info("Source gate timeout for %s; archiving as UNVERIFIED", cluster_id)
            result.explanation += " [SOURCE GATE: timed out after 2h, archived as UNVERIFIED.]"
            result.awaiting_tier1_confirmation = False
            result.label = "UNVERIFIED"
            await store.save_result(result, _cluster_items.get(cluster_id))
            continue

        # Re-run detection on the cluster — fresh fetches may have added
        # Tier 1 items to the cluster via the regular polling loop
        items = _cluster_items.get(cluster_id)
        if not items:
            continue
        has_tier1 = any(it.source_tier <= 1 for it in items)
        if has_tier1:
            cluster = StoryCluster(cluster_id=cluster_id, items=items)
            try:
                new_result = await detector.detect(cluster)
                await store.save_result(new_result, items)
                logger.info(
                    "Source gate resolved for %s: label=%s", cluster_id, new_result.label
                )
            except Exception as exc:
                logger.warning("Recheck detection failed for %s: %s", cluster_id, exc)


# ---------------------------------------------------------------------------
# Orchestrator entry point
# ---------------------------------------------------------------------------

async def run_pipeline() -> None:
    """
    Main pipeline loop:
    1. Fetch all sources every POLL_INTERVAL_SECONDS.
    2. Re-check source-gate pending stories every SOURCE_GATE_RECHECK_SECONDS.
    The loop never dies — every error is caught and logged.
    """
    logger.info("Pipeline starting")
    await store.connect()

    async def _fetch_and_process() -> None:
        while True:
            try:
                items = await fetch_all_sources()
                await process_batch(items)
            except Exception as exc:
                logger.error("Pipeline fetch/process error (continuing): %s", exc)
            await asyncio.sleep(POLL_INTERVAL_SECONDS)

    async def _recheck_loop() -> None:
        while True:
            try:
                await recheck_pending()
            except Exception as exc:
                logger.error("Recheck loop error (continuing): %s", exc)
            await asyncio.sleep(SOURCE_GATE_RECHECK_SECONDS)

    try:
        await asyncio.gather(_fetch_and_process(), _recheck_loop())
    finally:
        await store.close()


if __name__ == "__main__":
    import logging as _logging
    _logging.basicConfig(level="INFO")
    asyncio.run(run_pipeline())
