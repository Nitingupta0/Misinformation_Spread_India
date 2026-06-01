"""Train baseline model."""
from __future__ import annotations

from _bootstrap import bootstrap_src

bootstrap_src()

from netsentry.models.baseline import train_baseline


def main() -> None:
    train_baseline()


if __name__ == "__main__":
    main()
