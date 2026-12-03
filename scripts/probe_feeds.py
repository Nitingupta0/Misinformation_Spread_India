"""Which fact-checker feeds actually carry recent items? Read-only: no model, no Qdrant, nothing stored.

    python scripts/probe_feeds.py

Fetches each feed the live ingester uses and prints HTTP status, how many items it returned and how old the newest
one is. Run this BEFORE a long catch-up: it shows in a minute which sources are alive, blocked (403) or stale, so you
know what the knowledge base can realistically gain.
"""
from __future__ import annotations

import asyncio

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.evidence import age_days, to_iso


def newest_age(published: list[str]) -> int | None:
    """Age in days of the most recent readable date, or None."""
    ages = [a for a in (age_days(to_iso(p)) for p in published) if a is not None]
    return min(ages) if ages else None


async def probe(feed, session) -> tuple[str, str, int | None, int | None]:
    import aiohttp
    import feedparser

    try:
        async with session.get(feed.url, timeout=aiohttp.ClientTimeout(total=25)) as resp:
            if resp.status != 200:
                return feed.key, f"HTTP {resp.status}", None, None
            body = await resp.text()
    except Exception as exc:
        return feed.key, f"error: {type(exc).__name__}", None, None
    entries = feedparser.parse(body).entries
    dates = [getattr(e, "published", "") or getattr(e, "updated", "") for e in entries]
    return feed.key, "ok", len(entries), newest_age(dates)


async def main_async() -> None:
    import aiohttp

    from rag.ingester import FACT_CHECKER_FEEDS

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
    async with aiohttp.ClientSession(headers=headers) as session:
        rows = await asyncio.gather(*(probe(f, session) for f in FACT_CHECKER_FEEDS))
    print(f"{'feed':<20}{'status':<16}{'items':>6}{'newest (days old)':>20}")
    for key, status, count, newest in rows:
        print(f"{key:<20}{status:<16}{'-' if count is None else count:>6}{'-' if newest is None else newest:>20}")
    alive = [r for r in rows if r[3] is not None and r[3] <= 14]
    print(f"\n{len(alive)} of {len(rows)} feeds have an item from the last 14 days.")


if __name__ == "__main__":
    asyncio.run(main_async())
