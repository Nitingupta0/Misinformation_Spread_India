"""Leave-one-event-out split utilities."""
from __future__ import annotations

from typing import Iterable


def build_loeo_splits(events: Iterable[dict]) -> list[dict]:
    """Build LOEO train/test splits.

    TODO: Implement event-based split logic.
    """
    raise NotImplementedError("LOEO splitter not implemented yet")
