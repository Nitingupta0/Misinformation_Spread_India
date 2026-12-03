"""
Read-only explanation of how the knowledge base would score a claim.

Mirrors the band logic in ``rag.rag_scorer.RAGScorer.score`` so a surprising verdict can be traced to
the exact KB entries that caused it, and so the effect of bulk-imported data can be judged *without
deleting anything* (``without_imported`` re-runs the same decision with imported points ignored).
A test asserts this mirror agrees with the real scorer, so the two cannot drift apart silently.
"""

from __future__ import annotations

from dataclasses import dataclass

from config.settings import RAG_FALLBACK_MIN_SIM, RAG_HIGH_SIM, RAG_LOW_SIM, language_floor
from rag.evidence import is_direct, trusted_date, usable_matches
from rag.knowledge_base import KBMatch
from rag.rag_scorer import SEARCH_TOP_K, _verdict_to_fake_score


@dataclass(frozen=True)
class Decision:
    band: str                      # "none" | "high" | "ambiguous" | "no-match"
    verdict: str | None            # FAKE | REAL | UNVERIFIED | None (no RAG signal)
    fake_score: float | None
    top: KBMatch | None
    note: str


def decide(
    matches: list[KBMatch], *, llm_available: bool, fallback_min_sim: float | None = None,
    language: str | None = None, floor: float | None = None,
) -> Decision:
    """What the RAG scorer concludes from ``matches`` (best match decides the band).

    ``fallback_min_sim`` is the no-LLM gate (default: the configured ``RAG_FALLBACK_MIN_SIM``)."""
    gate = RAG_FALLBACK_MIN_SIM if fallback_min_sim is None else max(RAG_LOW_SIM, fallback_min_sim)
    lang_floor = floor if floor is not None else (language_floor(language) if language else None)
    if lang_floor == float("inf"):
        return Decision("none", None, None, None, f"retrieval is switched off for language '{language}' (RAG_LANGUAGE_MIN_SIM)")
    if not matches:
        return Decision("no-match", None, None, None, "no KB matches: the heuristic takes over")
    kept = usable_matches(matches)
    if not kept:
        oldest = max(matches, key=lambda m: m.similarity)
        return Decision("none", None, None, oldest,
                        "every retrieved fact-check is old and not near-identical to the claim, so none counts as evidence "
                        f"(best: similarity {oldest.similarity:.2f}, published {trusted_date(oldest)[:10] or 'unknown'})")
    matches = kept
    top = max(matches, key=lambda m: m.similarity)
    if top.similarity < RAG_LOW_SIM or (lang_floor is not None and top.similarity < lang_floor):
        limit = RAG_LOW_SIM if lang_floor is None else max(RAG_LOW_SIM, lang_floor)
        return Decision("none", None, None, top, f"best similarity {top.similarity:.2f} < {limit}: no RAG signal")

    if is_direct(top):
        score = _verdict_to_fake_score(top.verdict)
        verdict = "FAKE" if score > 0.6 else ("REAL" if score < 0.4 else "UNVERIFIED")
        return Decision("high", verdict, score, top, f"near-exact match (> {RAG_HIGH_SIM}) or a very close, fresh one: the matched verdict is used directly")

    if llm_available:
        return Decision("ambiguous", None, None, top,
                        "ambiguous band: the LLM arbitrates between the top 3 matches (its answer is not reproduced here)")

    if top.similarity < gate:
        return Decision("ambiguous", None, None, top,
                        f"ambiguous band, no LLM, and similarity {top.similarity:.2f} < fallback gate {gate:.2f}: "
                        "a merely related match is ignored, so no RAG signal")
    score = _verdict_to_fake_score(top.verdict)
    blended = 0.5 + (score - 0.5) * top.similarity
    verdict = "FAKE" if blended > 0.6 else ("REAL" if blended < 0.4 else "UNVERIFIED")
    return Decision(
        "ambiguous", verdict, blended, top,
        f"ambiguous band with no LLM: blends the top match's verdict ('{top.verdict}') toward uncertainty by similarity "
        f"({blended:.2f})",
    )


def without_imported(matches: list[KBMatch]) -> list[KBMatch]:
    """The same matches minus bulk-imported points (live-ingested items have no ``dataset``)."""
    return [m for m in matches if not m.dataset]


def explain(matches: list[KBMatch], *, llm_available: bool, fallback_min_sim: float | None = None) -> dict:
    """Decision with all points vs. with imported points ignored, plus whether they differ.

    The real scorer only ever sees the ``SEARCH_TOP_K`` nearest points, so that is all "with all points" uses;
    "ignoring imported" asks what the nearest ``SEARCH_TOP_K`` *live* points would have said."""
    def nearest(items: list[KBMatch]) -> list[KBMatch]:
        return sorted(items, key=lambda m: -m.similarity)[:SEARCH_TOP_K]

    with_all = decide(nearest(matches), llm_available=llm_available, fallback_min_sim=fallback_min_sim)
    without = decide(nearest(without_imported(matches)), llm_available=llm_available, fallback_min_sim=fallback_min_sim)
    return {
        "with_all_points": with_all,
        "ignoring_imported": without,
        "imported_changes_verdict": with_all.verdict != without.verdict,
        "imported_in_matches": sum(1 for m in matches if m.dataset),
    }
