"""Temporal graph builder.

Converts thread dictionaries into a temporal graph representation used by
models and coordination analysis.
"""
from __future__ import annotations

from typing import Any


def build_temporal_graph(thread: dict) -> dict[str, Any]:
    """Build a temporal graph from a normalized thread dict.

    TODO: Implement graph construction with nodes, edges, and timestamps.
    """
    raise NotImplementedError("Graph builder not implemented yet")
