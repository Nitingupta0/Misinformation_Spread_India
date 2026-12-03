"""Demo live-ingestion surface for the evaluator.

POST /v1/ingest feeds a news item through the SAME `pipeline.process_item` path
as production ingestion, but lets the caller supply the source identity
(`source_key` from the source registry, optional name/tier/credibility/label)
and simulated amplification (`spread_count`). This is what the /evaluator
"live ingestion timeline" demo uses to drip-feed one story from many sources.

The endpoint is master-key gated and rate limited: it is an evaluator/demo
surface, not a public ingestion API.

Honesty contract: the temporal/graph scores shown by this surface come from the
shipped deterministic heuristic in `ml/temporal/inference.py`, NOT from the
trained TGN (which remains research-only). Every response carries that note.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from api.middleware.ratelimit import rate_limited_key
from api.routes.check import _input_rejection_reason
from api.serializers import to_public_dict
from config.sources import SOURCE_REGISTRY

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/ingest", tags=["ingest"])

HEURISTIC_NOTE = (
    "Temporal/graph scores are deterministic heuristics over real graph "
    "features (rate, cascade size, depth), the shipped production path. The "
    "trained TGN is research-only. The only neural model at ingest is the "
    "frozen MiniLM encoder used for clustering."
)

_REPLAY_NOTE = (
    "Cluster state is in-process. Restart survival is deterministic replay of "
    "the scenario through this same endpoint."
)

_EVENTS: list[dict] = []
_EVENTS_PATH = Path("data") / "ingestion_demo" / "events.jsonl"

# Up to this many simulated amplifiers per item (each becomes a graph event).
_MAX_SPREAD = 50


class IngestRequest(BaseModel):
    title: str = Field(..., min_length=10, max_length=300)
    content: str = Field(..., min_length=10, max_length=5000)
    source_key: str = Field("unverified_twitter", min_length=2, max_length=60)
    source_name: Optional[str] = Field(None, min_length=2, max_length=120)
    source_tier: Optional[int] = Field(None, ge=0, le=3)
    source_credibility: Optional[float] = Field(None, ge=0.0, le=1.0)
    label: Optional[Literal["real", "true", "verified", "fake", "misleading"]] = None
    language: Optional[str] = Field(None, max_length=8)
    url: Optional[str] = Field(None, max_length=2000)
    spread_count: int = Field(
        0, ge=0, le=_MAX_SPREAD, description="Simulated amplification events"
    )


class ReplayRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)


# ---------------------------------------------------------------------------
# Shipped demo scenarios (hand-written, clearly fictional demo data)
# ---------------------------------------------------------------------------

SCENARIOS: dict[str, list[dict]] = {
    "rumor_arc": [
        {
            "title": "Rs 500 COVID compensation for all citizens",
            "content": (
                "Viral WhatsApp message claims the government will credit Rs 500 "
                "COVID compensation to every citizen's bank account."
            ),
            "source_key": "unverified_twitter",
            "spread_count": 0,
        },
        {
            "title": "Rs 500 COVID compensation for all citizens",
            "content": (
                "Forwarded message: the government will credit Rs 500 COVID "
                "compensation to every citizen's bank account; share your details."
            ),
            "source_key": "whatsapp_forward",
            "spread_count": 8,
        },
        {
            "title": "Rs 500 COVID compensation for all citizens",
            "content": (
                "Facebook page repeats the claim that the government will credit "
                "Rs 500 COVID compensation to every citizen's bank account."
            ),
            "source_key": "unknown_fb_page",
            "spread_count": 15,
        },
        {
            "title": "Fact check: Rs 500 COVID compensation for all citizens is fake",
            "content": (
                "AltNews fact check: the viral claim that the government will "
                "credit Rs 500 COVID compensation to every citizen's bank account "
                "is false; no such scheme exists."
            ),
            "source_key": "altnews_en",
            "label": "fake",
        },
    ],
    "bill_arc": [
        {
            "title": "Parliament passes the new data protection bill",
            "content": (
                "A viral post claims Parliament has passed the new data "
                "protection bill today and that it takes effect immediately."
            ),
            "source_key": "unverified_twitter",
        },
        # Wording is chosen so the trusted report merges into the same cluster:
        # measured claim coverage 0.75 against the first item's text.
        {
            "title": "Parliament passes the new data protection bill",
            "content": (
                "Parliament has passed the new data protection bill today; it "
                "will take effect immediately, The Hindu reports."
            ),
            "source_key": "the_hindu",
            "label": "real",
        },
        {
            "title": "Parliament does not pass the new data protection bill",
            "content": "Parliament does not pass the new data protection bill.",
            "source_key": "unverified_twitter",
        },
    ],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _resolve_source(body: IngestRequest):
    src = SOURCE_REGISTRY.get(body.source_key)
    if src is None:
        raise HTTPException(
            status_code=422,
            detail=(
                f"UNKNOWN_SOURCE_KEY: '{body.source_key}' is not in the source "
                "registry. Use GET /v1/ingest/sources for valid keys."
            ),
        )
    return src


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _normalized_components(features: dict[str, float]) -> dict[str, float]:
    """Mirror the shipped heuristic's normalisation (ml/temporal/inference.py).

    Kept local so the demo can display the live arithmetic; the test suite
    asserts the resulting scores equal `infer_temporal_graph` output.
    """
    cascade = float(features.get("cascade_size", 0.0))
    depth = float(features.get("depth", 0.0))
    span = max(float(features.get("span_seconds", 0.0)), 1.0)
    reply_edges = float(features.get("edge_reply", 0.0))
    spread_rate = (cascade + reply_edges) / (span / 3600.0)
    return {
        "spread_rate": spread_rate,
        "rate": _clamp(spread_rate / 500.0),
        "cascade": _clamp(cascade / 200.0),
        "depth": _clamp(depth / 8.0),
    }


def _record_event(event: dict) -> None:
    _EVENTS.append(event)
    try:
        _EVENTS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with _EVENTS_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    except OSError as exc:  # audit log is best-effort; never break ingest
        logger.warning("ingestion demo audit log unavailable: %s", exc)


def _graph_snapshot(cluster_id: Optional[str]) -> dict:
    """Temporal graph + features for one cluster (read-only)."""
    try:
        import pipeline as pipeline_module
        from core.deduplicator import StoryCluster
        from ml.adapters import cluster_to_temporal_graph
        from ml.data.features import extract_graph_features

        items = pipeline_module._cluster_items.get(cluster_id or "", [])
        if not items:
            return {
                "cluster_id": cluster_id,
                "nodes": [],
                "edges": [],
                "features": {},
                "normalized": {},
                "scores": {},
                "note": "No in-process cluster for this id yet.",
                "heuristic_note": HEURISTIC_NOTE,
            }
        graph = cluster_to_temporal_graph(
            StoryCluster(cluster_id=cluster_id or "", items=items)
        )
        features = extract_graph_features(graph)
        normalized = _normalized_components(features)
        return {
            "cluster_id": cluster_id,
            "nodes": graph.get("nodes", []),
            "edges": graph.get("edges", []),
            "features": features,
            "normalized": normalized,
            "scores": {
                "tgnn_score": round(
                    _clamp(
                        0.35 * normalized["rate"]
                        + 0.40 * normalized["cascade"]
                        + 0.25 * normalized["depth"]
                    ),
                    4,
                ),
                "virality_score": round(
                    _clamp(
                        0.45 * normalized["rate"]
                        + 0.35 * normalized["cascade"]
                        + 0.20 * normalized["depth"]
                    ),
                    4,
                ),
            },
            "formula": {
                "tgnn_score": "0.35*rate + 0.40*cascade + 0.25*depth",
                "virality_score": "0.45*rate + 0.35*cascade + 0.20*depth",
            },
            "heuristic_note": HEURISTIC_NOTE,
        }
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("graph snapshot failed: %s", exc)
        raise HTTPException(status_code=503, detail="Graph snapshot unavailable") from exc


async def _run_ingest(body: IngestRequest) -> dict:
    """Construct a NewsItem exactly like the seeder and run the real pipeline."""
    reason = _input_rejection_reason(body.content)
    if reason:
        raise HTTPException(status_code=422, detail=f"INSUFFICIENT_INPUT: {reason}")

    src = _resolve_source(body)
    try:
        import pipeline as pipeline_module
        from sources.fetcher import NewsItem
    except Exception as exc:  # pragma: no cover - defensive
        logger.error("Pipeline unavailable: %s", exc)
        raise HTTPException(status_code=503, detail="Detection pipeline unavailable") from exc

    name = body.source_name or src.name
    tier = body.source_tier if body.source_tier is not None else src.tier
    credibility = (
        body.source_credibility
        if body.source_credibility is not None
        else src.credibility
    )
    now = datetime.now(timezone.utc)
    item_id = hashlib.sha256(
        f"ingest:{body.title}:{body.source_key}:{name}".encode("utf-8")
    ).hexdigest()[:16]
    # Per-source host: two different outlets covering one story must not look
    # coordinated merely because they share a demo domain. Amplifiers of the
    # SAME item still share its URL and therefore still cluster (by design).
    item = NewsItem(
        id=item_id,
        title=body.title,
        content=body.content,
        url=body.url or f"https://{body.source_key}.demo.example.com/{item_id}",
        source_key=body.source_key,
        source_name=name,
        source_credibility=credibility,
        source_tier=tier,
        published_at=now,
        language=body.language or "en",
        label=body.label,
        spread_count=body.spread_count,
        spread_timestamps=[
            now + timedelta(seconds=(idx + 1) * 10)
            for idx in range(body.spread_count)
        ],
    )

    # The match score is the neural-embedding decision the demo displays.
    matched_id, match_sim = await pipeline_module._find_matching_cluster_with_score(item)

    try:
        result = await pipeline_module.process_item(item)
    except Exception as exc:
        logger.error("ingest detection failed: %s", exc)
        raise HTTPException(status_code=503, detail="Detection temporarily unavailable") from exc

    public = to_public_dict(
        result,
        item.language,
        debug=True,
        coverage=item.rag_language_coverage,
        submitted_id=item.id,
        submitted_headline=item.title,
    )

    snapshot = _graph_snapshot(result.cluster_id)
    features = snapshot.get("features", {})
    event = {
        "step": len(_EVENTS) + 1,
        "ingested_at": now.isoformat(),
        "source_name": name,
        "source_key": body.source_key,
        "source_tier": tier,
        "label": public["label"],
        "confidence": public["confidence"],
        "cluster_id": public["cluster_id"],
        "matched_existing_cluster": matched_id,
        "match_similarity": round(match_sim, 4),
        "final_score": public["score_breakdown"]["final_score"],
        "source_score": public["score_breakdown"]["source_score"],
        "cross_source_score": public["score_breakdown"]["cross_source_score"],
        "temporal_score": public["score_breakdown"]["temporal_score"],
        "tgnn_score": public["tgnn_score"],
        "virality_score": public["virality_score"],
        "cib_detected": public["cib_detected"],
        "actor_cluster_id": public["actor_cluster_id"],
        "spread_count": body.spread_count,
        "node_count": features.get("node_count"),
        "edge_count": len(snapshot.get("edges", [])),
        "cascade_size": features.get("cascade_size"),
        "depth": features.get("depth"),
        "span_seconds": features.get("span_seconds"),
        "heuristic_note": HEURISTIC_NOTE,
        "replay_note": _REPLAY_NOTE,
    }
    _record_event(event)
    return {"event": event, "verdict": public, "graph": snapshot}


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("")
async def ingest_item(body: IngestRequest, key=Depends(rate_limited_key)):
    """Feed one item through the production pipeline (master key required)."""
    return await _run_ingest(body)


@router.get("/timeline")
async def get_timeline(key=Depends(rate_limited_key)):
    """Recorded demo ingestion events with per-step snapshots."""
    return {
        "count": len(_EVENTS),
        "events": list(_EVENTS),
        "heuristic_note": HEURISTIC_NOTE,
        "replay_note": _REPLAY_NOTE,
    }


@router.post("/reset")
async def reset_timeline(key=Depends(rate_limited_key)):
    """Clear the in-memory demo timeline (clusters are unaffected)."""
    cleared = len(_EVENTS)
    _EVENTS.clear()
    return {"cleared": cleared, "note": "In-process clusters are unchanged."}


@router.get("/scenario")
async def get_scenarios(key=Depends(rate_limited_key)):
    """The shipped demo scenarios, in order."""
    return {
        "scenarios": SCENARIOS,
        "heuristic_note": HEURISTIC_NOTE,
        "replay_note": _REPLAY_NOTE,
    }


@router.post("/replay")
async def replay_scenario(body: ReplayRequest, key=Depends(rate_limited_key)):
    """Re-ingest a shipped scenario in order (deterministic replay)."""
    events = SCENARIOS.get(body.name)
    if events is None:
        raise HTTPException(
            status_code=404, detail=f"Unknown scenario '{body.name}'."
        )
    results = []
    for event in events:
        results.append(await _run_ingest(IngestRequest(**event)))
    return {"scenario": body.name, "steps": results}


@router.get("/graph")
async def get_graph(
    cluster_id: Optional[str] = Query(None, description="Defaults to the last event's cluster"),
    key=Depends(rate_limited_key),
):
    """Temporal graph, feature vector and live score arithmetic for one cluster."""
    target = cluster_id or (_EVENTS[-1]["cluster_id"] if _EVENTS else None)
    return _graph_snapshot(target)


@router.get("/sources")
async def get_sources(key=Depends(rate_limited_key)):
    """Valid source_key values for POST /v1/ingest."""
    return {
        "sources": [
            {
                "key": cfg.key,
                "name": cfg.name,
                "tier": cfg.tier,
                "credibility": cfg.credibility,
            }
            for cfg in SOURCE_REGISTRY.values()
        ]
    }
