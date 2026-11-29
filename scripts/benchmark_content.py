"""Run the shortcut-aware content benchmark (random vs. held-out source vs. cue-masked).

Examples
--------
  python scripts/fetch_datasets.py hindi ifnd
  python scripts/benchmark_content.py --datasets hindi ifnd

Writes data/processed/content_benchmark.json. The model under test is the
dependency-light character n-gram baseline (models/char_ngram_classifier.py);
the benchmark functions accept any model with fit/predict_proba, so the
production embedding classifier can be evaluated the same way
(see docs/benchmark.md, "Applying this to the production classifier").
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from ml.eval.content_benchmark import load_hindi_dataset, load_ifnd, run_benchmark

LOADERS = {
    "hindi": lambda root: load_hindi_dataset(root / "hindi-fake-news"),
    "ifnd": lambda root: load_ifnd(root / "ifnd" / "IFND.csv"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--datasets", nargs="+", choices=sorted(LOADERS), default=["hindi"])
    parser.add_argument("--data-root", type=Path, default=Path("data/external"))
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("data/processed/content_benchmark.json"))
    args = parser.parse_args()

    corpora = {}
    for name in args.datasets:
        try:
            corpora[name] = LOADERS[name](args.data_root)
        except FileNotFoundError as exc:
            raise SystemExit(f"{exc}\nRun: python scripts/fetch_datasets.py {name}") from exc
        print(f"loaded {name}: {len(corpora[name])} samples")

    report = {name: run_benchmark(samples, folds=args.folds) for name, samples in corpora.items()}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    for name, result in report.items():
        print(f"\n[{name}]  n={result['dataset']['n']}  sources={result['dataset']['sources']}")
        for protocol in ("random", "source_heldout", "cue_masked_random", "cue_masked_source_heldout"):
            r = result[protocol]
            auroc = f"{r['auroc']:.3f}" if r["auroc"] is not None else "n/a"
            print(f"  {protocol:<28} macroF1={r['macro_f1']:.3f}  acc={r['accuracy']:.3f}  auroc={auroc}  ece={r['ece']:.3f}")
    print(f"\nwrote {args.output}")


if __name__ == "__main__":
    main()
