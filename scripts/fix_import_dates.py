"""Blank the made-up publication dates on bulk-imported points (dry run unless --apply).

    python scripts/fix_import_dates.py            # count what would change, change nothing
    python scripts/fix_import_dates.py --apply    # write date="" on those points (payload only; vectors untouched)

The first version of the importer stamped the import time on items whose source had no date (810 Hindi-dataset
articles), so years-old fact-checks looked brand new. The scorer already ignores such dates (rag.evidence), but
the stored value still shows up elsewhere. This sets it to "" ("unknown") for imported points whose date is within
two days of their own ingestion time. Only the `date` field of points that carry a `dataset` tag is touched.
"""
from __future__ import annotations

import argparse
import asyncio

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.evidence import is_import_stamp
from rag.provenance import HISTORICAL_DATASETS


async def run(qdrant_url: str, *, apply: bool) -> int:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.http import models as qm

    from config.settings import QDRANT_COLLECTION

    client = AsyncQdrantClient(url=qdrant_url)
    try:
        flt = qm.Filter(must=[qm.FieldCondition(key="dataset", match=qm.MatchAny(any=list(HISTORICAL_DATASETS)))])
        offset, scanned, stamped = None, 0, []
        while True:
            points, offset = await client.scroll(
                collection_name=QDRANT_COLLECTION, scroll_filter=flt, limit=512, offset=offset,
                with_payload=["date", "ingested_at", "dataset"], with_vectors=False,
            )
            for point in points:
                payload = point.payload or {}
                scanned += 1
                if payload.get("date") and is_import_stamp(payload.get("date"), payload.get("ingested_at")):
                    stamped.append(point.id)
            if offset is None or not points:
                break
        print(f"Imported points scanned: {scanned}. With an import-day stamp instead of a publication date: {len(stamped)}.")
        if not stamped:
            return 0
        if not apply:
            print("Dry run: nothing written. Re-run with --apply to set their date to \"\" (unknown).")
            return 0
        for start in range(0, len(stamped), 256):
            await client.set_payload(collection_name=QDRANT_COLLECTION, payload={"date": ""},
                                     points=stamped[start:start + 256])
        print(f"Updated {len(stamped)} points: date is now empty (unknown). Vectors and other fields were not touched.")
        return 0
    finally:
        await client.close()


def main() -> None:
    from config.settings import QDRANT_URL

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write the change (default: dry run)")
    parser.add_argument("--qdrant-url", default=None)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run(args.qdrant_url or QDRANT_URL, apply=args.apply)))


if __name__ == "__main__":
    main()
