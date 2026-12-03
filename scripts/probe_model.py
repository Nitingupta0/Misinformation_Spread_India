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

from probe_similarity import DEFAULT_LANGUAGES, fetch_vectors, pair_stats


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


def compare(current: dict | None, candidate: dict | None, *, current_en: dict | None = None,
            candidate_en: dict | None = None) -> str:
    """Judge a candidate for one language *relative to English under the same model*.

    Models use very different similarity scales (e5 squeezes every score into roughly 0.7-1.0), so comparing
    absolute means across models would call a healthy model "worse". What matters is how far a language sits
    above English within each model: that gap is the collapse. This says nothing about whether related pairs
    score higher than unrelated ones; use scripts/eval_retrieval.py for that."""
    if current is None or candidate is None:
        return "n/a (too few entries)"
    if current_en is None or candidate_en is None:
        return "n/a (needs English as the reference)"
    gap_now = current["mean"] - current_en["mean"]
    gap_cand = candidate["mean"] - candidate_en["mean"]
    if gap_now >= 0.25 and gap_cand < 0.10:
        return f"FIXES the collapse (gap over English {gap_now:+.2f} -> {gap_cand:+.2f})"
    if gap_cand - gap_now >= 0.10:
        return f"WORSE relative to English ({gap_now:+.2f} -> {gap_cand:+.2f})"
    if gap_now - gap_cand >= 0.10:
        return f"better ({gap_now:+.2f} -> {gap_cand:+.2f})"
    return f"about the same ({gap_now:+.2f} -> {gap_cand:+.2f})"


async def main_async(args) -> int:
    from sentence_transformers import SentenceTransformer

    from config.settings import QDRANT_COLLECTION, QDRANT_URL

    url = args.qdrant_url or QDRANT_URL
    print(f"Loading {args.model} ...")
    model = SentenceTransformer(args.model)
    print(f"\nRandom pairs of DIFFERENT entries per language. 'now' = stored vectors, 'cand' = {args.model}")
    print("Judged relative to English under the same model (scales differ between models).\n")
    results = {}
    for language in args.languages:
        stored = await fetch_vectors(url, QDRANT_COLLECTION, language, args.per_language)
        texts = await fetch_texts(url, QDRANT_COLLECTION, language, args.per_language)
        vectors = model.encode([args.prefix + t for t in texts], show_progress_bar=False, normalize_embeddings=True) if texts else []
        results[language] = (
            pair_stats(stored, n_pairs=args.pairs),
            pair_stats(vectors, n_pairs=args.pairs) if len(texts) >= 2 else None,
        )
    now_en, cand_en = results.get("en", (None, None))
    print(f"{'lang':<5}{'n':>5} {'mean now':>9}{'mean cand':>10}{'p95 now':>9}{'p95 cand':>9}   result")
    for language, (now, cand) in results.items():
        if now is None or cand is None:
            print(f"{language:<5}{'<2':>5}   (not enough entries)")
            continue
        verdict = "reference" if language == "en" else compare(now, cand, current_en=now_en, candidate_en=cand_en)
        print(f"{language:<5}{now['entries']:>5} {now['mean']:>9.2f}{cand['mean']:>10.2f}{now['p95']:>9.2f}{cand['p95']:>9.2f}   {verdict}")
    print("\nThis only shows that unrelated texts no longer look alike. It does NOT show that related texts score higher")
    print("than unrelated ones. Run scripts/eval_retrieval.py before migrating anything.")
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
