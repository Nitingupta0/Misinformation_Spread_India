"""Compare candidate embedding models on your own knowledge-base text (read-only).

    python scripts/probe_model.py intfloat/multilingual-e5-small --prefix "passage: "
    python scripts/probe_model.py sentence-transformers/LaBSE --languages en hi te ta ml bn

The current model was not trained on Tamil, Telugu, Bengali, Malayalam, Punjabi or Kannada, and unrelated
Tamil/Telugu entries look 0.7-0.8 similar to each other. This script re-embeds a sample of your KB's own
text per language with a candidate model and prints the same random-pair similarity statistics as
scripts/probe_similarity.py, next to the vectors currently stored, so you can see whether a candidate
removes the collapse BEFORE migrating anything. Nothing is written to Qdrant.

Needs Qdrant, `sentence-transformers`, and network access to download the candidate (first run).
Candidates worth trying (all multilingual): intfloat/multilingual-e5-small (384-d, same size as today;
uses "query: " / "passage: " prefixes), sentence-transformers/LaBSE (768-d), BAAI/bge-m3 (1024-d).
"""
from __future__ import annotations

import argparse
import asyncio

from _bootstrap import bootstrap_src

bootstrap_src()

from probe_similarity import DEFAULT_LANGUAGES, fetch_vectors, pair_stats, verdict_for


async def fetch_texts(url: str, collection: str, language: str, limit: int) -> list[str]:
    """The exact text the ingester embeds (title + first 200 characters of content) for a language sample."""
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.http import models as qm

    from rag.embedder import build_rag_text

    client = AsyncQdrantClient(url=url)
    try:
        flt = qm.Filter(must=[qm.FieldCondition(key="language", match=qm.MatchValue(value=language))])
        texts: list[str] = []
        offset = None
        while len(texts) < limit:
            points, offset = await client.scroll(
                collection_name=collection, scroll_filter=flt, limit=min(256, limit - len(texts)),
                offset=offset, with_payload=True, with_vectors=False,
            )
            texts.extend(build_rag_text(p.payload.get("title", ""), p.payload.get("content", "")) for p in points if p.payload)
            if offset is None or not points:
                break
        return texts
    finally:
        await client.close()


def compare(current: dict | None, candidate: dict | None) -> str:
    if current is None or candidate is None:
        return "n/a (too few entries)"
    drop = current["mean"] - candidate["mean"]
    if candidate["share_ge_90"] < 0.01 <= current["share_ge_90"]:
        return f"FIXES the collapse (mean {current['mean']:.2f} -> {candidate['mean']:.2f})"
    if drop >= 0.10:
        return f"better (mean {current['mean']:.2f} -> {candidate['mean']:.2f})"
    if drop <= -0.10:
        return f"WORSE (mean {current['mean']:.2f} -> {candidate['mean']:.2f})"
    return "about the same"


async def main_async(args) -> int:
    from sentence_transformers import SentenceTransformer

    from config.settings import QDRANT_COLLECTION, QDRANT_URL

    url = args.qdrant_url or QDRANT_URL
    print(f"Loading {args.model} ...")
    model = SentenceTransformer(args.model)
    print(f"\nRandom pairs of DIFFERENT entries per language. 'now' = stored vectors, 'cand' = {args.model}\n")
    print(f"{'lang':<5}{'n':>5} {'mean now':>9}{'mean cand':>10}{'p95 now':>9}{'p95 cand':>9}{'>=.90 now':>10}{'>=.90 cand':>11}   result")
    for language in args.languages:
        stored = await fetch_vectors(url, QDRANT_COLLECTION, language, args.per_language)
        texts = await fetch_texts(url, QDRANT_COLLECTION, language, args.per_language)
        now = pair_stats(stored, n_pairs=args.pairs)
        vectors = model.encode([args.prefix + t for t in texts], show_progress_bar=False, normalize_embeddings=True) if texts else []
        cand = pair_stats(vectors, n_pairs=args.pairs) if len(texts) >= 2 else None
        if now is None or cand is None:
            print(f"{language:<5}{len(texts):>5}   (not enough entries)")
            continue
        print(f"{language:<5}{now['entries']:>5} {now['mean']:>9.2f}{cand['mean']:>10.2f}{now['p95']:>9.2f}{cand['p95']:>9.2f}"
              f"{now['share_ge_90']:>10.1%}{cand['share_ge_90']:>11.1%}   {compare(now, cand)}  [{verdict_for(cand, None)[:14]}]")
    print("\nA candidate is only worth migrating to if it fixes the collapse for te/ta WITHOUT making en/hi worse,")
    print("and a high similarity should still mean related. Check that on real claim pairs before re-embedding the KB.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", help="sentence-transformers model id, e.g. intfloat/multilingual-e5-small")
    parser.add_argument("--prefix", default="", help='text prefix the model expects, e.g. "passage: " for e5')
    parser.add_argument("--languages", nargs="+", default=list(DEFAULT_LANGUAGES))
    parser.add_argument("--per-language", type=int, default=300)
    parser.add_argument("--pairs", type=int, default=20000)
    parser.add_argument("--qdrant-url", default=None)
    raise SystemExit(asyncio.run(main_async(parser.parse_args())))


if __name__ == "__main__":
    main()
