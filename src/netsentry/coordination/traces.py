"""Behavioral trace extraction for coordination detection."""
from __future__ import annotations

from typing import Iterable


def build_user_traces(events: Iterable[dict]) -> dict[str, dict]:
    """Build per-user behavioral traces.

    TODO: Implement TF-IDF style traces for URLs, hashtags, and activity bins.
    """
    raise NotImplementedError("Trace extraction not implemented yet")
