"""
On-demand claim checking:
  POST /v1/check  {"text": "...", "url": "...", "lang": "hi"}

Runs the full detection pipeline on a user-submitted claim and returns a
PublicVerdict. Language is auto-detected (the optional lang field is a hint),
so a Tamil claim automatically receives its weak-coverage warning.
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from api.middleware.ratelimit import rate_limited_key
from api.serializers import to_public_dict

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["check"])


class CheckRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=5000)
    url: Optional[str] = Field(None, max_length=2000)
    lang: Optional[str] = Field(None, max_length=8)


@router.post("/check")
async def check_claim(
    body: CheckRequest,
    debug: bool = Query(False, description="Include score breakdown for evaluation"),
    key=Depends(rate_limited_key),
):
    """Score a submitted claim and return its public verdict."""
    try:
        from pipeline import process_item
        from sources.fetcher import NewsItem
    except Exception as exc:
        logger.error("Pipeline unavailable: %s", exc)
        raise HTTPException(status_code=503, detail="Detection pipeline unavailable")

    item_id = hashlib.sha256(f"check:{body.text}".encode()).hexdigest()[:16]
    item = NewsItem(
        id=item_id,
        title=body.text[:200],
        content=body.text,
        url=body.url or "",
        source_key="unverified_twitter",
        source_name="User submission",
        source_credibility=0.30,
        source_tier=3,
        published_at=datetime.now(timezone.utc),
        language=body.lang or "en",
    )

    try:
        result = await process_item(item)
    except Exception as exc:
        logger.error("check_claim detection failed: %s", exc)
        raise HTTPException(status_code=503, detail="Detection temporarily unavailable")

    return to_public_dict(result, item.language, debug=debug)
