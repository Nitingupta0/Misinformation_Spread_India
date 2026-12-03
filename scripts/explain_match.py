"""Explain how the knowledge base scores a claim — read-only, deletes nothing.

    python scripts/explain_match.py "Supreme Court upholds electoral bonds judgment"

Prints the nearest knowledge-base entries (similarity, verdict, origin), which scoring band the best
match puts the claim in, and what the scorer concludes WITH and WITHOUT bulk-imported points. Use it
to see exactly which entry changed a verdict after an import, instead of guessing.

Needs Qdrant and the MiniLM model (the same as the app).
"""
from __future__ import annotations

import argparse
import asyncio

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.diagnostics import explain
from rag.rag_scorer import SEARCH_TOP_K
from rag.evidence import is_unfit, trusted_date


async def run(text: str, top: int, qdrant_url: str | None) -> int:
    from config.settings import GROQ_API_KEY, QDRANT_URL
    from rag.embedder import build_rag_text
    from rag.knowledge_base import KnowledgeBase

    try:
        from sentence_transformers import SentenceTransformer

        from config.settings import EMBEDDING_MODEL
    except ImportError as exc:
        raise SystemExit(f"Missing dependency: {exc}") from exc

    vector = SentenceTransformer(EMBEDDING_MODEL).encode([build_rag_text(text, "")], show_progress_bar=False)[0].tolist()
    kb = KnowledgeBase(qdrant_url or QDRANT_URL)
    # Fetch more than we show so "ignoring imported" still has live-ingested candidates to fall back on.
    matches = await kb.search(vector, top_k=max(top * 6, 30))
    total = await kb.count()
    await kb.close()
    if not matches:
        print("No matches returned. Is Qdrant running at that address, and is the collection filled?")
        return 1

    print(f"Claim: {text}\nKB size: {total} points; showing top {top} of {len(matches)} nearest\n")
    print(f"(rows marked * are the {SEARCH_TOP_K} nearest: the only ones the scorer looks at)")
    print(f"{'#':>2}  {'sim':>5}  {'verdict':<10} {'published':<10} {'origin':<22} {'lang':<5} claim")
    for rank, m in enumerate(sorted(matches, key=lambda x: -x.similarity)[:top], 1):
        origin = m.dataset or "live feed"
        flag = "  [ignored: old or undated, and only related]" if is_unfit(m) else ""
        print(f"{rank:>2}{'*' if rank <= SEARCH_TOP_K else ' '} {m.similarity:>5.2f}  {m.verdict:<10} "
              f"{(trusted_date(m)[:10] or 'unknown'):<10} {origin[:22]:<22} "
              f"{m.language:<5} {m.title[:70]}{flag}")

    llm = bool(GROQ_API_KEY)
    result = explain(matches, llm_available=llm)
    print(f"\nLLM arbitration configured: {'yes' if llm else 'NO (GROQ_API_KEY unset): fallback scoring is used'}")
    for label, key in (("With all KB points", "with_all_points"), ("Ignoring imported points", "ignoring_imported")):
        d = result[key]
        shown = d.verdict or "no RAG signal"
        print(f"\n{label}: band={d.band}  verdict={shown}")
        print(f"  {d.note}")
        if d.top:
            print(f"  decided by: [{d.top.verdict}] {d.top.title[:80]}  (sim {d.top.similarity:.2f}, published {trusted_date(d.top)[:10] or 'unknown'}, {d.top.dataset or 'live feed'})")
    if result["imported_changes_verdict"]:
        print("\n>>> The imported data changes the RAG verdict for this claim.")
    else:
        print("\nThe imported data does not change the RAG verdict for this claim.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", help="the claim to explain")
    parser.add_argument("--top", type=int, default=8, help="how many nearest entries to list")
    parser.add_argument("--qdrant-url", default=None)
    args = parser.parse_args()
    raise SystemExit(asyncio.run(run(args.text, args.top, args.qdrant_url)))


if __name__ == "__main__":
    main()
