"""Train TGN model."""
from __future__ import annotations

from _bootstrap import bootstrap_src

bootstrap_src()

from ml.temporal.tgn import train_tgn


def main() -> None:
    train_tgn()


if __name__ == "__main__":
    main()
