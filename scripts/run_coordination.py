"""Coordinated-amplification detection: measured benchmark and real-data runs.

Subcommands
-----------
benchmark   (default) Simulated platform with planted coordinated rings and the
            confounders that fool naive detectors. Reports precision / recall /
            organic false-positive rate for the legacy vs. popularity-robust
            methods on held-out seeds -> data/processed/coordination_benchmark.json
pheme       Run the detectors over real PHEME user behaviour from the cache built
            by scripts/build_cache.py. PHEME has no coordination ground truth, so
            this reports descriptive statistics only -> data/processed/coordination_pheme.json

Examples
--------
  python scripts/run_coordination.py
  python scripts/run_coordination.py pheme --cache data/processed/pheme_cache.pkl
"""
from __future__ import annotations

import argparse
import json
import pickle
from collections import Counter
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from actors.cluster import detect_coordination
from actors.detector import ROBUST_PROFILE
from actors.traces import build_user_traces
from ml.eval.coordination_benchmark import run_benchmark

PROTOCOLS = ("default", "low_participation", "hashtag_only_rings")


def _print_benchmark(report: dict) -> None:
    print("SIMULATION — planted rings among organic users; not an accuracy estimate on real data.\n")
    for scenario, body in report["scenarios"].items():
        print(f"[{scenario}]")
        print(f"  {'config':<28}{'prec':>6}{'rec':>6}{'F1':>6}{'organic FP':>12}{'fan-group FP':>14}{'rings found':>13}")
        for name, c in body["configs"].items():
            print(
                f"  {name:<28}{c['precision']:>6.2f}{c['recall']:>6.2f}{c['f1']:>6.2f}"
                f"{c['organic_flag_rate']:>12.3f}{c['community_flag_rate']:>14.2f}{c['rings_recovered']:>13.2f}"
            )
        print()


def run_benchmark_command(args: argparse.Namespace) -> None:
    report = run_benchmark(progress=lambda msg: print(f"  ... {msg}", flush=True))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print()
    _print_benchmark(report)
    print(f"wrote {args.output}")


def _cluster_summary(clusters: list[dict], traces: dict) -> dict:
    sizes = sorted((c["size"] for c in clusters), reverse=True)
    top = []
    for cluster in clusters[:10]:
        features = Counter(f.split(":", 1)[0] for edge in cluster["edges"] for f in edge["shared_features"])
        top.append(
            {
                "size": cluster["size"],
                "avg_similarity": round(cluster["avg_similarity"], 4),
                "suspicion_score": round(cluster["suspicion_score"], 4),
                "shared_feature_kinds": dict(features.most_common(5)),
                "total_events": sum(traces[m]["event_count"] for m in cluster["members"] if m in traces),
            }
        )
    return {"clusters": len(clusters), "largest_sizes": sizes[:10], "top": top}


def run_pheme_command(args: argparse.Namespace) -> None:
    if not args.cache.exists():
        raise SystemExit(
            f"PHEME cache not found: {args.cache}\n"
            "Place the PHEME archive under data/pheme/ and run: python scripts/build_cache.py"
        )
    with args.cache.open("rb") as handle:
        threads = pickle.load(handle)  # trusted artifact built locally by build_cache.py
    if isinstance(threads, dict):
        threads = list(threads.values())

    events = [e for thread in threads or [] for e in (thread or {}).get("events") or []
              if e.get("user_id") and e.get("timestamp") is not None]
    traces = build_user_traces(events)
    # Single-event accounts cannot show repeated behaviour and make the pair sweep quadratic.
    active = {u: t for u, t in traces.items() if t.get("event_count", 0) >= 2}
    print(f"threads={len(threads)} events={len(events)} accounts={len(traces)} active(>=2 events)={len(active)}")

    report: dict = {
        "dataset": "PHEME",
        "ground_truth": "none — descriptive statistics only",
        "threads": len(threads),
        "events": len(events),
        "accounts": len(traces),
        "active_accounts": len(active),
        "methods": {},
    }
    profiles = {
        "legacy": {},
        "robust_artifacts": {**ROBUST_PROFILE, "max_feature_df": args.max_feature_df},
    }
    for profile_name, profile in profiles.items():
        for method in ("components", "louvain"):
            print(f"running {profile_name}/{method} ...", flush=True)
            clusters = detect_coordination(
                active,
                min_similarity=args.min_similarity,
                min_cluster_size=3,
                max_edges=args.max_edges,
                method=method,
                **profile,
            )
            report["methods"][f"{profile_name}_{method}"] = _cluster_summary(clusters, active)
            print(f"  clusters={len(clusters)} largest={[c['size'] for c in clusters[:5]]}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"wrote {args.output}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command")

    bench = sub.add_parser("benchmark", help="synthetic planted-ring benchmark (default)")
    bench.add_argument("--output", type=Path, default=Path("data/processed/coordination_benchmark.json"))
    bench.set_defaults(func=run_benchmark_command)

    pheme = sub.add_parser("pheme", help="run on the PHEME cache (descriptive only)")
    pheme.add_argument("--cache", type=Path, default=Path("data/processed/pheme_cache.pkl"))
    pheme.add_argument("--output", type=Path, default=Path("data/processed/coordination_pheme.json"))
    pheme.add_argument("--min-similarity", type=float, default=0.5)
    pheme.add_argument("--max-edges", type=int, default=50000)
    pheme.add_argument("--max-feature-df", type=float, default=0.01,
                       help="ignore features shared by more than this fraction of accounts when linking")
    pheme.set_defaults(func=run_pheme_command)

    args = parser.parse_args()
    if not getattr(args, "func", None):
        args = parser.parse_args(["benchmark"])
    args.func(args)


if __name__ == "__main__":
    main()
