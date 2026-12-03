"""When is a knowledge-base match fit to be cited as evidence about a claim?

Pure functions, no I/O. A fact-check answers a specific claim at a specific time. Two things make a match
unfit: it is old and only topically related (a 2018 debunk is not evidence about this week's article), or it
is merely related rather than the same claim. This module decides the first and labels the second, so the
scorer, the diagnostics and the API all agree.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from config.settings import RAG_HIGH_SIM, RAG_STALE_AFTER_DAYS, RAG_STALE_MIN_SIM
from rag.knowledge_base import KBMatch


def _parse(value: str | None) -> Optional[datetime]:
    text = (value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def age_days(date: str | None, now: datetime | None = None) -> Optional[int]:
    """Whole days since ``date`` (ISO 8601); ``None`` when the date is missing or unreadable."""
    published = _parse(date)
    if published is None:
        return None
    return max(0, ((now or datetime.now(timezone.utc)) - published).days)


def is_unfit(match: KBMatch, now: datetime | None = None, *, stale_after_days: int | None = None,
             stale_min_sim: float | None = None) -> bool:
    """True when ``match`` is old and not near-identical to the claim, so it must not influence a verdict.

    An unknown date is not held against a match (it cannot be judged), but it is reported as unknown."""
    limit = RAG_STALE_AFTER_DAYS if stale_after_days is None else stale_after_days
    minimum = RAG_STALE_MIN_SIM if stale_min_sim is None else stale_min_sim
    if limit <= 0:
        return False
    age = age_days(match.date, now)
    return age is not None and age > limit and match.similarity < minimum


def usable_matches(matches: list[KBMatch], now: datetime | None = None) -> list[KBMatch]:
    """``matches`` without the unfit ones (order preserved)."""
    return [m for m in matches if not is_unfit(m, now)]


def relevance(similarity: float) -> str:
    """``direct`` only for a near-exact match; anything else is a *related* fact-check, not a ruling on this text."""
    return "direct" if similarity > RAG_HIGH_SIM else "related"


def describe(match: KBMatch, now: datetime | None = None) -> dict:
    """What the API tells a client about the evidence behind a verdict."""
    return {
        "similarity": round(match.similarity, 3),
        "date": match.date or None,
        "age_days": age_days(match.date, now),
        "relevance": relevance(match.similarity),
    }
