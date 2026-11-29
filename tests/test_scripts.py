"""The CLI entry points in scripts/ must import cleanly and run end to end."""

from __future__ import annotations

import pickle
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ["build_cache", "run_coordination", "train_baseline", "train_tgn"]


def _run(script: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / f"{script}.py"), *args],
        capture_output=True, text=True, cwd=ROOT, timeout=120,
    )


@pytest.mark.parametrize("script", SCRIPTS)
def test_script_has_no_dangling_imports(script):
    """Regression: scripts once imported the deleted legacy `netsentry` package."""
    source = (ROOT / "scripts" / f"{script}.py").read_text(encoding="utf-8")
    assert "netsentry." not in source


def test_build_cache_dry_run_fails_cleanly_without_data(tmp_path):
    proc = _run("build_cache", "--root-dir", str(tmp_path / "missing"), "--dry-run")
    # No dataset → a normal error exit, never an ImportError traceback.
    assert "ModuleNotFoundError" not in proc.stderr
    assert "ImportError" not in proc.stderr


def test_run_coordination_end_to_end(tmp_path):
    base = datetime(2024, 1, 1, tzinfo=timezone.utc)

    def event(user, minute, text):
        return {
            "tweet_id": f"{user}-{minute}", "user_id": user,
            "timestamp": base + timedelta(minutes=minute), "text": text, "kind": "reaction",
            "raw": {"entities": {"urls": [{"expanded_url": "https://spam.example/x"}], "hashtags": [{"text": "push"}]}},
        }

    # Two accounts behaving identically (same domain, hashtag, hour) plus one loner.
    events = [event("a", 1, "x"), event("b", 2, "x"), event("a", 3, "y"), event("b", 4, "y")]
    cache = tmp_path / "cache.pkl"
    cache.write_bytes(pickle.dumps([{"events": events}]))
    out = tmp_path / "clusters.json"

    proc = _run("run_coordination", "--cache", str(cache), "--output", str(out))
    assert proc.returncode == 0, proc.stderr
    assert out.exists()
    assert "coordinated clusters" in proc.stdout


def test_run_coordination_missing_cache_message(tmp_path):
    proc = _run("run_coordination", "--cache", str(tmp_path / "nope.pkl"))
    assert proc.returncode != 0
    assert "build_cache.py" in proc.stderr
