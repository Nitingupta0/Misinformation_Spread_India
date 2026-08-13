from __future__ import annotations

from pathlib import Path


def test_docs_archive_contains_plan_and_progress() -> None:
    root = Path(__file__).resolve().parents[2]
    docs_dir = root / "docs"
    assert docs_dir.exists()
    assert (docs_dir / "PLAN.md").exists()
    assert (docs_dir / "progress.md").exists()
