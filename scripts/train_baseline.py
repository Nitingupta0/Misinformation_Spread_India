"""Train the baseline virality model (leave-one-event-out) and write metrics."""
from __future__ import annotations

from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from ml.temporal.baseline import train_baseline  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    train_baseline(
        cache_path=REPO_ROOT / "data" / "processed" / "pheme_cache.pkl",
        output_path=REPO_ROOT / "data" / "processed" / "baseline_metrics.json",
        config_path=REPO_ROOT / "config" / "ml_default.yaml",
    )


if __name__ == "__main__":
    main()
