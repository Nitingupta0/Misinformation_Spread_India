"""
Bulk import of public fact-check corpora into the RAG knowledge base.

Turns published, labelled fact-check datasets into the same ``FactCheckItem`` records the
RSS ingester produces, so they are embedded, stored and searched exactly like live items
(``rag.ingester.upsert_items`` is reused, so the Qdrant schema cannot drift).

Sources
-------
``fakecovid``  FakeCovid (Shahi & Nandini, 2020): 7,623 fact-checked claims from 92 IFCN
               fact-checkers in 40 languages, each with the claim, a rating and the article
               link. Licence **CC0-1.0**. COVID-era claims only. https://github.com/Gautamshahi/FakeCovid
``hindi``      Hindi Fake News Detection Dataset (Bonagiri et al., 2021), **MIT**: only the
               ``fake.xlsx`` articles — fact-check pieces whose headline states the claim is false.

What is deliberately NOT imported
---------------------------------
* The Hindi dataset's ``authentic.xlsx``: ordinary news articles are not fact-checks. Filing
  thousands of headlines as verdict "real" would let any *negated* claim match a "real" headline
  and inherit its label.
* Ratings that are not verdicts (explanatory pieces, "news", satire labels, organisation
  "doesn't apply rating"): they are counted and reported as skipped.

Only the standard library is needed to read FakeCovid (CSV); the Hindi xlsx needs ``openpyxl``.
"""

from __future__ import annotations

import csv
import hashlib
import re
from collections import Counter
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from config.sources import SOURCE_REGISTRY
from nlp.language_detector import detect_language, get_coverage
from rag.ingester import FactCheckItem, extract_topic_tags

# Values written to the payload's ``dataset`` field: how imported points are told apart (and removed).
FAKECOVID_TAG = "fakecovid (CC0-1.0)"
HINDI_TAG = "hindi-fake-news (MIT)"
IMPORT_DATASETS = (FAKECOVID_TAG, HINDI_TAG)

CONTENT_LIMIT = 1500
TITLE_LIMIT = 300

# Languages the script-based detector cannot recognise (it answers "en"); trust the dataset for these.
DATASET_TRUSTED_INDIC = frozenset({"ml", "ur", "kn", "ne", "or", "as"})
INDIC = frozenset({"hi", "bn", "ta", "te", "mr", "gu", "pa", "ml", "ur", "kn", "ne", "or", "as"})

# --------------------------------------------------------------------------- verdicts
_FAKE = {
    "false", "fake", "fake news", "not true", "mostly false", "pants on fire", "scam", "misleading/false",
    "false and misleading", "misinformation / conspiracy theory", "hoax", "fabricated",
}
_MISLEADING = {
    "misleading", "partly false", "partially false", "mixture", "mixed", "miscaptioned", "misattributed",
    "half true", "half truth", "partly true", "partially true", "partially correct", "true but",
    "two pinocchios", "missing context", "out of context",
}
_UNVERIFIED = {"no evidence", "unproven", "unverified", "suspicions", "unlikely", "in dispute"}
_REAL = {"true", "mostly true", "correct", "correct attribution", "accurate"}
_NOT_A_VERDICT = {
    "explanatory", "news", "(org. doesn't apply rating)", "collections", "labeled satire", "satire", "",
}


def map_verdict(raw: Optional[str]) -> Optional[str]:
    """Normalise a fact-checker's rating to ``fake`` | ``misleading`` | ``unverified`` | ``real``.

    Returns ``None`` for ratings that are not truth verdicts (explainers, news, satire) and for
    anything unrecognised — an unknown rating is skipped, never guessed.
    """
    value = re.sub(r"\s+", " ", (raw or "").strip().lower())
    if value in _FAKE:
        return "fake"
    if value in _MISLEADING:
        return "misleading"
    if value in _UNVERIFIED:
        return "unverified"
    if value in _REAL:
        return "real"
    return None


# ----------------------------------------------------------------------------- sources
_REGISTERED_ORGS = {  # slug token -> registry key (for credibility/tier)
    "factcrescendo": "factcrescendo_en",
    "factly": "factly_en",
    "boom": "boom_en",
    "vishvas": "vishvas_en",
    "newschecker": "newschecker_en",
}
_CANONICAL_NAMES = {  # one display name per organisation, whatever the dataset calls it
    "factcrescendo": "FactCrescendo",
    "factly": "Factly",
    "boom": "BOOM",
    "vishvas": "Vishvas News",
    "newschecker": "Newschecker",
}


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", name.lower())


def source_profile(name: str, *, default_tier: int, default_credibility: float) -> tuple[str, str, float, int]:
    """(source_key, display_name, credibility, tier) for a fact-checking organisation.

    Organisations already in the source registry reuse its credibility/tier; others get the
    caller's defaults. The key is namespaced (``fc:``) so imported items never collide with
    registry feed keys.
    """
    display = re.sub(r"\s+", " ", name.strip()) or "unknown"
    slug = _slug(display)
    for token, registry_key in _REGISTERED_ORGS.items():
        if token in slug and registry_key in SOURCE_REGISTRY:
            cfg = SOURCE_REGISTRY[registry_key]
            return f"fc:{token}", _CANONICAL_NAMES[token], cfg.credibility, cfg.tier
    return f"fc:{slug or 'unknown'}", display, default_credibility, default_tier


# ---------------------------------------------------------------------------- language
def resolve_language(dataset_lang: str, text: str) -> str:
    """Combine script evidence with the dataset's own label.

    The dataset label is unreliable for some rows (Indian-English articles tagged ``tl``) and the
    script detector is blind to Malayalam/Urdu. So: a detected non-English language wins; if the
    detector says English but the dataset names an Indic language it cannot see, trust the dataset;
    otherwise English.
    """
    detected = detect_language(text) if text.strip() else "en"
    if detected != "en":
        return detected
    code = (dataset_lang or "").strip().lower()
    if code in DATASET_TRUSTED_INDIC:
        return code
    return "en" if code in {"", "en", "tl"} else code


# ------------------------------------------------------------------------------ helpers
def _item_id(source_key: str, url: str) -> str:
    return hashlib.sha256(f"{source_key}:{url}".encode()).hexdigest()[:16]


def _iso_date(value: str) -> str:
    """ISO date, or ``""`` when unknown. Never "now": a missing date must not make an old fact-check look fresh."""
    text = (value or "").strip().replace("/", "-")
    try:
        return datetime.fromisoformat(text).replace(tzinfo=timezone.utc).isoformat()
    except ValueError:
        return ""


def _clean(text: Optional[str], limit: int) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\\n", " ")).strip()[:limit]


class ImportStats:
    """What an import read, kept and skipped (and why) — printed so nothing is silently dropped."""

    def __init__(self) -> None:
        self.read = 0
        self.skipped: Counter[str] = Counter()

    def skip(self, reason: str) -> None:
        self.skipped[reason] += 1

    def as_dict(self) -> dict:
        return {"read": self.read, "skipped": dict(self.skipped)}


# ----------------------------------------------------------------------------- FakeCovid
def _in_scope(row: dict, scope: str) -> bool:
    if scope == "all":
        return True
    in_india = "india" in f"{row.get('country', '')} {row.get('country1', '')}".lower()
    if scope == "india":
        return in_india
    # "indic": India or any Indian-language article
    return in_india or (row.get("lang") or "").strip().lower() in INDIC


def load_fakecovid(path: Path | str, *, scope: str = "india", stats: Optional[ImportStats] = None) -> Iterator[FactCheckItem]:
    """Yield KB items from the FakeCovid CSV. ``scope``: ``india`` (default) | ``indic`` | ``all``."""
    if scope not in {"india", "indic", "all"}:
        raise ValueError("scope must be 'india', 'indic' or 'all'")
    stats = stats if stats is not None else ImportStats()
    try:
        csv.field_size_limit(2**31 - 1)  # article bodies are long
    except OverflowError:  # pragma: no cover - 32-bit platforms
        csv.field_size_limit(10**7)

    seen: set[str] = set()
    with Path(path).open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            stats.read += 1
            if not _in_scope(row, scope):
                stats.skip("out of scope")
                continue
            verdict = map_verdict(row.get("class"))
            if verdict is None:
                stats.skip("rating is not a verdict")
                continue
            url = (row.get("article_source") or row.get("ref_url") or "").strip()
            claim = _clean(row.get("title"), TITLE_LIMIT)
            if not url or not claim:
                stats.skip("missing claim or link")
                continue

            key, name, credibility, tier = source_profile(
                row.get("verifiedby") or "", default_tier=1, default_credibility=0.8
            )
            item_id = _item_id(key, url)
            if item_id in seen:
                stats.skip("duplicate")
                continue
            seen.add(item_id)

            headline = _clean(row.get("source_title"), 300)
            language = resolve_language(row.get("lang") or "", f"{headline} {_clean(row.get('content_text'), 300)}")
            yield FactCheckItem(
                id=item_id,
                title=claim,
                content=headline[:CONTENT_LIMIT],
                url=url,
                source_key=key,
                source_name=name,
                verdict=verdict,
                language=language,
                rag_language_coverage=get_coverage(language),
                credibility=credibility,
                tier=tier,
                date=_iso_date(row.get("published_date") or ""),
                topic_tags=extract_topic_tags(f"{claim} {headline}"),
                dataset=FAKECOVID_TAG,
            )


# ------------------------------------------------------------------------ Hindi dataset
_HINDI_OUTLETS = {  # domain -> display name (registered fact-checkers resolve through source_profile)
    "boomlive.in": "BOOM",
    "vishvasnews.com": "Vishvas News",
    "aajtak.in": "Aaj Tak Fact Check",
    "asianetnews.com": "Asianet News Fact Check",
    "oneindia.com": "OneIndia Fact Check",
    "amarujala.com": "Amar Ujala Fact Check",
    "livehindustan.com": "Live Hindustan Fact Check",
    "india.com": "India.com Fact Check",
}


def _domain(url: str) -> str:
    host = re.sub(r"^https?://", "", url.strip().lower()).split("/", 1)[0].removeprefix("www.")
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def hindi_row_to_item(row: dict, stats: Optional[ImportStats] = None) -> Optional[FactCheckItem]:
    """One ``fake.xlsx`` row -> KB item (verdict ``fake``), or ``None`` if unusable."""
    stats = stats if stats is not None else ImportStats()
    url = str(row.get("URL") or "").strip()
    title = _clean(str(row.get("Title") or ""), TITLE_LIMIT)
    if not url.startswith("http") or not title or title.lower() == "nan":
        stats.skip("missing claim or link")
        return None
    outlet = _HINDI_OUTLETS.get(_domain(url))
    if outlet is None:
        stats.skip("outlet not recognised as a fact-check source")
        return None
    key, name, credibility, tier = source_profile(outlet, default_tier=2, default_credibility=0.6)
    summary = _clean(str(row.get("Summary") or ""), CONTENT_LIMIT)
    return FactCheckItem(
        id=_item_id(key, url),
        title=title,
        content=summary,
        url=url,
        source_key=key,
        source_name=name,
        verdict="fake",
        language="hi",
        rag_language_coverage=get_coverage("hi"),
        credibility=credibility,
        tier=tier,
        date=_iso_date(str(row.get("dates") or "")[:19]),
        topic_tags=extract_topic_tags(f"{title} {summary[:200]}"),
        dataset=HINDI_TAG,
    )


def load_hindi(directory: Path | str, *, stats: Optional[ImportStats] = None) -> Iterator[FactCheckItem]:
    """Yield KB items from the Hindi dataset's ``fake.xlsx`` (needs openpyxl)."""
    from openpyxl import load_workbook  # research-only dependency (requirements-research.txt)

    stats = stats if stats is not None else ImportStats()
    workbook = load_workbook(Path(directory) / "fake.xlsx", read_only=True, data_only=True)
    sheet = workbook.active
    rows = sheet.iter_rows(values_only=True)
    header = [str(c) if c is not None else "" for c in next(rows)]
    seen: set[str] = set()
    for values in rows:
        stats.read += 1
        item = hindi_row_to_item(dict(zip(header, values, strict=False)), stats)
        if item is None:
            continue
        if item.id in seen:
            stats.skip("duplicate")
            continue
        seen.add(item.id)
        yield item
    workbook.close()


# ------------------------------------------------------------------------------ summary
def summarize(items: list[FactCheckItem]) -> dict:
    """Counts used for the dry-run report and the docs."""
    def count(attr: str) -> dict:
        return dict(Counter(getattr(i, attr) for i in items).most_common())

    return {
        "items": len(items),
        "by_dataset": count("dataset"),
        "by_verdict": count("verdict"),
        "by_language": count("language"),
        "by_source": dict(Counter(i.source_name for i in items).most_common(15)),
        "by_tier": {str(k): v for k, v in Counter(i.tier for i in items).items()},
        "indic_language_items": sum(1 for i in items if i.language in INDIC or i.language == "hi-Latn"),
    }


def dedupe(items: list[FactCheckItem]) -> list[FactCheckItem]:
    """Keep the first item per id (ids hash source + url, so the same article is stored once)."""
    unique: dict[str, FactCheckItem] = {}
    for item in items:
        unique.setdefault(item.id, item)
    return list(unique.values())


async def upsert_in_batches(client, model, items: list[FactCheckItem], *, batch_size: int = 128, progress=None) -> int:
    """Embed and upsert ``items`` in batches through the production ingester path.

    Reuses ``rag.ingester.ensure_collection`` / ``upsert_items`` so imported points have exactly the
    schema, id scheme (idempotent: re-running overwrites rather than duplicates) and embedding text
    (``title + content[:200]``) of live-ingested ones. Returns the number of points written.
    """
    from rag.ingester import ensure_collection, upsert_items

    await ensure_collection(client)
    written = 0
    for start in range(0, len(items), batch_size):
        chunk = items[start : start + batch_size]
        written += await upsert_items(client, model, chunk)
        if progress:
            progress(min(start + batch_size, len(items)), len(items), written)
    return written


__all__ = [
    "FAKECOVID_TAG", "HINDI_TAG", "IMPORT_DATASETS", "ImportStats", "dedupe", "hindi_row_to_item", "load_fakecovid", "load_hindi", "map_verdict",
    "resolve_language", "source_profile", "summarize", "upsert_in_batches",
]
