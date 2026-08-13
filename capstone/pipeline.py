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
    SOURCE_GATE_MAX_WAIT_SECONDS,
    SOURCE_GATE_RECHECK_SECONDS,
)
from core.deduplicator import StoryCluster, deduplicate
from db.postgres_store import shared_store
from models.detector import DetectionResult, FakeNewsDetector
from nlp.language_detector import annotate_language
from sources.fetcher import NewsItem, fetch_all_sources

logger = logging.getLogger(__name__)

detector = FakeNewsDetector()
store = shared_store   # single process-wide store, shared with api/main.py

# Cluster membership cache for the recheck loop (cluster_id → items)
_cluster_items: dict[str, list[NewsItem]] = {}


# ---------------------------------------------------------------------------
# Single-item processing (used by POST /v1/check)
# ---------------------------------------------------------------------------

async def process_item(item: NewsItem) -> DetectionResult:
    """Score a single NewsItem immediately, wrapped in a single-item cluster."""
    lang, coverage = annotate_language(item.title + " " + item.content, hint=item.language)
    item.language = lang
    item.rag_language_coverage = coverage

    cluster = StoryCluster(cluster_id=item.id, items=[item])
    result = await detector.detect(cluster)
    _cluster_items[result.cluster_id] = [item]
    await store.save_result(result, [item])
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
    for cluster, r in zip(clusters, raw):
        if isinstance(r, DetectionResult):
            _cluster_items[r.cluster_id] = cluster.items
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
