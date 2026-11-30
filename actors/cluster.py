"""Similarity graph and clustering."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Iterable
from typing import Any, cast

from actors.traces import build_user_traces

FEATURE_GROUPS = {
    "hashtags": "hashtag",
    "domains": "domain",
    "urls": "url",
    "mentioned_users": "mention",
    "retweeted_tweet_ids": "retweet",
    "active_hours": "hour",
}


# Feature prefixes that describe *what* an account shares. "hour" is excluded:
# many unrelated accounts are active in the same hour, so overlapping only on
# the hour is never evidence of coordination.
CONTENT_PREFIXES = frozenset({"hashtag", "domain", "url", "mention", "retweet"})


def vectorize_trace(trace: dict, feature_groups: dict[str, str] | None = None) -> dict[str, float]:
    """Convert a user trace into a sparse feature vector."""
    groups = feature_groups or FEATURE_GROUPS
    vector: dict[str, float] = {}
    for group_name, prefix in groups.items():
        values = trace.get(group_name) or {}
        if isinstance(values, dict):
            for key, value in values.items():
                weight = _float_weight(value)
                if weight > 0:
                    vector[f"{prefix}:{key}"] = weight
        elif isinstance(values, list):
            for key in values:
                feature = f"{prefix}:{key}"
                vector[feature] = vector.get(feature, 0.0) + 1.0
    return vector


def cosine_similarity(left: dict[str, float], right: dict[str, float]) -> float:
    """Compute cosine similarity for two sparse vectors."""
    if not left or not right:
        return 0.0

    shared = set(left) & set(right)
    dot = sum(left[key] * right[key] for key in shared)
    if dot == 0:
        return 0.0

    left_norm = math.sqrt(sum(value * value for value in left.values()))
    right_norm = math.sqrt(sum(value * value for value in right.values()))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)


def build_similarity_edges(
    traces: dict[str, dict],
    *,
    min_similarity: float = 0.1,
    top_frac: float | None = None,
    max_edges: int | None = None,
    idf: bool = False,
    min_shared_content: int = 0,
    max_feature_df: float | None = None,
    evidence_prefixes: Iterable[str] | None = None,
) -> list[dict]:
    """Build user-user similarity edges from behavioral traces.

    Defaults reproduce the original exhaustive cosine behaviour. Three opt-in
    controls make the graph resistant to *popularity* (the main source of false
    positives in coordination detection):

    ``idf``                 weight each feature by log((1+N)/(1+df)), so sharing
                            a URL that thousands of accounts share counts for
                            almost nothing while sharing a rare one counts a lot.
    ``min_shared_content``  require at least this many shared *content* features
                            (hashtag/url/domain/mention/retweet) before a pair can
                            be linked; overlapping only on the active hour never
                            links accounts.
    ``max_feature_df``      ignore features used by more than this fraction of
                            accounts when generating candidate pairs (bounds the
                            work on large corpora).
    ``evidence_prefixes``   which feature kinds count toward ``min_shared_content``
                            (default: all content kinds). Restricting it to
                            ``("url", "retweet")`` demands shared *artifacts*, which
                            filters out communities that merely share popular hashtags.
    """
    vectors = {user_id: vectorize_trace(trace) for user_id, trace in sorted(traces.items())}

    if idf or min_shared_content or max_feature_df is not None:
        edges = _indexed_edges(
            vectors,
            min_similarity=min_similarity,
            idf=idf,
            min_shared_content=min_shared_content,
            max_feature_df=max_feature_df,
            evidence_prefixes=frozenset(evidence_prefixes) if evidence_prefixes is not None else CONTENT_PREFIXES,
        )
    else:
        edges = _exhaustive_edges(vectors, min_similarity=min_similarity)

    edges.sort(key=lambda edge: (-edge["similarity"], edge["src_user_id"], edge["dst_user_id"]))
    if top_frac is not None and 0 < top_frac < 1 and edges:
        keep_count = max(1, math.ceil(len(edges) * top_frac))
        edges = edges[:keep_count]
    if max_edges is not None:
        edges = edges[:max_edges]
    return edges


def _exhaustive_edges(vectors: dict[str, dict[str, float]], *, min_similarity: float) -> list[dict]:
    user_ids = sorted(vectors)
    edges: list[dict] = []
    for left_index, src_user_id in enumerate(user_ids):
        for dst_user_id in user_ids[left_index + 1 :]:
            similarity = cosine_similarity(vectors[src_user_id], vectors[dst_user_id])
            if similarity < min_similarity:
                continue
            edges.append(
                {
                    "src_user_id": src_user_id,
                    "dst_user_id": dst_user_id,
                    "similarity": similarity,
                    "shared_features": sorted(set(vectors[src_user_id]) & set(vectors[dst_user_id])),
                }
            )
    return edges


def _indexed_edges(
    vectors: dict[str, dict[str, float]],
    *,
    min_similarity: float,
    idf: bool,
    min_shared_content: int,
    max_feature_df: float | None,
    evidence_prefixes: frozenset[str],
) -> list[dict]:
    n_users = len(vectors)
    if n_users < 2:
        return []

    doc_freq: Counter[str] = Counter(feature for vec in vectors.values() for feature in vec)

    if idf:
        weighted: dict[str, dict[str, float]] = {}
        for user_id, vec in vectors.items():
            scaled = {}
            for feature, value in vec.items():
                weight = math.log((1 + n_users) / (1 + doc_freq[feature]))
                if weight > 0:
                    scaled[feature] = value * weight
            weighted[user_id] = scaled
        vectors = weighted

    # Inverted index over content features only; a pair can only be linked if it
    # shares enough of them, so the candidate set is tiny compared with N^2.
    postings: dict[str, list[str]] = defaultdict(list)
    for user_id, vec in vectors.items():
        for feature in vec:
            if feature.split(":", 1)[0] in evidence_prefixes:
                postings[feature].append(user_id)

    needed = max(1, min_shared_content)
    df_cap = None if max_feature_df is None else max(2, int(max_feature_df * n_users))
    shared_counts: Counter[tuple[str, str]] = Counter()
    for users in postings.values():
        if len(users) < 2 or (df_cap is not None and len(users) > df_cap):
            continue
        users = sorted(users)
        for i, left in enumerate(users):
            for right in users[i + 1 :]:
                shared_counts[(left, right)] += 1

    edges: list[dict] = []
    for (left, right), shared in shared_counts.items():
        if shared < needed:
            continue
        similarity = cosine_similarity(vectors[left], vectors[right])
        if similarity < min_similarity:
            continue
        edges.append(
            {
                "src_user_id": left,
                "dst_user_id": right,
                "similarity": similarity,
                "shared_features": sorted(set(vectors[left]) & set(vectors[right])),
            }
        )
    return edges


def detect_coordination(
    traces_or_events: dict[str, dict] | Iterable[dict] | None = None,
    *,
    min_similarity: float = 0.5,
    top_frac: float | None = None,
    max_edges: int | None = None,
    min_cluster_size: int = 2,
    method: str = "components",
    idf: bool = False,
    min_shared_content: int = 0,
    max_feature_df: float | None = None,
    evidence_prefixes: Iterable[str] | None = None,
) -> list[dict]:
    """Build a similarity graph and return user clusters.

    The default connected-components method preserves the Phase 0 behavior.
    The optional Louvain method uses weighted greedy modularity communities.
    ``idf`` / ``min_shared_content`` / ``max_feature_df`` are the popularity-robust
    options documented on :func:`build_similarity_edges`.
    """
    if method not in {"components", "louvain"}:
        raise ValueError("method must be 'components' or 'louvain'")
    if traces_or_events is None:
        return []

    if isinstance(traces_or_events, dict):
        traces = cast(dict[str, dict], traces_or_events)
    else:
        traces = build_user_traces(traces_or_events)

    edges = build_similarity_edges(
        traces,
        min_similarity=min_similarity,
        top_frac=top_frac,
        max_edges=max_edges,
        idf=idf,
        min_shared_content=min_shared_content,
        max_feature_df=max_feature_df,
        evidence_prefixes=evidence_prefixes,
    )
    if method == "components":
        components = _connected_components(edges)
    else:
        components = _louvain_components(edges)
    clusters: list[dict] = []

    for component in components:
        members = sorted(component)
        if len(members) < min_cluster_size:
            continue
        cluster_edges = [
            edge
            for edge in edges
            if edge["src_user_id"] in component and edge["dst_user_id"] in component
        ]
        if not cluster_edges:
            continue
        avg_similarity = sum(edge["similarity"] for edge in cluster_edges) / len(cluster_edges)
        clusters.append(
            {
                "cluster_id": f"cluster-{len(clusters) + 1}",
                "members": members,
                "size": len(members),
                "avg_similarity": avg_similarity,
                "suspicion_score": _suspicion_score(len(members), avg_similarity),
                "edge_count": len(cluster_edges),
                "edges": cluster_edges,
            }
        )

    clusters.sort(key=lambda cluster: (-cluster["suspicion_score"], -cluster["size"], cluster["members"]))
    return clusters


def _louvain_components(edges: list[dict]) -> list[set[str]]:
    if not edges:
        return []
    try:
        import networkx as nx
    except ImportError:
        return _connected_components(edges)

    graph = nx.Graph()
    for edge in edges:
        graph.add_edge(
            edge["src_user_id"],
            edge["dst_user_id"],
            weight=edge["similarity"],
        )
    communities = nx.community.greedy_modularity_communities(
        graph,
        weight="weight",
    )
    return sorted(
        (set(community) for community in communities),
        key=lambda community: tuple(sorted(community)),
    )


def _connected_components(edges: list[dict]) -> list[set[str]]:
    adjacency: dict[str, set[str]] = defaultdict(set)
    for edge in edges:
        src = edge["src_user_id"]
        dst = edge["dst_user_id"]
        adjacency[src].add(dst)
        adjacency[dst].add(src)

    seen: set[str] = set()
    components: list[set[str]] = []
    for user_id in sorted(adjacency):
        if user_id in seen:
            continue
        stack = [user_id]
        component: set[str] = set()
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            component.add(current)
            stack.extend(sorted(adjacency[current] - seen))
        components.append(component)
    return components


def _suspicion_score(size: int, avg_similarity: float) -> float:
    size_boost = 1.0 + max(0, size - 2) * 0.1
    return min(1.0, avg_similarity * size_boost)


def _float_weight(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
