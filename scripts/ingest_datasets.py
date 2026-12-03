"""Bulk-import public fact-check datasets into the RAG knowledge base (Qdrant).

Steps
-----
  python scripts/fetch_datasets.py fakecovid hindi       # download (CC0 / MIT), into data/external/
  python scripts/ingest_datasets.py --dry-run            # see exactly what would be imported
  python scripts/ingest_datasets.py                      # embed + upsert into Qdrant (needs Qdrant + the MiniLM model)

Imported items use the same schema and ids as the live ingester, so the import is idempotent:
running it twice overwrites rather than duplicates. Each stored point carries a ``dataset`` field
naming its origin and licence. See docs/data-expansion.md for what is and is not imported, and why.

Undo (reversible: re-run the import to put the points back):
  python scripts/ingest_datasets.py --remove-imported --dry-run    # count the points that would be removed
  python scripts/ingest_datasets.py --remove-imported              # delete ONLY points whose `dataset` field marks them as imported

Examples
--------
  python scripts/ingest_datasets.py --datasets fakecovid --scope indic --export kb_preview.jsonl --dry-run
  python scripts/ingest_datasets.py --qdrant-url http://localhost:6333 --batch 256
"""
from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.dataset_import import (
    IMPORT_DATASETS,
    ImportStats,
    dedupe,
    load_fakecovid,
    load_hindi,
    summarize,
    upsert_in_batches,
)


def load_items(datasets: list[str], root: Path, scope: str) -> tuple[list, dict]:
    items, report = [], {}
    for name in datasets:
        stats = ImportStats()
        if name == "fakecovid":
            path = root / "fakecovid" / "FakeCovid_July2020.csv"
            loader = load_fakecovid(path, scope=scope, stats=stats)
        else:
            path = root / "hindi-fake-news"
            loader = load_hindi(path, stats=stats)
        try:
            loaded = list(loader)
        except FileNotFoundError as exc:
            raise SystemExit(f"{exc}\nRun: python scripts/fetch_datasets.py {name}") from exc
        report[name] = {**stats.as_dict(), "kept": len(loaded)}
        items.extend(loaded)
    return dedupe(items), report


def print_summary(summary: dict, report: dict) -> None:
    print(f"\n{summary['items']} fact-check items ready ({summary['indic_language_items']} in Indian languages)")
    for name, info in report.items():
        print(f"  {name}: read {info['read']} rows, kept {info['kept']}, skipped {info['skipped'] or 'none'}")
    print("  verdicts:", summary["by_verdict"])
    print("  languages:", summary["by_language"])
    print("  top sources:", dict(list(summary["by_source"].items())[:6]))


async def ingest(items: list, qdrant_url: str, batch: int) -> None:
    try:
        from qdrant_client import AsyncQdrantClient
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise SystemExit(f"Missing dependency: {exc}. Run: pip install -r requirements.txt") from exc

    from config.settings import EMBEDDING_MODEL, QDRANT_COLLECTION

    print(f"\nLoading embedding model {EMBEDDING_MODEL} (first run downloads ~120 MB)...")
    model = SentenceTransformer(EMBEDDING_MODEL)
    client = AsyncQdrantClient(url=qdrant_url)
    try:
        before = await _count(client, QDRANT_COLLECTION)
        print(f"Qdrant {qdrant_url}: collection '{QDRANT_COLLECTION}' has {before} points before import")
        written = await upsert_in_batches(
            client, model, items, batch_size=batch,
            progress=lambda done, total, ok: print(f"  {done}/{total} processed, {ok} written", end="\r", flush=True),
        )
        after = await _count(client, QDRANT_COLLECTION)
        print(f"\nWrote {written} points; collection now has {after} (was {before}).")
        if written < len(items):
            raise SystemExit(f"Only {written} of {len(items)} items were written; check the Qdrant log.")
    finally:
        await client.close()


async def remove_imported(qdrant_url: str, *, dry_run: bool) -> None:
    """Delete only the points this importer wrote (payload ``dataset`` in IMPORT_DATASETS)."""
    try:
        from qdrant_client import AsyncQdrantClient
        from qdrant_client.http import models as qm
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise SystemExit(f"Missing dependency: {exc}. Run: pip install -r requirements.txt") from exc

    from config.settings import QDRANT_COLLECTION

    selector = qm.Filter(must=[qm.FieldCondition(key="dataset", match=qm.MatchAny(any=list(IMPORT_DATASETS)))])
    client = AsyncQdrantClient(url=qdrant_url)
    try:
        total = await _count(client, QDRANT_COLLECTION)
        imported = (await client.count(collection_name=QDRANT_COLLECTION, count_filter=selector, exact=True)).count
        print(f"Collection '{QDRANT_COLLECTION}': {total} points, of which {imported} were written by this importer.")
        if dry_run or imported == 0:
            print("(dry run: nothing deleted)" if dry_run else "Nothing to remove.")
            return
        await client.delete(collection_name=QDRANT_COLLECTION, points_selector=qm.FilterSelector(filter=selector))
        after = await _count(client, QDRANT_COLLECTION)
        print(f"Removed {total - after} points; {after} remain. Live-ingested points were not touched.")
    finally:
        await client.close()


async def _count(client, collection: str) -> int:
    try:
        return (await client.count(collection_name=collection, exact=True)).count
    except Exception:  # collection may not exist yet
        return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--datasets", nargs="+", choices=["fakecovid", "hindi"], default=["fakecovid", "hindi"])
    parser.add_argument("--scope", choices=["india", "indic", "all"], default="india",
                        help="FakeCovid rows to keep: India (default), India + any Indian-language article, or all 40 languages")
    parser.add_argument("--data-root", type=Path, default=Path("data/external"))
    parser.add_argument("--qdrant-url", default=None, help="default: QDRANT_URL from settings / .env")
    parser.add_argument("--batch", type=int, default=128)
    parser.add_argument("--limit", type=int, default=0, help="import only the first N items (smoke test)")
    parser.add_argument("--dry-run", action="store_true", help="report only; no model, no Qdrant")
    parser.add_argument("--export", type=Path, help="also write the items as JSON Lines")
    parser.add_argument("--remove-imported", action="store_true",
                        help="delete only the points this importer wrote (combine with --dry-run to just count them)")
    args = parser.parse_args()

    if args.remove_imported:
        from config.settings import QDRANT_URL

        asyncio.run(remove_imported(args.qdrant_url or QDRANT_URL, dry_run=args.dry_run))
        return

    items, report = load_items(args.datasets, args.data_root, args.scope)
    if args.limit:
        items = items[: args.limit]
    summary = summarize(items)
    print_summary(summary, report)

    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        with args.export.open("w", encoding="utf-8") as handle:
            for item in items:
                handle.write(json.dumps(asdict(item), ensure_ascii=False) + "\n")
        print(f"\nexported {len(items)} items -> {args.export}")
    if args.dry_run:
        print("\n(dry run: nothing embedded or stored)")
        return

    from config.settings import QDRANT_URL

    asyncio.run(ingest(items, args.qdrant_url or QDRANT_URL, args.batch))


if __name__ == "__main__":
    main()
