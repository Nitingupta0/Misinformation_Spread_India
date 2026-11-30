"""Coordination detection entry points used by the pipeline and the research scripts."""
from __future__ import annotations

from collections.abc import Iterable

from actors.adapters import items_to_events
from actors.cluster import detect_coordination
from sources.fetcher import NewsItem

# Popularity-robust profile validated in ml/eval/coordination_benchmark.py:
# IDF-weighted similarity, and a pair is only linked when the two accounts share
# at least two *artifacts* (URLs or retweeted posts) — hashtags and posting hour
# alone are never enough.
ROBUST_PROFILE: dict = {
    "idf": True,
    "min_shared_content": 2,
    "evidence_prefixes": ("url", "retweet"),
}


def detect_account_coordination(
    events: Iterable[dict],
    *,
    min_similarity: float = 0.5,
    min_cluster_size: int = 3,
    method: str = "components",
) -> list[dict]:
    """Detect groups of accounts with unusually similar sharing behaviour.

    ``events`` are account-level records ``{user_id, timestamp, tweet_id, raw}``
    (``raw.entities`` / ``raw.retweeted_status`` as in the Twitter v1.1 payload).
    Defaults follow the benchmark's best artifact-evidence profile.
    """
    return detect_coordination(
        list(events),
        min_similarity=min_similarity,
        min_cluster_size=min_cluster_size,
        method=method,
        **ROBUST_PROFILE,
    )


async def detect_actors(
    items: list[NewsItem], *, min_similarity: float = 0.5, min_cluster_size: int = 2
) -> list[dict]:
    """Coordination signals for one story cluster.

    A NewsItem only identifies its publishing outlet, so with RSS-style input
    there is no account-level behaviour to compare and this returns ``[]``. It
    returns clusters only when the items themselves carry repeated shared
    artifacts across distinct sources.
    """
    return detect_coordination(
        items_to_events(items),
        min_similarity=min_similarity,
        min_cluster_size=min_cluster_size,
        **ROBUST_PROFILE,
    )
