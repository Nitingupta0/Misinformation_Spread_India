"""Catch the knowledge base up with recent fact-checks, then report how fresh it is.

    python scripts/refresh_kb.py --report-only          # how fresh is the KB? writes nothing
    python scripts/refresh_kb.py                        # fill the gap since the newest stored fact-check, then one feed pass
    python scripts/refresh_kb.py --since-days 120       # choose how far back to fill (default: the gap + 7 days)

Why: the live ingester had been off for over a month, so fact-checks of this month's hoaxes were not in the
KB and the check could not recognise them. The feeds only expose the newest few items; the archive pages
(WordPress API / ?paged=N) go further back, so the catch-up uses those first. Both paths are idempotent: an item
already stored is overwritten with the same data, not duplicated. The backfill checkpoint is moved aside (not
deleted) because it would otherwise skip the newest pages it already marked done.

Run it ahead of time, never during a presentation. Needs Qdrant, the MiniLM model and network access to the
fact-checker sites. Groq is not needed for the backfill.
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.evidence import age_days

WINDOWS = (7, 30, 90)
DEFAULT_SINCE_DAYS = 60   # when the KB has no live item to measure the gap from


def summarize_freshness(payloads: list[dict], now: datetime | None = None) -> dict:
    """Newest publication date overall and per source, and how many live-fed points fall in recent windows.

    Bulk-imported points (they carry a ``dataset``) are historical and left out: they say nothing about whether
    the live feeds are working."""
    per_source: dict[str, int | None] = defaultdict(lambda: None)
    recent = dict.fromkeys(WINDOWS, 0)
    live = 0
    for payload in payloads:
        if payload.get("dataset"):
            continue
        live += 1
        age = age_days(payload.get("date"), now)
        source = payload.get("source_name") or payload.get("source") or "unknown"
        if age is None:
            per_source.setdefault(source, None)
            continue
        current = per_source.get(source)
        per_source[source] = age if current is None else min(current, age)
        for window in WINDOWS:
            if age <= window:
                recent[window] += 1
    known = [a for a in per_source.values() if a is not None]
    return {
        "live_points": live,
        "newest_age_days": min(known) if known else None,
        "recent": recent,
        "newest_age_by_source": dict(sorted(per_source.items(), key=lambda kv: (kv[1] is None, kv[1] or 0))),
    }


def format_report(summary: dict) -> str:
    lines = [f"Live-fed fact-checks in the KB: {summary['live_points']}"]
    newest = summary["newest_age_days"]
    lines.append("Newest live fact-check: " + ("none with a readable date" if newest is None else f"{newest} day(s) old"))
    lines.append("Published within: " + ", ".join(f"{w} days: {n}" for w, n in summary["recent"].items()))
    lines.append("Newest per source (days old):")
    for source, age in summary["newest_age_by_source"].items():
        lines.append(f"  {source:<28} {'no dated items' if age is None else age}")
    if newest is not None and newest > 14:
        lines.append("\nWARNING: nothing newer than two weeks. New hoaxes cannot be recognised until the feeds are ingested.")
    return "\n".join(lines)


async def freshness(qdrant_url: str) -> dict:
    from qdrant_client import AsyncQdrantClient

    from config.settings import QDRANT_COLLECTION

    client = AsyncQdrantClient(url=qdrant_url)
    try:
        payloads: list[dict] = []
        offset = None
        while True:
            points, offset = await client.scroll(
                collection_name=QDRANT_COLLECTION, limit=1024, offset=offset, with_vectors=False,
                with_payload=["date", "source_name", "source", "dataset"],
            )
            payloads.extend(p.payload or {} for p in points)
            if offset is None or not points:
                break
        return summarize_freshness(payloads)
    finally:
        await client.close()


def move_checkpoint_aside() -> Path | None:
    from rag.backfill import CHECKPOINT_PATH

    if not CHECKPOINT_PATH.exists():
        return None
    target = CHECKPOINT_PATH.with_name(f"{CHECKPOINT_PATH.stem}.{int(time.time())}.bak")
    CHECKPOINT_PATH.rename(target)
    return target


async def refresh(max_pages: int, delay: float, qdrant_url: str, feeds: bool, since_days: int | None) -> None:
    from rag.backfill import run_backfill
    from rag.ingester import run_ingestion

    before = await freshness(qdrant_url)
    print("Before:\n" + format_report(before) + "\n")
    if since_days is None:
        newest = before["newest_age_days"]
        since_days = DEFAULT_SINCE_DAYS if newest is None else newest + 7
    print(f"Filling the gap: fact-checks published in the last {since_days} days (each source stops at the first older page).\n")
    moved = move_checkpoint_aside()
    if moved:
        print(f"Old backfill checkpoint kept as {moved}\n")
    await run_backfill(max_pages=max_pages, delay=delay, since_days=since_days)
    if feeds:
        await run_ingestion()
    print("\nAfter:\n" + format_report(await freshness(qdrant_url)))


def main() -> None:
    from config.settings import QDRANT_URL

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--max-pages", type=int, default=80, help="safety cap on archive pages per source")
    parser.add_argument("--since-days", type=int, default=None, help="how far back to fill (default: the gap + 7 days)")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between page fetches")
    parser.add_argument("--no-feeds", action="store_true", help="skip the RSS pass (it asks Groq to label some items)")
    parser.add_argument("--report-only", action="store_true", help="only print how fresh the KB is")
    parser.add_argument("--qdrant-url", default=None)
    args = parser.parse_args()
    url = args.qdrant_url or QDRANT_URL

    Path("logs").mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if args.report_only:
        print(format_report(asyncio.run(freshness(url))))
        return
    asyncio.run(refresh(args.max_pages, args.delay, url, feeds=not args.no_feeds, since_days=args.since_days))


if __name__ == "__main__":
    main()
