"""Download third-party research datasets into data/external/ (never committed).

Datasets are fetched from public GitHub mirrors with ``git clone --depth 1``:

  hindi  Hindi Fake News Detection Dataset (Bonagiri et al., 2021) — MIT licence.
         https://github.com/BSAkash/Hindi-Fake-News-Detection-Dataset
         Please cite the paper listed in that repository's README.
  ifnd   IFND — Indian Fake News Dataset (English headlines). Redistributed via a
         community mirror; the licence is not stated, so it is used for local
         benchmarking only. Check the original source before reuse.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import zipfile
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

DEST = Path("data/external")


def _clone(url: str, target: Path) -> None:
    if target.exists():
        print(f"  already present: {target}")
        return
    subprocess.run(["git", "clone", "--depth", "1", "--quiet", url, str(target)], check=True)  # noqa: S607 - fixed argv, git resolved from PATH


def fetch_hindi() -> Path:
    target = DEST / "hindi-fake-news"
    tmp = DEST / "_hindi_repo"
    if not (target / "fake.xlsx").exists():
        _clone("https://github.com/BSAkash/Hindi-Fake-News-Detection-Dataset", tmp)
        target.mkdir(parents=True, exist_ok=True)
        for name in ("fake.xlsx", "authentic.xlsx", "LICENSE", "README.md"):
            shutil.copy(tmp / name, target / name)
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"hindi -> {target}")
    return target


def fetch_ifnd() -> Path:
    target = DEST / "ifnd"
    tmp = DEST / "_ifnd_repo"
    if not (target / "IFND.csv").exists():
        _clone("https://github.com/navin-kumar09/Multilingual-Fake-News-Detection-System", tmp)
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(tmp / "Datasets" / "archive (1).zip") as archive:
            archive.extract("IFND.csv", target)
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"ifnd -> {target}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("datasets", nargs="*", choices=["hindi", "ifnd"], default=["hindi"])
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    for name in args.datasets:
        {"hindi": fetch_hindi, "ifnd": fetch_ifnd}[name]()


if __name__ == "__main__":
    main()
