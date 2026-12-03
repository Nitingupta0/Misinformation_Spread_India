"""
Fact-checker verdict ingester for the RAG knowledge base.
Scrapes AltNews, BOOM, Factly, Vishvas News, and PTI fact-check feeds and
upserts embedded documents into Qdrant. Runs on a schedule (every 6 hours)
so the knowledge base grows continuously before the rest of the system exists.

India coverage note: English/Hindi sources are strong (AltNews, BOOM, Vishvas,
Factly, PTI). Bengali partial (BOOM). Telugu partial (Factly). Tamil/Marathi/
Gujarati/Punjabi have no dedicated fact-checkers — items from those languages
are tagged rag_language_coverage=weak/none so the RAG scorer applies the
confidence penalty at query time.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import aiohttp
import feedparser

from config.settings import GROQ_API_KEY, GROQ_MODEL
from rag.evidence import to_iso
from rag.groq_options import request_options
from rag.groq_throttle import parse_retry_after, throttle

# Heavy ML/vector-store deps stay out of module scope: this module also holds pure
# helpers (verdict/topic extraction) that must import without a torch install, so
# any caller that actually needs embeddings pays the import cost at call time.
if TYPE_CHECKING:
    from qdrant_client import AsyncQdrantClient
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

COLLECTION_NAME = "indian_fakenews_kb"
EMBEDDING_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
VECTOR_SIZE = 384

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Language → coverage tier (drives confidence multiplier in rag_scorer.py)
LANG_COVERAGE: dict[str, str] = {
    "en": "strong",
    "hi": "strong",
    "te": "partial",   # Factly covers Telugu somewhat
    "bn": "partial",   # BOOM covers Bengali partially
    "ta": "partial",   # Fact Crescendo covers Tamil
    "mr": "weak",
    "gu": "partial",   # Fact Crescendo covers Gujarati
    "pa": "weak",
    "hi-Latn": "strong",   # Hinglish → Hindi pipeline
}


# ---------------------------------------------------------------------------
# Fact-checker feed registry
# ---------------------------------------------------------------------------

@dataclass
class FeedSource:
    key: str
    name: str
    url: str
    language: str       # primary language of this feed
    credibility: float
    tier: int


FACT_CHECKER_FEEDS: list[FeedSource] = [
    FeedSource("altnews_en",    "AltNews",         "https://www.altnews.in/feed/",                             "en", 0.97, 0),
    FeedSource("altnews_hi",    "AltNews Hindi",   "https://www.altnews.in/hindi/feed/",                       "hi", 0.97, 0),
    FeedSource("boom_en",       "BOOM Live",       "https://www.boomlive.in/fact-check/feed",        "en", 0.96, 0),
    FeedSource("boom_bn",       "BOOM Bengali",    "https://bangla.boomlive.in/feed",                          "bn", 0.96, 0),
    FeedSource("factly_en",     "Factly",          "https://factly.in/category/fake-news/feed/",               "en", 0.95, 0),
    FeedSource("factly_te",     "Factly Telugu",   "https://factly.in/category/telugu/feed/",                 "te", 0.95, 0),
    FeedSource("vishvas_hi",    "Vishvas News",    "https://www.vishvasnews.com/feed/",                        "hi", 0.93, 0),
    FeedSource("vishvas_en",    "Vishvas News EN", "https://www.vishvasnews.com/english/feed/",                "en", 0.93, 0),
    FeedSource("newschecker_en", "Newschecker",       "https://newschecker.in/feed/",                          "en", 0.93, 0),
    FeedSource("newschecker_hi", "Newschecker Hindi", "https://newschecker.in/hi/feed/",                       "hi", 0.93, 0),
    FeedSource("factcrescendo_en", "Fact Crescendo",         "https://english.factcrescendo.com/feed/",        "en", 0.94, 0),
    FeedSource("factcrescendo_ta", "Fact Crescendo Tamil",   "https://tamil.factcrescendo.com/feed/",          "ta", 0.94, 0),
    FeedSource("factcrescendo_mr", "Fact Crescendo Marathi", "https://marathi.factcrescendo.com/feed/",        "mr", 0.94, 0),
    FeedSource("factcrescendo_gu", "Fact Crescendo Gujarati","https://gujarati.factcrescendo.com/feed/",       "gu", 0.94, 0),
]


# ---------------------------------------------------------------------------
# Data model for a single ingested item
# ---------------------------------------------------------------------------

@dataclass
class FactCheckItem:
    id: str
    title: str
    content: str
    url: str
    source_key: str
    source_name: str
    verdict: str            # "fake" | "real" | "misleading" | "unverified"
    language: str
    rag_language_coverage: str
    credibility: float
    tier: int
    date: str               # ISO 8601
    topic_tags: list[str] = field(default_factory=list)
    ingested_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    dataset: str = ""       # provenance for bulk-imported items, e.g. "fakecovid (CC0-1.0)"; "" for live feeds


# --- Heuristic verdict from a fact-check's own headline/summary (used only when the source gives no rating) ---
# Fact-checkers publish mostly debunks, and their articles are full of the words "real", "true" and "truth"
# ("the real owner", "जानें सच") that say nothing about the verdict. So the HEADLINE decides, "real" needs an
# explicit affirmative phrase, and any negation flips it ("Is Not Real" is a debunk).
_NEG = r"(?:not|never|no|isn't|aren't|wasn't|weren't|doesn't|don't|didn't|n't)"
_REALISH = r"(?:real|true|genuine|authentic|correct|accurate|legit|legitimate)"
_NEGATED_REAL = re.compile(rf"\b{_NEG}\s+(?:\w+\s+){{0,2}}{_REALISH}\b|\bno\s+truth\b|\bfalse\s+claim\b")
_TITLE_FAKE = (
    re.compile(r"\b(?:false|fake|fakes|hoax|fabricated|misinformation|misleading|baseless|bogus|scam|fraud|morphed|photoshopped)\b"),
    re.compile(r"\b(?:ai[-\s]?generated|digitally\s+(?:altered|edited)|doctored|deepfake|face[-\s]?swap)\b"),
    re.compile(r"\b(?:old|unrelated|unconnected)\s+(?:video|photo|image|clip|picture)s?\b"),
    re.compile(r"^\s*no[,:]"),                                                 # "No, the video does not show ..."
    re.compile(r"\b(?:does|do|did|is|are|was|were|has|have)\s*n[o']?t\s+(?:show|depict|feature|belong|relate|mention|say|claim)"),
    re.compile(r"झूठ|फर्जी|फ़र्ज़ी|भ्रामक|गलत|अफवाह|असंबंधित|पुराना\s+(?:वीडियो|फोटो|तस्वीर)"),
)
_BODY_FAKE = (
    re.compile(r"\b(?:false|fake|hoax|fabricated|misinformation|misleading)\b"),
    re.compile(r"झूठ|फर्जी|भ्रामक|गलत"),
)
_TITLE_REAL = (
    re.compile(r"\bfact\s*check\s*[:\-]\s*(?:true|real|correct|verified)\b"),
    re.compile(rf"\b(?:is|are|was|were)\s+{_REALISH}\b"),
    re.compile(r"\b(?:verified|confirmed)\b"),
    re.compile(r"की\s+पुष्टि|सही\s+है|सत्य\s+है"),
)
_NEGATED_FAKE_PATTERN = re.compile(
    r"\b(?:not|never|no)\s+(?:an?\s+)?(?:false|fake|misinformation|hoax|fabricated)\b"
)


def _normalize_verdict_text(title: str, summary: str) -> str:
    text = unicodedata.normalize("NFKC", f"{title} {summary}").casefold()
    return re.sub(r"<[^>]+>", " ", text)


def _norm(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", unicodedata.normalize("NFKC", text or "").casefold().replace("\u2019", "'"))


def _extract_explicit_verdict(title: str, summary: str) -> str | None:
    """"fake" / "real" when the headline (or, for debunk cues only, the summary) states a rating, else None."""
    head, body = _norm(title), _norm(summary)
    if _NEGATED_FAKE_PATTERN.search(head):
        return "real"                                   # "not false", "no hoax"
    if _NEGATED_REAL.search(head) or any(p.search(head) for p in _TITLE_FAKE):
        return "fake"
    if any(p.search(head) for p in _TITLE_REAL):
        return "real"
    if _NEGATED_REAL.search(body) or any(p.search(body) for p in _BODY_FAKE):
        return "fake"
    return None


def extract_verdict(title: str, summary: str) -> str:
    return _extract_explicit_verdict(title, summary) or "misleading"


async def _ask_groq_verdict(title: str, summary: str) -> str | None:
    if not GROQ_API_KEY or throttle.pause_remaining() > 0:
        return None
    prompt = (
        "Classify the fact-check verdict for this Indian news item. "
        "Return strict JSON with verdict set to FAKE, REAL, or UNVERIFIED.\n\n"
        f"TITLE: {title}\nSUMMARY: {summary[:1000]}"
    )
    payload = {
        "model": GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        **request_options(GROQ_MODEL, default_max_tokens=40),
    }
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    await throttle.wait_turn()
    try:
        async with aiohttp.ClientSession() as session, session.post(
            GROQ_API_URL,
            json=payload,
            headers=headers,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as response:
            if response.status == 429:
                throttle.note_rate_limited(parse_retry_after(getattr(response, "headers", None)))
                return None
            if response.status != 200:
                return None
            data = await response.json()
        text = data["choices"][0]["message"]["content"]
        start, end = text.find("{"), text.rfind("}") + 1
        parsed = json.loads(text[start:end])
        verdict = str(parsed["verdict"]).strip().lower()
    except (aiohttp.ClientError, KeyError, TypeError, ValueError, json.JSONDecodeError):
        return None
    return verdict if verdict in {"fake", "real", "unverified"} else None


async def extract_verdict_with_groq(title: str, summary: str) -> str:
    explicit = _extract_explicit_verdict(title, summary)
    if explicit is not None:
        return explicit
    return await _ask_groq_verdict(title, summary) or "misleading"


def extract_topic_tags(text: str) -> list[str]:
    """Cheap keyword scan; replaced by MuRIL classifier in Phase 6."""
    from config.settings import HIGH_RISK_TOPICS   # imported lazily to avoid circular import at day-one
    tags = []
    lower = text.lower()
    for topic, keywords in HIGH_RISK_TOPICS.items():
        if any(kw.lower() in lower for kw in keywords):
            tags.append(topic)
    return tags


def _item_id(source_key: str, url: str) -> str:
    return hashlib.sha256(f"{source_key}:{url}".encode()).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Feed fetcher
# ---------------------------------------------------------------------------

async def fetch_feed(session: aiohttp.ClientSession, feed: FeedSource) -> list[FactCheckItem]:
    """Fetch one RSS/Atom feed and parse entries into FactCheckItems."""
    items: list[FactCheckItem] = []
    try:
        async with session.get(feed.url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
            if resp.status != 200:
                logger.warning("Feed %s returned HTTP %d", feed.key, resp.status)
                return items
            raw = await resp.text()
    except aiohttp.ClientError as exc:
        logger.warning("Network error fetching %s: %s", feed.key, exc)
        return items
    except Exception as exc:
        logger.error("Unexpected error fetching %s: %s", feed.key, exc)
        return items

    try:
        parsed = feedparser.parse(raw)
    except Exception as exc:
        logger.warning("feedparser error for %s: %s", feed.key, exc)
        return items

    coverage = LANG_COVERAGE.get(feed.language, "none")

    for entry in parsed.entries[:50]:  # cap per run to avoid bulk re-ingestion
        title = getattr(entry, "title", "").strip()
        summary = getattr(entry, "summary", "").strip()
        url = getattr(entry, "link", "").strip()
        pub_date = to_iso(getattr(entry, "published", ""), default=datetime.now(timezone.utc).isoformat())

        if not title or not url:
            continue

        content = summary or title
        verdict = await extract_verdict_with_groq(title, summary)

        # Lazy import of HIGH_RISK_TOPICS; skip tagging if config not yet built
        try:
            tags = extract_topic_tags(title + " " + content)
        except Exception:
            tags = []

        items.append(FactCheckItem(
            id=_item_id(feed.key, url),
            title=title,
            content=content,
            url=url,
            source_key=feed.key,
            source_name=feed.name,
            verdict=verdict,
            language=feed.language,
            rag_language_coverage=coverage,
            credibility=feed.credibility,
            tier=feed.tier,
            date=pub_date,
            topic_tags=tags,
        ))

    logger.info("Fetched %d items from %s", len(items), feed.key)
    return items


# ---------------------------------------------------------------------------
# Qdrant upsert
# ---------------------------------------------------------------------------

async def ensure_collection(client: "AsyncQdrantClient") -> None:
    """Create Qdrant collection if it does not exist."""
    from qdrant_client.http.models import Distance, VectorParams

    try:
        collections = await client.get_collections()
        names = [c.name for c in collections.collections]
        if COLLECTION_NAME not in names:
            await client.create_collection(
                collection_name=COLLECTION_NAME,
                vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
            )
            logger.info("Created Qdrant collection '%s'", COLLECTION_NAME)
    except Exception as exc:
        logger.error("Could not ensure Qdrant collection: %s", exc)
        raise


async def upsert_items(
    client: "AsyncQdrantClient",
    model: "SentenceTransformer",
    items: list[FactCheckItem],
) -> int:
    """Embed and upsert items into Qdrant. Returns count successfully upserted."""
    if not items:
        return 0

    from qdrant_client.http.models import PointStruct, UpdateStatus

    texts = [f"{it.title} {it.content[:200]}" for it in items]
    try:
        vectors = model.encode(texts, show_progress_bar=False)
        vectors = [v.tolist() for v in vectors]
    except Exception as exc:
        logger.error("Embedding failed: %s", exc)
        return 0

    def _payload(it: FactCheckItem) -> dict:
        payload = {
            "title": it.title,
            "content": it.content,
            "source": it.source_key,
            "source_name": it.source_name,
            "verdict": it.verdict,
            "url": it.url,
            "date": it.date,
            "language": it.language,
            "rag_language_coverage": it.rag_language_coverage,
            "topic_tags": it.topic_tags,
            "credibility": it.credibility,
            "tier": it.tier,
            "ingested_at": it.ingested_at,
        }
        if it.dataset:
            payload["dataset"] = it.dataset
        return payload

    points = [
        PointStruct(
            id=int(it.id, 16) % (2**63),   # Qdrant needs uint64
            vector=vec,
            payload=_payload(it),
        )
        for it, vec in zip(items, vectors, strict=False)
    ]

    try:
        result = await client.upsert(collection_name=COLLECTION_NAME, points=points)
        if result.status == UpdateStatus.COMPLETED:
            logger.info("Upserted %d points into Qdrant", len(points))
            return len(points)
        logger.warning("Qdrant upsert status: %s", result.status)
        return 0
    except Exception as exc:
        logger.error("Qdrant upsert failed: %s", exc)
        return 0


# ---------------------------------------------------------------------------
# Main ingestion run
# ---------------------------------------------------------------------------

async def run_ingestion() -> None:
    """One full ingestion pass across all registered fact-checker feeds."""
    logger.info("Starting fact-checker ingestion run at %s", datetime.now(timezone.utc).isoformat())

    # Load embedding model once
    try:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(EMBEDDING_MODEL)
    except Exception as exc:
        logger.error("Could not load embedding model: %s", exc)
        return

    # Connect to Qdrant
    try:
        from qdrant_client import AsyncQdrantClient

        qdrant = AsyncQdrantClient(url=QDRANT_URL)
        await ensure_collection(qdrant)
    except Exception as exc:
        logger.error("Qdrant unavailable, skipping ingestion: %s", exc)
        return

    # Fetch all feeds concurrently. Browser-like User-Agent: several Indian
    # fact-checker sites (BOOM) 403 the default aiohttp UA.
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
        )
    }
    connector = aiohttp.TCPConnector(limit=10)
    async with aiohttp.ClientSession(connector=connector, headers=headers) as session:
        tasks = [fetch_feed(session, feed) for feed in FACT_CHECKER_FEEDS]
        results = await asyncio.gather(*tasks, return_exceptions=True)

    all_items: list[FactCheckItem] = []
    for r in results:
        if isinstance(r, list):
            all_items.extend(r)
        else:
            logger.warning("Feed fetch raised exception: %s", r)

    logger.info("Total items fetched: %d", len(all_items))

    total_upserted = await upsert_items(qdrant, model, all_items)
    logger.info("Ingestion run complete. Upserted: %d", total_upserted)

    await qdrant.close()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='{"time":"%(asctime)s","level":"%(levelname)s","msg":%(message)s}',
    )
    asyncio.run(run_ingestion())
