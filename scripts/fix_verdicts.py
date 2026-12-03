"""Correct fact-checks stored as "real" that are really debunks (dry run unless --apply).

    python scripts/fix_verdicts.py            # how many live-fed "real" points would change, with examples
    python scripts/fix_verdicts.py --apply    # relabel them (payload field `verdict` only; vectors untouched)

Why: the old heuristic read any "real"/"true"/"सच" in a headline or body as a true rating, so a debunk such as
"Video Is Not Real" or "वायरल वीडियो का सच" was stored as REAL, and a later matching claim could then be told it is
fine. The new rules (rag.ingester) let the headline decide and treat any negation as a debunk. This re-applies them to
points currently marked "real": it keeps "real" only when the headline states it explicitly, and otherwise changes the
point to "fake" (a debunk cue) or "misleading" (no clear rating). Bulk-imported datasets (they carry their own ratings)
and every point not marked "real" are left alone.
"""
from __future__ import annotations

import argparse
import asyncio
from collections import Counter

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.ingester import extract_verdict


def plan_relabels(points: list[tuple[object, dict]]) -> list[tuple[object, str, str, str]]:
    """(point id, old verdict, new verdict, title) for each "real" live-fed point the new rules would change."""
    changes = []
    for point_id, payload in points:
        if payload.get("dataset") or str(payload.get("verdict", "")).lower() != "real":
            continue
        new = extract_verdict(payload.get("title", ""), payload.get("content", ""))
        if new != "real":
            changes.append((point_id, "real", new, payload.get("title", "")))
    return changes


async def run(qdrant_url: str, *, apply: bool) -> int:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.http import models as qm

    from config.settings import QDRANT_COLLECTION

    client = AsyncQdrantClient(url=qdrant_url)
    try:
        flt = qm.Filter(must=[qm.FieldCondition(key="verdict", match=qm.MatchValue(value="real"))])
        points: list[tuple[object, dict]] = []
        offset = None
        while True:
            batch, offset = await client.scroll(collection_name=QDRANT_COLLECTION, scroll_filter=flt, limit=512,
                                                offset=offset, with_vectors=False,
                                                with_payload=["title", "content", "verdict", "dataset"])
            points.extend((p.id, p.payload or {}) for p in batch)
            if offset is None or not batch:
                break
        changes = plan_relabels(points)
        print(f"Live-fed points marked 'real': {len(points)}. The new rules would change {len(changes)} of them: "
              f"{dict(Counter(new for _, _, new, _ in changes))}.")
        for _, _, new, title in changes[:12]:
            print(f"  real -> {new:<10} {title[:90]}")
        if not changes:
            return 0
        if not apply:
            print("\nDry run: nothing written. Re-run with --apply to relabel them.")
            return 0
        for new in ("fake", "misleading"):
            ids = [pid for pid, _, n, _ in changes if n == new]
            for start in range(0, len(ids), 256):
                await client.set_payload(collection_name=QDRANT_COLLECTION, payload={"verdict": new},
                                         points=ids[start:start + 256])
        print(f"\nRelabelled {len(changes)} points. Vectors and all other fields were not touched.")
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
