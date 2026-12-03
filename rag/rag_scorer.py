"""
RAG verdict scorer: turns knowledge-base matches into a content score.

Query flow (per system spec):
  1. Detect language → set rag_language_coverage
  2. Embed title + " " + content[:200]
  3. Qdrant search top_k=5 → max_similarity
     > 0.92            → use top verdict directly, no LLM, conf = sim × coverage_mult
     0.40 – 0.92       → Groq with top-3 context; Groq down/unset → similarity score
     < 0.40            → return None (heuristic takes over)
    0.40 – 0.92       → Groq arbitrates; without Groq the similarity fallback only acts at or above
                        RAG_FALLBACK_MIN_SIM (default 0.40 = unchanged), otherwise no RAG signal

India note: the coverage multiplier (strong 1.00 | partial 0.90 | weak 0.75 |
none 0.60) is the enforcement point of the weak-language honesty rule for RAG.
A high-similarity match in Tamil still gets penalized because Tamil fact-checker
coverage is weak. Qdrant or Groq failure anywhere → log warning, return None,
never crash.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import aiohttp

from config.settings import (
    COVERAGE_MULTIPLIER,
    GROQ_API_KEY,
    GROQ_MODEL,
    RAG_ENABLED,
    RAG_FALLBACK_MIN_SIM,
    RAG_LOW_SIM,
    RAG_STALE_AFTER_DAYS,
    language_floor,
)
from nlp.language_detector import annotate_language
from rag.embedder import embed_claim
from rag.evidence import is_direct, should_cite, trusted_date, usable_matches
from rag.groq_options import request_options
from rag.groq_throttle import parse_retry_after, throttle
from rag.knowledge_base import KBMatch, KnowledgeBase

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


@dataclass
class RAGVerdict:
    """Outcome of a RAG lookup for one claim."""
    verdict: str                 # FAKE | REAL | UNVERIFIED
    confidence: float            # already coverage-penalized
    fake_score: float            # contribution to content_score, in [0,1]
    max_similarity: float
    rag_language_coverage: str
    matched_source: Optional[str] = None
    matched_url: Optional[str] = None
    matched_title: Optional[str] = None
    matched_date: Optional[str] = None
    used_llm: bool = False
    direct: bool = False        # verdict taken straight from a near-exact / fresh very close match


SEARCH_TOP_K = 5   # candidates the scorer sees; rag.diagnostics mirrors this so explanations match reality


def _citation(top: KBMatch, verdict: str, used_llm: bool) -> dict:
    """matched_* fields for the RAGVerdict: empty when the match is too weak to be shown as evidence."""
    if not should_cite(top, verdict, used_llm=used_llm):
        return {}
    return {"matched_source": top.source, "matched_url": top.url, "matched_title": top.title,
            "matched_date": trusted_date(top) or None}


def _verdict_to_fake_score(verdict: str) -> float:
    """Map a fact-checker verdict string to a fake-score contribution."""
    v = verdict.lower()
    if v in ("fake", "false", "misleading", "fabricated"):
        return 0.9
    if v in ("real", "true", "verified", "correct"):
        return 0.1
    return 0.5   # unverified / unclear


class RAGScorer:
    def __init__(self, kb: Optional[KnowledgeBase] = None) -> None:
        self._kb = kb or KnowledgeBase()

    async def score(self, title: str, content: str = "") -> Optional[RAGVerdict]:
        """
        Score a claim against the fact-checker knowledge base.
        Returns None when RAG has no usable signal (heuristic takes over).
        Never raises.
        """
        if not RAG_ENABLED:
            return None

        # 1. Language + coverage
        language, coverage = annotate_language(f"{title} {content[:200]}")
        coverage_mult = COVERAGE_MULTIPLIER.get(coverage, 0.60)

        # Per-language retrieval floor (RAG_LANGUAGE_MIN_SIM). "off" means retrieval is not trustworthy in
        # this language (the embedding model was not trained on it), so skip the lookup entirely.
        floor = language_floor(language)
        if floor is not None and floor == float("inf"):
            logger.debug("RAG retrieval is switched off for language %r; no RAG signal", language)
            return None

        # 2. Embed
        vector = await embed_claim(title, content)
        if vector is None:
            logger.warning("RAG embedding unavailable; returning None")
            return None

        # 3. Search
        matches = await self._kb.search(vector, top_k=SEARCH_TOP_K)
        if not matches:
            return None

        # Old fact-checks that are only topically related are not evidence about this claim (see rag.evidence).
        matches = usable_matches(matches)
        if not matches:
            logger.debug("All retrieved fact-checks are older than %d days and not near-identical: no RAG signal",
                         RAG_STALE_AFTER_DAYS)
            return None

        top = max(matches, key=lambda m: m.similarity)
        max_sim = top.similarity

        # Band 3: too dissimilar → no signal (and below this language's configured floor, if any)
        if max_sim < RAG_LOW_SIM or (floor is not None and max_sim < floor):
            return None

        # Band 1: near-exact (or very close and fresh) → direct verdict, no LLM
        if is_direct(top):
            fake_score = _verdict_to_fake_score(top.verdict)
            verdict = "FAKE" if fake_score > 0.6 else ("REAL" if fake_score < 0.4 else "UNVERIFIED")
            return RAGVerdict(
                verdict=verdict,
                confidence=max_sim * coverage_mult,
                fake_score=fake_score,
                max_similarity=max_sim,
                rag_language_coverage=coverage,
                used_llm=False,
                direct=True,
                **_citation(top, verdict, False),
            )

        # Band 2: ambiguous similarity → try Groq with top-3 context
        top3 = sorted(matches, key=lambda m: m.similarity, reverse=True)[:3]
        llm_result = await self._ask_groq(title, content, top3)
        if llm_result is not None:
            verdict, llm_conf = llm_result
            fake_score = _verdict_to_fake_score(verdict)
            return RAGVerdict(
                verdict=verdict.upper(),
                confidence=llm_conf * coverage_mult,
                fake_score=fake_score,
                max_similarity=max_sim,
                rag_language_coverage=coverage,
                used_llm=True,
                **_citation(top, verdict.upper(), True),
            )

        # Groq unavailable → fall back to similarity-weighted verdict, but only for close matches.
        # Below RAG_FALLBACK_MIN_SIM a merely *related* fact-check is not evidence about this claim:
        # blending alone would copy its verdict for any similarity above 0.25 (see docs/data-expansion.md).
        if max_sim < RAG_FALLBACK_MIN_SIM:
            logger.debug("No LLM and best similarity %.2f < %.2f: no RAG signal", max_sim, RAG_FALLBACK_MIN_SIM)
            return None
        fake_score = _verdict_to_fake_score(top.verdict)
        # Blend toward uncertainty proportional to similarity
        blended = 0.5 + (fake_score - 0.5) * max_sim
        verdict = "FAKE" if blended > 0.6 else ("REAL" if blended < 0.4 else "UNVERIFIED")
        return RAGVerdict(
            verdict=verdict,
            confidence=max_sim * coverage_mult,
            fake_score=blended,
            max_similarity=max_sim,
            rag_language_coverage=coverage,
            used_llm=False,
            **_citation(top, verdict, False),
        )

    # ------------------------------------------------------------------
    # Groq LLM reasoning (optional — graceful skip when unset/unavailable)
    # ------------------------------------------------------------------

    async def _ask_groq(
        self, title: str, content: str, context: list[KBMatch]
    ) -> Optional[tuple[str, float]]:
        """
        Ask Groq to compare the claim against fact-checker context.
        Returns (verdict, confidence) or None if Groq is unset/unavailable.
        """
        if not GROQ_API_KEY:
            logger.debug("GROQ_API_KEY unset; skipping LLM step")
            return None

        paused = throttle.pause_remaining()
        if paused > 0:
            logger.debug("Groq paused for %.0fs after a rate limit; using the similarity fallback", paused)
            return None

        context_block = "\n\n".join(
            f"[{m.source}] (verdict={m.verdict}, similarity={m.similarity:.2f}, published={trusted_date(m)[:10] or 'unknown'}): "
            f"{m.title}\n{m.content[:300]}"
            for m in context
        )
        prompt = (
            "You are a fact-check assistant for Indian news. Decide whether the FACT-CHECKER CONTEXT below "
            "settles the CLAIM, and answer with strict JSON: "
            '{"verdict": "FAKE"|"REAL"|"UNVERIFIED", "confidence": 0.0-1.0}\n\n'
            f"Today's date is {datetime.now(timezone.utc).date().isoformat()}. "
            "A fact-check only counts if it is about the SAME specific claim or event as the CLAIM. "
            "A fact-check on the same general topic, about a different incident, or published long before the "
            "CLAIM's events is NOT evidence about it. If no fact-check addresses this exact claim, answer "
            '"UNVERIFIED" with low confidence. Never answer FAKE or REAL from a related-but-different fact-check.\n\n'
            f"CLAIM: {title}\n{content[:500]}\n\n"
            f"FACT-CHECKER CONTEXT:\n{context_block}"
        )

        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
            **request_options(GROQ_MODEL, default_max_tokens=100),
        }
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

        await throttle.wait_turn()
        try:
            async with aiohttp.ClientSession() as session, session.post(
                GROQ_API_URL, json=payload, headers=headers,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as resp:
                if resp.status == 429:
                    pause = throttle.note_rate_limited(parse_retry_after(getattr(resp, "headers", None)))
                    logger.warning(
                        "Groq rate limited (HTTP 429); pausing LLM calls for %.0fs and using the similarity "
                        "fallback meanwhile. Set GROQ_MAX_RPM to your plan's requests-per-minute to avoid this.",
                        pause,
                    )
                    return None
                if resp.status != 200:
                    logger.warning("Groq HTTP %d; falling back to similarity", resp.status)
                    return None
                data = await resp.json()
        except aiohttp.ClientError as exc:
            logger.warning("Groq network error (%s); falling back to similarity", exc)
            return None
        except Exception as exc:
            logger.warning("Groq unexpected error (%s); falling back to similarity", exc)
            return None

        choice = (data.get("choices") or [{}])[0] if isinstance(data, dict) else {}
        if not str((choice.get("message") or {}).get("content") or "").strip():
            logger.warning(
                "Groq returned no content (finish_reason=%s, model=%s). Reasoning models need a larger "
                "token budget: set GROQ_MAX_TOKENS (e.g. 1000) or pick a non-reasoning GROQ_MODEL; "
                "falling back to similarity",
                choice.get("finish_reason"), GROQ_MODEL,
            )
            return None

        try:
            text = data["choices"][0]["message"]["content"]
            # Extract the JSON object (model may wrap it in prose/fences)
            start, end = text.find("{"), text.rfind("}") + 1
            parsed = json.loads(text[start:end])
            verdict = str(parsed["verdict"]).upper()
            confidence = float(parsed["confidence"])
            if verdict not in ("FAKE", "REAL", "UNVERIFIED"):
                return None
            # The only log line that proves the LLM actually decided something (failures are logged above).
            logger.info("Groq arbitrated: verdict=%s confidence=%.2f model=%s", verdict, confidence, GROQ_MODEL)
            return verdict, max(0.0, min(confidence, 1.0))
        except Exception as exc:
            logger.warning("Could not parse Groq response (%s); falling back", exc)
            return None
