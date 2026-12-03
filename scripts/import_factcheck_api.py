"""Import recent fact-checks from the Google Fact Check Tools API (free; dry run unless --apply).

    set FACTCHECK_API_KEY=...            (Windows)     export FACTCHECK_API_KEY=...   (Linux/macOS)
    python scripts/import_factcheck_api.py                       # last 45 days, Indian fact-checkers, report only
    python scripts/import_factcheck_api.py --days 90 --apply     # store them

The API aggregates the ClaimReview markup that most fact-checkers publish (claim, rating, link, date), so it reaches
sources that have no RSS feed here. It needs a free API key: Google Cloud console -> create a project -> enable "Fact
Check Tools API" -> Credentials -> API key. No billing is involved. The key is read from the environment and never printed.

The report shows which ratings could not be mapped to a verdict (they are skipped, never guessed) so the mapping can be
extended if an important publisher uses unusual wording.
"""
from __future__ import annotations

import argparse
import asyncio
import os
from collections import Counter

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.curated import dedupe, items_from_api_response

ENDPOINT = "https://factchecktools.googleapis.com/v1alpha1/claims:search"
# One request series per publisher site: the API needs a query or a publisher filter.
SITES = (
    "altnews.in", "boomlive.in", "factly.in", "vishvasnews.com", "newschecker.in", "factcrescendo.com",
    "thequint.com", "indiatoday.in", "newsmeter.in", "dfrac.org", "logicallyfacts.com", "pib.gov.in",
    "thip.media", "factchecker.in", "telugu.factly.in",
)
QUERIES = ("India", "Modi", "viral video", "WhatsApp", "election", "government", "bank", "Hindu Muslim", "Delhi")


async def fetch_all(key: str, *, days: int, pages: int, params_list: list[dict]) -> tuple[list, Counter, Counter]:
    import aiohttp

    items, stats, per_request = [], Counter(), Counter()
    async with aiohttp.ClientSession() as session:
        for extra in params_list:
            label = extra.get("reviewPublisherSiteFilter") or extra.get("query")
            token = None
            for _ in range(pages):
                params = {"key": key, "maxAgeDays": days, "pageSize": 100, **extra}
                if token:
                    params["pageToken"] = token
                async with session.get(ENDPOINT, params=params, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                    if resp.status != 200:
                        per_request[f"{label}: HTTP {resp.status}"] += 1
                        break
                    data = await resp.json()
                found = items_from_api_response(data, stats)
                items.extend(found)
                per_request[str(label)] += len(found)
                token = data.get("nextPageToken")
                if not token:
                    break
    return items, stats, per_request


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--days", type=int, default=45, help="only fact-checks reviewed within this many days")
    parser.add_argument("--pages", type=int, default=3, help="result pages (100 each) per site or query")
    parser.add_argument("--apply", action="store_true", help="store the items (default: report only)")
    parser.add_argument("--qdrant-url", default=None)
    args = parser.parse_args()

    key = os.environ.get("FACTCHECK_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set FACTCHECK_API_KEY first (see the top of this file for how to get a free key).")

    params_list = [{"reviewPublisherSiteFilter": site} for site in SITES] + [{"query": q} for q in QUERIES]
    items, stats, per_request = asyncio.run(fetch_all(key, days=args.days, pages=args.pages, params_list=params_list))
    items = dedupe(items)
    print(f"{len(items)} distinct fact-checks from the last {args.days} days.")
    print("Per site / query:", dict(per_request))
    print("Verdicts:", dict(Counter(i.verdict for i in items)))
    print("Languages:", dict(Counter(i.language for i in items)))
    print("Publishers:", dict(Counter(i.source_name for i in items).most_common(12)))
    if items:
        print("Newest:", max(i.date for i in items)[:10], " Oldest:", min(i.date for i in items)[:10])
    if stats:
        print("Skipped:", dict(stats.most_common(12)))
    if not args.apply or not items:
        print("\n(report only: nothing embedded or stored)")
        return

    from config.settings import QDRANT_URL
    from ingest_datasets import ingest

    asyncio.run(ingest(items, args.qdrant_url or QDRANT_URL, 64))


if __name__ == "__main__":
    main()
