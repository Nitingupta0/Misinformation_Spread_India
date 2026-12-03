"""Does an embedding model rank the RIGHT text above unrelated text, per language? (read-only, scale-free)

    python scripts/eval_retrieval.py                                   # the model the KB uses today
    python scripts/eval_retrieval.py intfloat/multilingual-e5-small --query-prefix "query: " --passage-prefix "passage: "
    python scripts/eval_retrieval.py sentence-transformers/LaBSE

scripts/probe_similarity.py and scripts/probe_model.py only look at UNRELATED pairs: they can show that a
model stops treating everything as similar, not that it still finds the related text. This closes that gap
with real labelled pairs. FakeCovid lists, for every fact-check, the English claim AND the headline of the
original article in its own language, so each row is a known matching pair. For each language we embed
the claims (queries) and the native headlines (passages), then ask: is the correct headline ranked first
among all headlines of that language?

Metrics are rank-based, so models with different similarity scales (MiniLM vs e5 vs LaBSE) compare fairly:

    recall@1 / recall@5   how often the correct headline is first / in the top 5
    MRR                   mean of 1/rank of the correct headline
    AUROC                 chance that the correct headline outscores a random wrong one (0.5 = no signal)
    chance@1              1/n, what random guessing would score; read recall@1 against it

Nothing is written anywhere. Needs the FakeCovid file (python scripts/fetch_datasets.py fakecovid) and
`sentence-transformers`; no Qdrant. Small languages have few pairs: look at `n` before trusting a number.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import re
from pathlib import Path

import numpy as np

from _bootstrap import bootstrap_src

bootstrap_src()

DEFAULT_LANGUAGES = ("en", "hi", "bn", "te", "ta", "ml", "mr", "gu", "pa", "ur")
DEFAULT_CSV = Path("data/external/fakecovid/FakeCovid_July2020.csv")
MIN_CHARS = 15
_SITE_SUFFIX = re.compile(r"\s+\|\s+[^|]{3,80}$|\s+[\u2013\u2014-]\s+[^|\u2013\u2014-]{3,80}$")


def strip_site_suffix(headline: str) -> str:
    """Drop trailing "| FactCrescendo | The leading fact-checking website..." / "- Vishvas News" chains.

    Every headline from one outlet ends the same way, which makes unrelated headlines look alike and
    flatters (or hides) a model; only the story text should be compared."""
    text = headline.strip()
    while True:
        shorter = _SITE_SUFFIX.sub("", text)
        if shorter == text or len(shorter) < MIN_CHARS:
            return text
        text = shorter


def retrieval_metrics(sims) -> dict | None:
    """Rank metrics for a square matrix where ``sims[i][j]`` = similarity of query i to passage j.

    The correct passage for query ``i`` is passage ``i``. ``None`` when there are fewer than 2 pairs."""
    matrix = np.asarray(sims, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1] or matrix.shape[0] < 2:
        return None
    n = matrix.shape[0]
    positive = np.diag(matrix)
    higher = (matrix > positive[:, None]).sum(axis=1)                    # passages scoring above the right one
    ties = (matrix == positive[:, None]).sum(axis=1) - 1                  # ...and equal to it (excluding itself)
    rank = higher + 1 + ties / 2.0                                        # ties share the middle rank
    below = (matrix < positive[:, None]).sum(axis=1) + ties / 2.0         # negatives beaten, ties count half
    return {
        "n": n,
        "recall@1": round(float((rank <= 1).mean()), 3),
        "recall@5": round(float((rank <= 5).mean()), 3),
        "mrr": round(float((1.0 / rank).mean()), 3),
        "auroc": round(float((below / (n - 1)).mean()), 3),
        "chance@1": round(1.0 / n, 3),
    }


def load_pairs(path: Path | str, languages=DEFAULT_LANGUAGES, per_language: int = 300, seed: int = 0) -> dict:
    """language -> [(claim, native_headline), ...] from FakeCovid; de-duplicated and capped, deterministic."""
    from rag.dataset_import import resolve_language

    try:
        csv.field_size_limit(2**31 - 1)
    except OverflowError:  # pragma: no cover
        csv.field_size_limit(10**7)
    wanted = set(languages)
    pairs: dict[str, list[tuple[str, str]]] = {lang: [] for lang in languages}
    seen: set[str] = set()
    with Path(path).open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            claim = re.sub(r"\s+", " ", row.get("title") or "").strip()
            headline = strip_site_suffix(re.sub(r"\s+", " ", row.get("source_title") or "").strip())
            if len(claim) < MIN_CHARS or len(headline) < MIN_CHARS or claim.lower() == headline.lower():
                continue
            language = resolve_language(row.get("lang") or "", headline)
            if language not in wanted or headline in seen:
                continue
            seen.add(headline)
            pairs[language].append((claim, headline))
    rng = random.Random(seed)
    for items in pairs.values():
        rng.shuffle(items)
        del items[per_language:]
    return pairs


def evaluate(encode, pairs: dict, *, query_prefix: str = "", passage_prefix: str = "") -> dict:
    """Run the retrieval test. ``encode(list[str]) -> 2-D array of L2-normalised vectors``."""
    results = {}
    for language, items in pairs.items():
        if len(items) < 2:
            results[language] = None
            continue
        queries = np.asarray(encode([query_prefix + claim for claim, _ in items]))
        passages = np.asarray(encode([passage_prefix + headline for _, headline in items]))
        results[language] = retrieval_metrics(queries @ passages.T)
    return results


def format_table(results: dict, model: str) -> str:
    lines = [f"model: {model}", f"{'lang':<5}{'n':>5}{'chance@1':>10}{'recall@1':>10}{'recall@5':>10}{'MRR':>7}{'AUROC':>8}"]
    for language, m in results.items():
        if m is None:
            lines.append(f"{language:<5}{'<2':>5}   (not enough pairs)")
        else:
            lines.append(f"{language:<5}{m['n']:>5}{m['chance@1']:>10.3f}{m['recall@1']:>10.3f}"
                         f"{m['recall@5']:>10.3f}{m['mrr']:>7.3f}{m['auroc']:>8.3f}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", nargs="?", default=None, help="sentence-transformers model id (default: the KB's model)")
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--languages", nargs="+", default=list(DEFAULT_LANGUAGES))
    parser.add_argument("--per-language", type=int, default=300)
    parser.add_argument("--query-prefix", default="", help='e.g. "query: " for e5 models')
    parser.add_argument("--passage-prefix", default="", help='e.g. "passage: " for e5 models')
    parser.add_argument("--output", default=None, help="also write the numbers to this JSON file")
    args = parser.parse_args()

    from sentence_transformers import SentenceTransformer

    from config.settings import EMBEDDING_MODEL

    name = args.model or EMBEDDING_MODEL
    if not Path(args.csv).exists():
        raise SystemExit(f"{args.csv} not found. Run: python scripts/fetch_datasets.py fakecovid")
    pairs = load_pairs(args.csv, args.languages, args.per_language)
    print(f"Loading {name} ...")
    model = SentenceTransformer(name)
    results = evaluate(
        lambda texts: model.encode(texts, show_progress_bar=False, normalize_embeddings=True),
        pairs, query_prefix=args.query_prefix, passage_prefix=args.passage_prefix,
    )
    print()
    print(format_table(results, name))
    print("\nRead recall@1 against chance@1. AUROC 0.5 means the model cannot tell the right headline from a wrong one.")
    if args.output:
        Path(args.output).write_text(json.dumps({"model": name, "results": results}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
