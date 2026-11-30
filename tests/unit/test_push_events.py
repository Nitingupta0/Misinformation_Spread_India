"""scripts/push_events.py helpers (pure functions + HTTP error handling)."""

from __future__ import annotations

import importlib.util
import io
import json
import sys
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _load():
    spec = importlib.util.spec_from_file_location("push_events_cli", ROOT / "scripts" / "push_events.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cli = _load()
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


def line(user="a", ts="2026-01-01T00:00:00Z", **extra):
    return json.dumps({"user_id": user, "timestamp": ts, **extra})


def test_load_events_skips_blank_lines():
    events = cli.load_events([line("a"), "", "   ", line("b")])
    assert [e["user_id"] for e in events] == ["a", "b"]


@pytest.mark.parametrize("bad", ["not json", '{"timestamp": "2026-01-01T00:00:00Z"}', '{"user_id": "a"}',
                                 '{"user_id": "a", "timestamp": "yesterday"}'])
def test_load_events_names_the_bad_line(bad):
    with pytest.raises(SystemExit) as exc:
        cli.load_events([line("ok"), bad])
    assert "line 2" in str(exc.value)


def test_parse_ts_assumes_utc_for_naive_and_handles_z():
    assert cli.parse_ts("2026-01-01T00:00:00Z").tzinfo is not None
    assert cli.parse_ts("2026-01-01T00:00:00").tzinfo == timezone.utc


def test_shift_to_now_preserves_relative_timing():
    events = cli.load_events([line("a", "2026-01-01T00:00:00Z"), line("b", "2026-01-01T02:00:00Z")])
    shifted = cli.shift_to_now(events, now=NOW)
    a, b = (cli.parse_ts(e["timestamp"]) for e in shifted)
    assert b - a == timedelta(hours=2)
    assert b == NOW - timedelta(minutes=1)
    assert cli.shift_to_now([], now=NOW) == []


def test_batches_split_evenly():
    chunks = list(cli.batches(list(range(1050)), 500))
    assert [len(c) for c in chunks] == [500, 500, 50]


def test_sample_has_one_ring_and_only_recent_past_timestamps():
    sample = cli.sample_events()
    now = datetime.now(timezone.utc)
    stamps = [cli.parse_ts(e["timestamp"]) for e in sample]
    assert max(stamps) < now + timedelta(minutes=5), "sample events must not be in the future"
    assert min(stamps) > now - timedelta(hours=72), "sample events must fit the monitor window"
    assert sum(1 for e in sample if e["user_id"].startswith("acct_ring_")) == 18


def test_post_turns_http_and_network_errors_into_readable_exits(monkeypatch):
    def http_error(*_a, **_k):
        raise urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b'{"detail":"Invalid or revoked API key"}'))

    monkeypatch.setattr(cli.urllib.request, "urlopen", http_error)
    with pytest.raises(SystemExit) as exc:
        cli.post("http://x", "k", "feed", [])
    assert "401" in str(exc.value) and "Invalid or revoked" in str(exc.value)

    def down(*_a, **_k):
        raise urllib.error.URLError("refused")

    monkeypatch.setattr(cli.urllib.request, "urlopen", down)
    with pytest.raises(SystemExit) as exc:
        cli.post("http://x", "k", "feed", [])
    assert "could not reach" in str(exc.value)


def test_cli_requires_input(monkeypatch):
    monkeypatch.setattr(sys, "argv", ["push_events"])
    with pytest.raises(SystemExit):
        cli.main()
