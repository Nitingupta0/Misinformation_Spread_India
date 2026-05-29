"""Dataset loaders.

Phase 0 focuses on the PHEME 5-event figshare release.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable


def load_pheme_rnr(root_dir: Path) -> Iterable[dict]:
    """Load PHEME rumours/non-rumours threads.

    TODO: Implement parsing of the figshare 5-event structure into
    normalized thread dictionaries with source tweet, reactions, and labels.
    """
    raise NotImplementedError("PHEME loader not implemented yet")
