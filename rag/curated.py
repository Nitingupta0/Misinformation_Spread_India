"""Fact-checks entered by hand, and fact-checks fetched from the Google Fact Check Tools API.

Both turn a *real, published* fact-check into a ``FactCheckItem``: the claim that was checked, the fact-checker's own
rating, its link and its publication date. Nothing here invents a verdict; a rating that cannot be mapped is skipped
and counted, never guessed, and an item without a link or a readable date is rejected.
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Optional

from nlp.language_detector import get_coverage
from rag.dataset_import import TITLE_LIMIT, _clean, _item_id, map_verdict, resolve_language, source_profile
from rag.evidence import to_iso
from rag.ingester import FactCheckItem, extract_topic_tags
from rag.provenance import CURATED_TAG, FACTCHECK_API_TAG

# Columns of the hand-entered file (CSV header, or keys of a JSON / JSON Lines record).
FIELDS = ("claim", "rating", "url", "source", "date", "headline", "language")
REQUIRED = ("claim", "rating", "url", "source", "date")


class Rejected(ValueError):
    """A record that cannot become a knowledge-base item; the message says why."""


def build_item(*, claim: str, rating: str, url: str, source: str, date: str, headline: str = "",
               language: str = "", tag: str) -> FactCheckItem:
    claim_text = _clean(claim, TITLE_LIMIT)
    link = (url or "").strip()
    if len(claim_text) < 10:
        raise Rejected("claim is missing or too short")
    if not link.startswith(("http://", "https://")):
        raise Rejected("url must start with http:// or https://")
    verdict = map_verdict(rating)
    if verdict is None:
        raise Rejected(f"rating {rating!r} is not a recognised verdict")
    iso = to_iso(date)
    if not iso:
        raise Rejected(f"date {date!r} could not be read (use e.g. 2026-12-01)")
    name = _clean(source, 80)
    if not name:
        raise Rejected("source is missing")
    key, display, credibility, tier = source_profile(name, default_tier=1, default_credibility=0.85)
    headline_text = _clean(headline, 300)
    lang = resolve_language(language, f"{claim_text} {headline_text}")
    return FactCheckItem(
        id=_item_id(key, link), title=claim_text, content=headline_text, url=link, source_key=key,
        source_name=display, verdict=verdict, language=lang, rag_language_coverage=get_coverage(lang),
        credibility=credibility, tier=tier, date=iso,
        topic_tags=extract_topic_tags(f"{claim_text} {headline_text}"), dataset=tag,
    )


# -------------------------------------------------------------------------------- hand-entered files
def read_records(path: Path | str) -> list[dict]:
    """Records from a .csv (header row), .json (a list) or .jsonl file."""
    file = Path(path)
    text = file.read_text(encoding="utf-8-sig")
    if file.suffix.lower() == ".csv":
        return list(csv.DictReader(text.splitlines()))
    if file.suffix.lower() == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    data = json.loads(text)
    if not isinstance(data, list):
        raise Rejected("a .json file must contain a list of records")
    return data


def load_curated(path: Path | str) -> tuple[list[FactCheckItem], list[str]]:
    """(items, problems). One problem line per rejected record, numbered like the file (header = row 1 in a CSV)."""
    items: list[FactCheckItem] = []
    problems: list[str] = []
    seen: set[str] = set()
    for number, record in enumerate(read_records(path), start=2):
        try:
            missing = [f for f in REQUIRED if not str(record.get(f) or "").strip()]
            if missing:
                raise Rejected("missing " + ", ".join(missing))
            item = build_item(tag=CURATED_TAG, **{f: str(record.get(f) or "") for f in FIELDS})
            if item.id in seen:
                raise Rejected("duplicate of an earlier row (same source and url)")
            seen.add(item.id)
            items.append(item)
        except Rejected as exc:
            problems.append(f"row {number}: {exc}")
    return items, problems


# -------------------------------------------------------------------------------- Google Fact Check Tools
def items_from_api_response(payload: dict, stats: Optional[Counter] = None) -> list[FactCheckItem]:
    """Items from one ``claims:search`` response (``claims[].claimReview[]``). Unmapped ratings are counted in ``stats``."""
    stats = stats if stats is not None else Counter()
    items: list[FactCheckItem] = []
    for claim in payload.get("claims") or []:
        for review in claim.get("claimReview") or []:
            publisher = review.get("publisher") or {}
            rating = str(review.get("textualRating") or "")
            try:
                items.append(build_item(
                    claim=claim.get("text") or "",
                    rating=rating,
                    url=review.get("url") or "",
                    source=publisher.get("name") or publisher.get("site") or "",
                    date=review.get("reviewDate") or claim.get("claimDate") or "",
                    headline=review.get("title") or "",
                    language=review.get("languageCode") or "",
                    tag=FACTCHECK_API_TAG,
                ))
            except Rejected as exc:
                reason = str(exc)
                stats["unmapped rating: " + rating.strip().lower()[:40] if reason.startswith("rating") else reason] += 1
    return items


def dedupe(items: Iterable[FactCheckItem]) -> list[FactCheckItem]:
    unique: dict[str, FactCheckItem] = {}
    for item in items:
        unique.setdefault(item.id, item)
    return list(unique.values())
