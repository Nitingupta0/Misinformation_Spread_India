"""scripts/refresh_kb.py: the freshness report that shows whether the live feeds are working."""
from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def script():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("refresh_kb_cli", ROOT / "scripts" / "refresh_kb.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    return module


def p(days_ago, source="BOOM", dataset=""):
    payload = {"date": (NOW - timedelta(days=days_ago)).isoformat(), "source_name": source}
    if dataset:
        payload["dataset"] = dataset
    return payload


def test_imports_do_not_hide_a_dead_feed(script):
    """A KB full of 2020 imports and nothing live must read as stale, not fresh."""
    summary = script.summarize_freshness([p(1, dataset="fakecovid (CC0-1.0)"), p(40), p(200, "Factly")], NOW)
    assert summary["live_points"] == 2 and summary["newest_age_days"] == 40
    assert summary["recent"] == {7: 0, 30: 0, 90: 1}


def test_per_source_newest_and_windows(script):
    summary = script.summarize_freshness([p(3), p(10), p(100, "Factly"), p(2, "Factly")], NOW)
    assert summary["newest_age_by_source"] == {"BOOM": 3, "Factly": 2}
    assert summary["recent"] == {7: 2, 30: 3, 90: 3}


def test_sources_without_readable_dates_are_listed_not_dropped(script):
    summary = script.summarize_freshness([{"date": "", "source_name": "AltNews"}, p(5)], NOW)
    assert summary["newest_age_by_source"]["AltNews"] is None and summary["newest_age_days"] == 5


def test_empty_kb(script):
    summary = script.summarize_freshness([], NOW)
    assert summary["newest_age_days"] is None
    assert "none with a readable date" in script.format_report(summary)


def test_report_warns_when_nothing_is_recent(script):
    stale = script.format_report(script.summarize_freshness([p(45)], NOW))
    fresh = script.format_report(script.summarize_freshness([p(2)], NOW))
    assert "WARNING" in stale and "WARNING" not in fresh
