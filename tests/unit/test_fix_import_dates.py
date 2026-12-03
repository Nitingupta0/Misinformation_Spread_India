"""scripts/fix_import_dates.py: only import-day stamps on imported points are blanked, and only with --apply."""
from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("fix_import_dates_cli", ROOT / "scripts" / "fix_import_dates.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    return module


class FakeQdrant:
    def __init__(self, points):
        self.points, self.updates, self.closed = points, [], False

    async def scroll(self, **_kw):
        return self.points, None

    async def set_payload(self, collection_name, payload, points):
        self.updates.append((payload, list(points)))

    async def close(self):
        self.closed = True


def point(pid, date, ingested):
    return SimpleNamespace(id=pid, payload={"date": date, "ingested_at": ingested, "dataset": "hindi-fake-news"})


POINTS = [
    point(1, "2026-12-03T10:00:00+00:00", "2026-12-03T10:00:09+00:00"),   # import-day stamp
    point(2, "2021-02-15T11:34:33+00:00", "2026-12-03T10:00:09+00:00"),   # real date
    point(3, "", "2026-12-03T10:00:09+00:00"),                              # already unknown
]


def run(script, monkeypatch, apply):
    fake = FakeQdrant(POINTS)
    monkeypatch.setattr("qdrant_client.AsyncQdrantClient", lambda url: fake)
    assert asyncio.run(script.run("http://x", apply=apply)) == 0
    return fake


def test_dry_run_writes_nothing_and_reports_the_counts(script, monkeypatch, capsys):
    fake = run(script, monkeypatch, apply=False)
    out = capsys.readouterr().out
    assert fake.updates == [] and fake.closed
    assert "scanned: 3" in out and "stamp instead of a publication date: 1." in out and "Dry run" in out


def test_apply_blanks_only_the_stamped_points(script, monkeypatch):
    fake = run(script, monkeypatch, apply=True)
    assert fake.updates == [({"date": ""}, [1])]
