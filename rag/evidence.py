"""When is a knowledge-base match fit to be cited as evidence about a claim?

Pure functions, no I/O. A fact-check answers a specific claim at a specific time. Two things make a match
unfit: it is old and only topically related (a 2018 debunk is not evidence about this week's article), or it
is merely related rather than the same claim. This module decides the first and labels the second, so the
scorer, the diagnostics and the API all agree.
"""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

from config.settings import (
    RAG_CITE_MIN_SIM,
    RAG_FRESH_DAYS,
    RAG_FRESH_DIRECT_SIM,
    RAG_HIGH_SIM,
    RAG_STALE_AFTER_DAYS,
    RAG_STALE_MIN_SIM,
)
from rag.knowledge_base import KBMatch
from rag.provenance import HISTORICAL_DATASETS


def _parse(value: str | None) -> Optional[datetime]:
    """ISO 8601 first, then RFC 2822 ("Sat, 06 Jan 2018 09:40:14 +0000", what RSS feeds publish)."""
    text = (value or "").strip()
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError):
            return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def to_iso(value: str | None, default: str = "") -> str:
    """Normalise any readable date to ISO 8601 UTC; ``default`` when it cannot be read."""
    parsed = _parse(value)
    return parsed.astimezone(timezone.utc).isoformat() if parsed else default


def is_import_stamp(date: str | None, ingested_at: str | None) -> bool:
    """True when ``date`` is within two days of ``ingested_at``: for a bulk import that is the importer's own
    timestamp, not a publication date."""
    published, ingested = _parse(date), _parse(ingested_at)
    return published is not None and ingested is not None and abs((ingested - published).total_seconds()) < 86400 * 2


def trusted_date(match: KBMatch) -> str:
    """The match's publication date, or ``""`` when it cannot be trusted.

    Bulk imports used to stamp the import day on items whose source had no date, which makes a years-old
    fact-check look brand new. For imported points, a date on the same day they were ingested is therefore
    treated as unknown (nothing historical is published the day it is imported)."""
    if _parse(match.date) is None:
        return ""
    if match.dataset in HISTORICAL_DATASETS and is_import_stamp(match.date, match.ingested_at):
        return ""
    return match.date


def age_days(date: str | None, now: datetime | None = None) -> Optional[int]:
    """Whole days since ``date`` (ISO 8601); ``None`` when the date is missing or unreadable."""
    published = _parse(date)
    if published is None:
        return None
    return max(0, ((now or datetime.now(timezone.utc)) - published).days)


def is_unfit(match: KBMatch, now: datetime | None = None, *, stale_after_days: int | None = None,
             stale_min_sim: float | None = None) -> bool:
    """True when ``match`` is old and not near-identical to the claim, so it must not influence a verdict."""
    limit = RAG_STALE_AFTER_DAYS if stale_after_days is None else stale_after_days
    minimum = RAG_STALE_MIN_SIM if stale_min_sim is None else stale_min_sim
    if limit <= 0 or match.similarity >= minimum:
        return False
    age = age_days(trusted_date(match), now)
    if age is None:
        # No usable date. Live-ingested items always have one; an undated bulk-imported item comes from a
        # historical dataset, so it is treated as old rather than assumed fresh.
        return match.dataset in HISTORICAL_DATASETS
    return age > limit


def usable_matches(matches: list[KBMatch], now: datetime | None = None) -> list[KBMatch]:
    """``matches`` without the unfit ones (order preserved)."""
    return [m for m in matches if not is_unfit(m, now)]


def is_direct(match: KBMatch, now: datetime | None = None) -> bool:
    """Near-exact match, or a very close match to a fresh fact-check: its verdict is used without asking the LLM."""
    if match.similarity > RAG_HIGH_SIM:
        return True
    if RAG_FRESH_DAYS <= 0 or match.similarity < RAG_FRESH_DIRECT_SIM:
        return False
    age = age_days(trusted_date(match), now)
    return age is not None and age <= RAG_FRESH_DAYS


def should_cite(match: KBMatch, verdict: str, *, used_llm: bool) -> bool:
    """Whether ``match`` may be shown to the user as evidence for ``verdict``.

    Near-exact matches always; an LLM ruling of FAKE/REAL (it judged the claim against the match); otherwise
    only when the similarity is at least ``RAG_CITE_MIN_SIM``. An UNVERIFIED verdict by the LLM means the
    match did not settle the claim, so it is cited only if it is still clearly on topic."""
    if is_direct(match):
        return True
    if used_llm and verdict in ("FAKE", "REAL"):
        return True
    return match.similarity >= RAG_CITE_MIN_SIM


def relevance(similarity: float) -> str:
    """``direct`` only for a near-exact match; anything else is a *related* fact-check, not a ruling on this text."""
    return "direct" if similarity > RAG_HIGH_SIM else "related"


def describe(match: KBMatch, now: datetime | None = None) -> dict:
    """What the API tells a client about the evidence behind a verdict."""
    return {
        "similarity": round(match.similarity, 3),
        "date": trusted_date(match) or None,
        "age_days": age_days(trusted_date(match), now),
        "relevance": relevance(match.similarity),
    }
