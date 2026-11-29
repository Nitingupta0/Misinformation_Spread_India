"""Run coordinated-amplification detection over the cached PHEME threads.

Loads the thread cache produced by ``scripts/build_cache.py``, builds per-user
behavioural traces from every thread event, clusters users by cosine
similarity and prints / writes the suspicious clusters as JSON.
"""
from __future__ import annotations

import argparse
import json
import pickle
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from actors.cluster import detect_coordination  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path("data/processed/pheme_cache.pkl"))
    parser.add_argument("--output", type=Path, default=Path("data/processed/coordination_clusters.json"))
    parser.add_argument("--min-similarity", type=float, default=0.5)
    parser.add_argument("--min-cluster-size", type=int, default=2)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.cache.exists():
        raise SystemExit(f"Cache not found: {args.cache}. Run `python scripts/build_cache.py` first.")

    with args.cache.open("rb") as handle:
        threads = pickle.load(handle)  # trusted, locally built artifact

    events = [event for thread in threads for event in thread.get("events", [])]
    clusters = detect_coordination(
        events,
        min_similarity=args.min_similarity,
        min_cluster_size=args.min_cluster_size,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(clusters, indent=2, default=str), encoding="utf-8")
    print(f"Found {len(clusters)} coordinated clusters from {len(events)} events -> {args.output}")


if __name__ == "__main__":
    main()
