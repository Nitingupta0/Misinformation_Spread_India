"""Download third-party research datasets into data/external/ (never committed).

Datasets are fetched from public GitHub mirrors with ``git clone --depth 1``:

  hindi  Hindi Fake News Detection Dataset (Bonagiri et al., 2021) — MIT licence.
         https://github.com/BSAkash/Hindi-Fake-News-Detection-Dataset
         Please cite the paper listed in that repository's README.
  fakecovid  FakeCovid (Shahi & Nandini, 2020): 7,623 fact-checked COVID-19 claims from 92 IFCN
         fact-checkers in 40 languages (1,400+ from India). CC0-1.0 (public domain).
         https://github.com/Gautamshahi/FakeCovid
  ifnd   IFND — Indian Fake News Dataset (English headlines). Redistributed via a
         community mirror; the licence is not stated, so it is used for local
         benchmarking only. Check the original source before reuse.
"""
from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

DEST = Path("data/external")


def _make_writable_and_retry(func, path, _exc_info) -> None:
    """git marks its object files read-only; on Windows that makes rmtree fail. Fix the bit and retry."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _remove_tree(path: Path) -> None:
    """``shutil.rmtree`` that also works on Windows checkouts (read-only .git files)."""
    if not path.exists():
        return
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_make_writable_and_retry)
    else:
        shutil.rmtree(path, onerror=_make_writable_and_retry)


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
        _remove_tree(tmp)
    print(f"hindi -> {target}")
    return target


def fetch_fakecovid() -> Path:
    target = DEST / "fakecovid"
    tmp = DEST / "_fakecovid_repo"
    if not (target / "FakeCovid_July2020.csv").exists():
        _clone("https://github.com/Gautamshahi/FakeCovid", tmp)
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy(tmp / "data" / "FakeCovid_July2020.csv", target / "FakeCovid_July2020.csv")
        (target / "LICENSE.txt").write_text(
            "FakeCovid - A Multilingual Cross-domain Fact Check News Dataset for COVID-19\n"
            "Shahi & Nandini, ICWSM Workshop on Cyber Social Threats, 2020.\n"
            "Licence: CC0-1.0 (as declared on https://github.com/Gautamshahi/FakeCovid)\n",
            encoding="utf-8",
        )
        _remove_tree(tmp)
    print(f"fakecovid -> {target}")
    return target


def fetch_ifnd() -> Path:
    target = DEST / "ifnd"
    tmp = DEST / "_ifnd_repo"
    if not (target / "IFND.csv").exists():
        _clone("https://github.com/navin-kumar09/Multilingual-Fake-News-Detection-System", tmp)
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(tmp / "Datasets" / "archive (1).zip") as archive:
            archive.extract("IFND.csv", target)
        _remove_tree(tmp)
    print(f"ifnd -> {target}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("datasets", nargs="*", choices=["hindi", "fakecovid", "ifnd"], default=["hindi"])
    args = parser.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    for name in args.datasets:
        {"hindi": fetch_hindi, "fakecovid": fetch_fakecovid, "ifnd": fetch_ifnd}[name]()


if __name__ == "__main__":
    main()
