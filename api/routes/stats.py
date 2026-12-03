"""
Public platform stats — powers the dashboard's System Overview tab.
GET /v1/stats: KB size, source registry composition, fusion weights.
Read-only; gated by the same X-API-Key + rate-limit dependency as the other
/v1 endpoints, since it discloses thresholds and configuration details.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Query

from api import analytics as analytics_mod
from api.middleware.ratelimit import rate_limited_key
from config.settings import (
    FAKE_THRESHOLD,
    REAL_THRESHOLD,
    WEIGHT_CONTENT,
    WEIGHT_CROSS_SOURCE,
    WEIGHT_SOURCE,
    WEIGHT_TEMPORAL,
)
from config.sources import ALL_SOURCES, RSS_SOURCES, TIER0_SOURCES
from rag.knowledge_base import KnowledgeBase

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/stats", tags=["stats"])

_kb = KnowledgeBase()
_store = None


def set_store(store) -> None:
    global _store
    _store = store


# Tier 0 has one SourceConfig per (org, language) feed — collapse to distinct orgs.
FACT_CHECKER_ORGS = sorted({s.key.split("_")[0] for s in TIER0_SOURCES})
_ORG_DISPLAY_NAMES = {"altnews": "AltNews", "boom": "BOOM Live", "factly": "Factly", "vishvas": "Vishvas News"}
FACT_CHECKER_ORGS = [_ORG_DISPLAY_NAMES.get(k, k) for k in FACT_CHECKER_ORGS]


@router.get("")
async def stats(key=Depends(rate_limited_key)):
    kb_count = await _kb.count()
    return {
        "kb_fact_check_count": kb_count,
        "fact_checker_orgs": FACT_CHECKER_ORGS,
        "fact_checker_feed_count": len(TIER0_SOURCES),
        "total_registered_sources": len(ALL_SOURCES),
        "total_rss_feeds": len(RSS_SOURCES),
        "fusion_weights": {
            "content": WEIGHT_CONTENT,
            "temporal": WEIGHT_TEMPORAL,
            "source_credibility": WEIGHT_SOURCE,
            "cross_source_disagreement": WEIGHT_CROSS_SOURCE,
        },
        "thresholds": {"fake": FAKE_THRESHOLD, "real": REAL_THRESHOLD},
        "api_version": "v1",
    }


@router.get("/analytics")
async def analytics(limit: int = Query(1000, ge=1, le=5000), key=Depends(rate_limited_key)):
    """Live aggregates over the most recent ``limit`` scored stories (same API-key gate as ``/v1/stats``)."""
    if _store is None:
        return {**analytics_mod.summarise([]), "account_coordination": await _account_coordination(), "api_version": "v1"}
    results = await _store.get_recent(limit)
    return {**analytics_mod.summarise(results), "account_coordination": await _account_coordination(), "api_version": "v1"}


async def _account_coordination() -> dict:
    """Summary of the live account-event monitor (see actors/monitor.py)."""
    import asyncio

    from actors.monitor import shared_monitor

    analysis = await asyncio.to_thread(shared_monitor.analyze)
    return {
        "flagged_accounts": analysis["flagged_accounts"],
        "clusters": len(analysis["clusters"]),
        "buffer_events": analysis["buffer_events"],
        "simulated_only": bool(analysis["clusters"]) and all(c["simulated"] for c in analysis["clusters"]),
    }
