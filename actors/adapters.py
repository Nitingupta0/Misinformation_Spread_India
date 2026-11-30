"""Adapters for coordination detection inputs."""
from __future__ import annotations

from datetime import datetime, timezone

from sources.fetcher import NewsItem


def items_to_events(items: list[NewsItem]) -> list[dict]:
    """Convert NewsItems into trace-friendly event dictionaries.

    One event per item, attributed to the *publishing outlet*. Anonymous share
    counts/timestamps are deliberately NOT turned into accounts: a NewsItem
    carries no identity for whoever shared it, and inventing one account per
    share makes every shared story look like a perfectly coordinated group
    (each fabricated account has, by construction, the same behaviour).

    Coordination between *accounts* needs account-level events (user id, what
    they shared, when) — see ``actors.detector.detect_account_coordination`` and
    ``docs/coordination.md``.
    """
    return [
        {
            "tweet_id": f"news:{item.id}",
            "user_id": f"source:{item.source_key}",
            "timestamp": _as_utc(item.published_at),
            "raw": {
                "entities": {
                    "hashtags": [],
                    "urls": [{"expanded_url": item.url}],
                    "user_mentions": [],
                }
            },
        }
        for item in items
    ]


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
