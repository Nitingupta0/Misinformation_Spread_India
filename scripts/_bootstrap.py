"""Local script bootstrap for the src-layout package."""
from __future__ import annotations

import sys
from pathlib import Path


def bootstrap_src() -> None:
    src_dir = Path(__file__).resolve().parents[1] / "src"
    src_path = str(src_dir)
    if src_path not in sys.path:
        sys.path.insert(0, src_path)
