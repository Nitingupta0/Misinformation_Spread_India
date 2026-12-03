"""Measure how "similar" unrelated knowledge-base entries look, per language (read-only).

    python scripts/probe_similarity.py
    python scripts/probe_similarity.py --languages en hi te ta ml --per-language 400 --output probe.json

Why: a real Tamil/Telugu story was matched to an unrelated Telugu fact-check at similarity 0.95-0.97.
If random pairs of *different* entries in a language already score that high, the embedding cannot
tell short texts in that language apart, and a high similarity there is not evidence of anything. This
script reads the vectors already stored in Qdrant (no model needed), samples random pairs of distinct
entries within each language and reports the similarity distribution. Entries are all fact-checks, so
this is an upper bound on "unrelated"; compare languages with each other and with English.

Needs only Qdrant.
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

import numpy as np

from _bootstrap import bootstrap_src

bootstrap_src()

DEFAULT_LANGUAGES = ("en", "hi", "bn", "te", "ta", "ml", "mr", "gu", "pa", "ur")
LEVELS = (0.80, 0.90, 0.95)


def pair_stats(vectors, *, n_pairs: int = 20000, seed: int = 0) -> dict | None:
    """Cosine-similarity distribution over random pairs of DIFFERENT vectors; ``None`` if < 2 vectors."""
    matrix = np.asarray(vectors, dtype=float)
    if matrix.ndim != 2 or len(matrix) < 2:
        return None
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.where(norms == 0, 1.0, norms)
    rng = np.random.default_rng(seed)
    n = len(matrix)
    left = rng.integers(0, n, size=n_pairs)
    right = (left + rng.integers(1, n, size=n_pairs)) % n          # guaranteed different from `left`
    sims = np.einsum("ij,ij->i", matrix[left], matrix[right])
    out = {
        "entries": n,
        "pairs": int(n_pairs),
        "mean": round(float(sims.mean()), 3),
        "p50": round(float(np.percentile(sims, 50)), 3),
        "p95": round(float(np.percentile(sims, 95)), 3),
        "p99": round(float(np.percentile(sims, 99)), 3),
    }
    for level in LEVELS:
        out[f"share_ge_{int(level * 100)}"] = round(float((sims >= level).mean()), 4)
    return out


def verdict_for(stats: dict, baseline: dict | None) -> str:
    """One-line reading of a language's numbers (relative to English when available)."""
    if stats["share_ge_90"] >= 0.01:
        return "COLLAPSE RISK: >=1% of unrelated pairs score >=0.90, so a 0.9+ match proves little"
    if baseline and stats["p95"] >= baseline["p95"] + 0.10:
        return "inflated: unrelated pairs look noticeably more similar than in English"
    return "ok"


MIN_ENTRIES_TO_DECIDE = 100


def suggest_floors(rows: dict[str, dict | None]) -> dict:
    """Turn the probe table into ``RAG_LANGUAGE_MIN_SIM`` advice.

    Only languages with a *measured collapse* (>=1 % of unrelated pairs at >= 0.90) and enough entries
    (>= 100) are switched off; thin samples are reported as undecided rather than guessed, and
    merely "inflated" languages are left alone (their effect needs the sweep, not the probe)."""
    off, undecided, watch = [], [], []
    for language, stats in rows.items():
        if stats is None or stats["entries"] < MIN_ENTRIES_TO_DECIDE:
            undecided.append(language)
        elif stats["share_ge_90"] >= 0.01:
            off.append(language)
        elif stats["p95"] >= 0.60:
            watch.append(language)
    return {
        "off": off,
        "undecided_too_few_entries": undecided,
        "watch": watch,
        "env": "RAG_LANGUAGE_MIN_SIM=" + ",".join(f"{lang}=off" for lang in off) if off else "",
    }


async def fetch_vectors(url: str, collection: str, language: str, limit: int) -> list[list[float]]:
    from qdrant_client import AsyncQdrantClient
    from qdrant_client.http import models as qm

    client = AsyncQdrantClient(url=url)
    try:
        flt = qm.Filter(must=[qm.FieldCondition(key="language", match=qm.MatchValue(value=language))])
        vectors: list[list[float]] = []
        offset = None
        while len(vectors) < limit:
            points, offset = await client.scroll(
                collection_name=collection, scroll_filter=flt, limit=min(256, limit - len(vectors)),
                offset=offset, with_vectors=True, with_payload=False,
            )
            vectors.extend(p.vector for p in points if p.vector)
            if offset is None or not points:
                break
        return vectors
    finally:
        await client.close()


async def main_async(args) -> int:
    from config.settings import QDRANT_COLLECTION, QDRANT_URL

    url = args.qdrant_url or QDRANT_URL
    rows: dict[str, dict | None] = {}
    for language in args.languages:
        vectors = await fetch_vectors(url, QDRANT_COLLECTION, language, args.per_language)
        rows[language] = pair_stats(vectors, n_pairs=args.pairs, seed=args.seed)

    baseline = rows.get("en")
    print(f"Random pairs of DIFFERENT entries within each language ({url}, collection '{QDRANT_COLLECTION}')\n")
    print(f"{'lang':<5}{'entries':>8}{'mean':>7}{'p95':>7}{'p99':>7}{'>=0.80':>9}{'>=0.90':>9}{'>=0.95':>9}   reading")
    for language, s in rows.items():
        if s is None:
            print(f"{language:<5}{'<2':>8}   (not enough entries)")
            continue
        print(f"{language:<5}{s['entries']:>8}{s['mean']:>7.2f}{s['p95']:>7.2f}{s['p99']:>7.2f}"
              f"{s['share_ge_80']:>9.1%}{s['share_ge_90']:>9.1%}{s['share_ge_95']:>9.1%}   {verdict_for(s, baseline)}")
    advice = suggest_floors(rows)
    print("\nSuggestion (languages where retrieval is measurably unreliable):")
    if advice["env"]:
        print(f"  add to .env:  {advice['env']}")
        print("  (retrieval is then skipped for those languages; the app says so via the weak-coverage warning)")
    else:
        print("  none: no language with enough entries shows a collapse")
    if advice["watch"]:
        print(f"  watch (p95 >= 0.60, not collapsed): {', '.join(advice['watch'])}")
    if advice["undecided_too_few_entries"]:
        print(f"  undecided (< {MIN_ENTRIES_TO_DECIDE} entries, readings are weak): {', '.join(advice['undecided_too_few_entries'])}")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"languages": rows, "suggestion": advice}, indent=2), encoding="utf-8")
        print(f"\nwrote {args.output}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--languages", nargs="+", default=list(DEFAULT_LANGUAGES))
    parser.add_argument("--per-language", type=int, default=400, help="entries sampled per language")
    parser.add_argument("--pairs", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--qdrant-url", default=None)
    parser.add_argument("--output", type=Path)
    raise SystemExit(asyncio.run(main_async(parser.parse_args())))


if __name__ == "__main__":
    main()
