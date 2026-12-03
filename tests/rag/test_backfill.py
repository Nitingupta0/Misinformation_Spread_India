from __future__ import annotations

from pathlib import Path

import pytest

from rag.backfill import (
    BackfillSource,
    backfill_source,
    split_by_age,
    fetch_wp_page,
    load_checkpoint,
    save_checkpoint,
    strip_html,
    verdict_from_wp_categories,
)
from rag.ingester import FactCheckItem


class _FakeResp:
    def __init__(self, status: int, headers: dict | None = None, json_data=None) -> None:
        self.status = status
        self.headers = headers or {}
        self._json = json_data

    async def json(self):
        return self._json

    async def __aenter__(self) -> "_FakeResp":
        return self

    async def __aexit__(self, *exc) -> bool:
        return False


class _FakeSession:
    def __init__(self, resp: _FakeResp) -> None:
        self._resp = resp

    def get(self, url, timeout=None) -> _FakeResp:
        return self._resp


def _wp_source() -> BackfillSource:
    return BackfillSource(
        "test", "Test Source", "en", 0.9, 0,
        wp_api_url="https://example.com/wp-json/wp/v2/posts",
    )


def _wp_item(item_id: str) -> FactCheckItem:
    """A real item — production fetch_wp_page always returns FactCheckItems."""
    return FactCheckItem(
        id=item_id,
        title="A headline",
        content="Body text",
        url=f"https://example.com/{item_id}",
        source_key="test",
        source_name="Test Source",
        verdict="fake",
        language="en",
        rag_language_coverage="strong",
        credibility=0.9,
        tier=0,
        date="2026-01-01T00:00:00",
    )


def test_strip_html_removes_tags_and_unescapes() -> None:
    assert strip_html("<p>Hello <b>world</b></p>") == "Hello world"
    assert strip_html("A &amp; B") == "A & B"
    assert strip_html("  <div>x</div>  ") == "x"


def test_verdict_from_wp_categories_fake_signal() -> None:
    assert verdict_from_wp_categories(["Fact Check", "Fake"], "t", "c") == "fake"


def test_verdict_from_wp_categories_real_signal() -> None:
    assert verdict_from_wp_categories(["Verified", "True"], "t", "c") == "real"


def test_verdict_from_wp_categories_falls_back_to_extract_verdict(monkeypatch) -> None:
    monkeypatch.setattr("rag.backfill.extract_verdict", lambda title, content: "sentinel")
    assert verdict_from_wp_categories(["Politics"], "t", "c") == "sentinel"


def test_checkpoint_roundtrip(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("rag.backfill.CHECKPOINT_PATH", tmp_path / "ck.json")
    assert load_checkpoint() == {}
    save_checkpoint({"altnews_en": 4})
    assert load_checkpoint() == {"altnews_en": 4}


@pytest.mark.asyncio
async def test_fetch_wp_page_builds_items() -> None:
    post = {
        "title": {"rendered": "<b>A headline</b>"},
        "content": {"rendered": "<p>Body text</p>"},
        "link": "https://example.com/post",
        "date_gmt": "2022-01-01T00:00:00",
        "_embedded": {"wp:term": [[{"name": "Fact Check"}, {"name": "Fake"}]]},
    }
    resp = _FakeResp(200, {"X-WP-TotalPages": "3"}, [post])
    items, total_pages = await fetch_wp_page(_FakeSession(resp), _wp_source(), page=1)

    assert total_pages == 3
    assert len(items) == 1
    assert items[0].title == "A headline"
    assert items[0].content == "Body text"
    assert items[0].url == "https://example.com/post"
    assert items[0].verdict == "fake"
    assert items[0].language == "en"


@pytest.mark.asyncio
async def test_fetch_wp_page_400_returns_zero_total() -> None:
    items, total_pages = await fetch_wp_page(_FakeSession(_FakeResp(400)), _wp_source(), page=1)
    assert items == []
    assert total_pages == 0


@pytest.mark.asyncio
async def test_fetch_wp_page_error_returns_minus_one() -> None:
    items, total_pages = await fetch_wp_page(_FakeSession(_FakeResp(500)), _wp_source(), page=1)
    assert items == []
    assert total_pages == -1


@pytest.mark.asyncio
async def test_backfill_source_skips_completed_source() -> None:
    count = await backfill_source(
        None, None, None, _wp_source(), {"test": 99999}, max_pages=5, delay=0
    )
    assert count == 0


@pytest.mark.asyncio
async def test_backfill_source_wp_upserts_and_checkpoints(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("rag.backfill.CHECKPOINT_PATH", tmp_path / "ck.json")
    fetched_pages: list[int] = []

    async def fake_fetch_wp_page(session, src, page, per_page=100):
        fetched_pages.append(page)
        return ([_wp_item("first")], 1)  # one page, one item

    async def fake_upsert(qdrant, model, items):
        return len(items)

    monkeypatch.setattr("rag.backfill.fetch_wp_page", fake_fetch_wp_page)
    monkeypatch.setattr("rag.backfill.upsert_items", fake_upsert)

    checkpoint: dict = {}
    count = await backfill_source(
        None, None, None, _wp_source(), checkpoint, max_pages=5, delay=0
    )
    assert count == 1
    assert fetched_pages == [1]
    assert checkpoint["test"] == 1


@pytest.mark.asyncio
async def test_backfill_source_wp_stops_when_pagination_repeats(
    monkeypatch, tmp_path: Path
) -> None:
    """A page of entirely already-seen items means the API is not advancing.

    The WP branch has no consecutive-empty counter (unlike RSS), so without the
    guard the walk re-upserts the same page until max_pages runs out. This locks
    the behaviour added with the origin/main ingestion work.
    """
    monkeypatch.setattr("rag.backfill.CHECKPOINT_PATH", tmp_path / "ck.json")
    fetched_pages: list[int] = []
    repeated = _wp_item("repeat")

    async def fake_fetch_wp_page(session, src, page, per_page=100):
        fetched_pages.append(page)
        return ([repeated], 99)  # claims 99 pages but never advances

    async def fake_upsert(qdrant, model, items):
        return len(items)

    monkeypatch.setattr("rag.backfill.fetch_wp_page", fake_fetch_wp_page)
    monkeypatch.setattr("rag.backfill.upsert_items", fake_upsert)

    checkpoint: dict = {}
    count = await backfill_source(
        None, None, None, _wp_source(), checkpoint, max_pages=5, delay=0
    )
    assert count == 1
    assert fetched_pages == [1, 2]  # page 2 is entirely seen -> stop
    assert checkpoint["test"] == 1


@pytest.mark.asyncio
async def test_backfill_source_rss_stops_after_three_empty_pages(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("rag.backfill.CHECKPOINT_PATH", tmp_path / "ck.json")
    fetched_pages: list[int] = []

    async def fake_fetch_rss_page(session, src, page):
        fetched_pages.append(page)
        return []

    monkeypatch.setattr("rag.backfill.fetch_rss_page", fake_fetch_rss_page)

    src = BackfillSource("test", "Test", "en", 0.9, 0, rss_paged_url="https://x/feed?paged={}")
    count = await backfill_source(None, None, None, src, {}, max_pages=10, delay=0)
    assert count == 0
    assert fetched_pages == [1, 2, 3]


def _dated(item_id: str, days_ago: int | None) -> FactCheckItem:
    from datetime import datetime, timedelta, timezone

    item = _wp_item(item_id)
    item.date = "garbage" if days_ago is None else (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat()
    return item


def test_split_by_age_keeps_recent_and_unreadable_dates() -> None:
    items = [_dated("a", 3), _dated("b", 200), _dated("c", None)]
    kept, beyond = split_by_age(items, 30)
    assert [i.id for i in kept] == ["a", "c"] and not beyond


def test_split_by_age_flags_a_page_with_nothing_recent() -> None:
    kept, beyond = split_by_age([_dated("a", 200), _dated("b", 300)], 30)
    assert kept == [] and beyond


def test_split_by_age_without_a_cutoff_changes_nothing() -> None:
    items = [_dated("a", 900)]
    assert split_by_age(items, None) == (items, False)
    assert split_by_age([], 30) == ([], False)


@pytest.mark.asyncio
async def test_backfill_source_rss_stops_at_the_first_page_older_than_the_gap(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("rag.backfill.CHECKPOINT_PATH", tmp_path / "ck.json")
    pages = {1: [_dated("p1a", 2), _dated("p1b", 5)], 2: [_dated("p2a", 20), _dated("p2b", 200)],
             3: [_dated("p3a", 300)], 4: [_dated("p4a", 400)]}
    fetched: list[int] = []
    stored: list[str] = []

    async def fake_fetch_rss_page(session, src, page):
        fetched.append(page)
        return pages.get(page, [])

    async def fake_upsert(qdrant, model, items):
        stored.extend(i.id for i in items)
        return len(items)

    monkeypatch.setattr("rag.backfill.fetch_rss_page", fake_fetch_rss_page)
    monkeypatch.setattr("rag.backfill.upsert_items", fake_upsert)
    src = BackfillSource("test", "Test", "en", 0.9, 0, rss_paged_url="https://x/feed?paged={}")
    count = await backfill_source(None, None, None, src, {}, max_pages=50, delay=0, since_days=30)
    assert fetched == [1, 2, 3]                     # page 3 has nothing recent: stop, never ask for page 4
    assert stored == ["p1a", "p1b", "p2a"]          # the 200-day-old item on page 2 is not embedded
    assert count == 3
