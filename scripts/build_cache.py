"""Build dataset cache from raw PHEME data."""
from __future__ import annotations

from pathlib import Path

from netsentry.data_pipeline.loader import load_pheme_rnr


def main() -> None:
    root_dir = Path("data/pheme")
    _ = list(load_pheme_rnr(root_dir))


if __name__ == "__main__":
    main()
