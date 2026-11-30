"""
Live coordination monitoring.

  POST   /v1/coordination/events     push account-level events          (partner tier)
  GET    /v1/coordination/status     buffer size, accounts, sources     (API key)
  GET    /v1/coordination/clusters   currently flagged account groups   (API key)
  POST   /v1/coordination/simulate   inject a labelled simulated campaign (partner tier)
  DELETE /v1/coordination/events     clear the buffer (optionally one source) (partner tier)

The buffer is in-memory and bounded (see ``actors/monitor.py``). Simulated events are
always tagged ``source="simulation"`` and clusters built only from them are reported with
``simulated: true`` — a simulated campaign can never be mistaken for a real detection.
"""

from __future__ import annotations

import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator

from actors.monitor import SIMULATION_SOURCE, shared_monitor
from api.middleware.auth import require_internal_key
from api.middleware.ratelimit import rate_limited_key
from ml.eval.coordination_benchmark import Scenario, generate, score_run

router = APIRouter(prefix="/v1/coordination", tags=["coordination"])

MAX_BATCH = 1000
_SIM_MAX_ORGANIC = 1500
_SIM_MAX_RINGS = 10


class AccountEvent(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=64)
    timestamp: datetime
    tweet_id: Optional[str] = Field(None, max_length=64)
    urls: list[str] = Field(default_factory=list, max_length=10)
    hashtags: list[str] = Field(default_factory=list, max_length=10)
    mentions: list[str] = Field(default_factory=list, max_length=10)
    retweet_of: Optional[str] = Field(None, max_length=64)

    @field_validator("urls")
    @classmethod
    def _http_urls_only(cls, urls: list[str]) -> list[str]:
        for url in urls:
            if len(url) > 2000 or not url.lower().startswith(("http://", "https://")):
                raise ValueError("urls must be http(s) and at most 2000 characters")
        return urls

    @field_validator("hashtags", "mentions")
    @classmethod
    def _short_items(cls, items: list[str]) -> list[str]:
        if any(not item or len(item) > 100 for item in items):
            raise ValueError("items must be 1-100 characters")
        return items


class IngestRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=32, pattern=r"^[a-z0-9_-]+$")
    events: list[AccountEvent] = Field(..., min_length=1, max_length=MAX_BATCH)


class SimulateRequest(BaseModel):
    n_organic: int = Field(400, ge=50, le=_SIM_MAX_ORGANIC)
    n_rings: int = Field(4, ge=1, le=_SIM_MAX_RINGS)
    seed: Optional[int] = Field(None, ge=0, le=2**31 - 1)


@router.post("/events")
async def ingest_events(body: IngestRequest, _key=Depends(require_internal_key)):
    if body.source == SIMULATION_SOURCE:
        raise HTTPException(status_code=422, detail="The 'simulation' source is reserved for /simulate.")
    result = shared_monitor.add(event.model_dump() | {"source": body.source} for event in body.events)
    return {**result.__dict__, "source": body.source, "api_version": "v1"}


@router.get("/status")
async def coordination_status(_key=Depends(rate_limited_key)):
    return {**shared_monitor.stats(), "api_version": "v1"}


@router.get("/clusters")
async def coordination_clusters(
    min_similarity: float = Query(0.5, ge=0.0, le=1.0),
    min_cluster_size: int = Query(3, ge=2, le=50),
    _key=Depends(rate_limited_key),
):
    result = await asyncio.to_thread(
        shared_monitor.analyze, min_similarity=min_similarity, min_cluster_size=min_cluster_size
    )
    return {**result, "api_version": "v1"}


def _opaque_id(user: str, salt: str) -> str:
    return "acct_" + hashlib.sha256(f"{salt}:{user}".encode()).hexdigest()[:10]


@router.post("/simulate")
async def simulate_campaign(body: Optional[SimulateRequest] = None, _key=Depends(require_internal_key)):
    """Replace any previous simulated data with a fresh, labelled planted campaign and report how
    well the detector recovers it (precision/recall against the planted ground truth)."""
    body = body or SimulateRequest()
    seed = body.seed if body.seed is not None else int(datetime.now(timezone.utc).timestamp()) % 100000
    scenario = Scenario(n_organic=body.n_organic, n_rings=body.n_rings, hours=60, seed=seed)
    events, truth, kind = generate(scenario)

    # Shift the synthetic timeline so it ends "now" and sits inside the monitor window.
    shift = datetime.now(timezone.utc) - timedelta(minutes=1) - max(e["timestamp"] for e in events)
    salt = f"sim-{seed}"
    ids = {user: _opaque_id(user, salt) for user in truth}
    records = []
    for e in events:
        entities = e["raw"]["entities"]
        records.append(
            {
                "user_id": ids[e["user_id"]],
                "timestamp": e["timestamp"] + shift,
                "tweet_id": f"{salt}:{e['tweet_id']}",
                "urls": [u["expanded_url"] for u in entities["urls"]],
                "hashtags": [h["text"] for h in entities["hashtags"]],
                "mentions": [m["id_str"] for m in entities["user_mentions"]],
                "retweet_of": (e["raw"].get("retweeted_status") or {}).get("id_str"),
                "source": SIMULATION_SOURCE,
            }
        )

    shared_monitor.clear(source=SIMULATION_SOURCE)
    ingest = shared_monitor.add(records)
    analysis = await asyncio.to_thread(shared_monitor.analyze)

    # Score only the simulated accounts so real feeds in the buffer do not distort the check.
    sim_clusters = [c for c in analysis["clusters"] if c["simulated"]]
    scores = score_run(
        sim_clusters,
        {ids[u]: ring for u, ring in truth.items()},
        {ids[u]: k for u, k in kind.items()},
    )
    return {
        "simulated": True,
        "seed": seed,
        "planted": {
            "rings": body.n_rings,
            "ring_accounts": sum(1 for r in truth.values() if r),
            "fan_group_decoys": sum(1 for k in kind.values() if k == "community"),
            "organic_accounts": sum(1 for k in kind.values() if k == "organic"),
        },
        "ingested": ingest.__dict__,
        "detected": {
            "clusters": len(sim_clusters),
            "flagged_accounts": len({m for c in sim_clusters for m in c["members"]}),
            "precision": round(scores["precision"], 3),
            "recall": round(scores["recall"], 3),
            "organic_flag_rate": round(scores["organic_flag_rate"], 3),
            "rings_recovered": round(scores["rings_recovered"], 3),
        },
        "note": "Simulation: planted rings among synthetic organic accounts. Not an accuracy estimate on real data.",
        "api_version": "v1",
    }


@router.delete("/events")
async def clear_events(
    source: Optional[str] = Query(None, min_length=1, max_length=32, pattern=r"^[a-z0-9_-]+$"),
    _key=Depends(require_internal_key),
):
    return {"removed": shared_monitor.clear(source=source), "source": source, "api_version": "v1"}
