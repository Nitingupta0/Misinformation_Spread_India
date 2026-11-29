"""Train the temporal graph network (TGN) encoder (leave-one-event-out)."""
from __future__ import annotations

from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from ml.temporal.tgn import train_tgn  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    train_tgn(
        cache_path=REPO_ROOT / "data" / "processed" / "pheme_cache.pkl",
        output_path=REPO_ROOT / "data" / "processed" / "tgn_metrics.json",
        config_path=REPO_ROOT / "config" / "ml_default.yaml",
    )


if __name__ == "__main__":
    main()
