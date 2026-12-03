"""Add real, recently published fact-checks that you pick by hand (dry run unless --apply).

    python scripts/add_factchecks.py my_factchecks.csv            # validate and show what would be added
    python scripts/add_factchecks.py my_factchecks.csv --apply    # embed and store them

The file is a CSV (header row) or JSON / JSON Lines list with these fields:
    claim      the claim that was checked, as the fact-checker states it (required)
    rating     the fact-checker's own rating: False, Fake, Misleading, Partly False, True ... (required)
    url        link to the fact-check article (required)
    source     the fact-checker's name, e.g. BOOM, Factly, PIB Fact Check (required)
    date       publication date, e.g. 2026-12-01 (required)
    headline   the article headline (optional, improves matching)
    language   en, hi, ta ... (optional; detected when empty)

Use it to make sure the claims you will demonstrate are covered by genuine published fact-checks. Every entry must
be a real fact-check with a working link; the points are tagged "curated-by-hand" so they can be listed or removed
later (python scripts/ingest_datasets.py --remove-imported removes ALL imported tags, so prefer deleting by that tag).
Needs Qdrant and the MiniLM model only with --apply.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.curated import load_curated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--apply", action="store_true", help="store the items (default: validate only)")
    parser.add_argument("--qdrant-url", default=None)
    args = parser.parse_args()

    items, problems = load_curated(args.file)
    print(f"{len(items)} valid fact-checks, {len(problems)} rejected.")
    for line in problems:
        print("  rejected -", line)
    if items:
        print("  verdicts:", dict(Counter(i.verdict for i in items)))
        print("  newest:", max(i.date for i in items)[:10], " oldest:", min(i.date for i in items)[:10])
        for item in items[:10]:
            print(f"  [{item.verdict:<10}] {item.source_name:<18} {item.date[:10]}  {item.title[:80]}")
    if problems:
        raise SystemExit("Fix the rejected rows first; nothing was stored.")
    if not items or not args.apply:
        print("\n(dry run: nothing embedded or stored)" if items else "\nNothing to add.")
        return

    from config.settings import QDRANT_URL
    from ingest_datasets import ingest

    asyncio.run(ingest(items, args.qdrant_url or QDRANT_URL, 64))


if __name__ == "__main__":
    main()
