"""Benchmark and/or train the content classifier.

Examples
--------
  python scripts/fetch_datasets.py hindi ifnd
  python scripts/train_content_classifier.py --datasets hindi ifnd --benchmark --save

``--benchmark`` runs the shortcut-aware protocols (random vs. held-out source vs.
cue-masked) and writes data/processed/content_benchmark.json.
``--save`` trains on *all* selected data and writes the model used by
``ContentScorer`` (models/trained/content_classifier.joblib).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from ml.eval.content_benchmark import load_hindi_dataset, load_ifnd, run_benchmark  # noqa: E402
from models.content_classifier import DEFAULT_MODEL_PATH, ContentClassifier  # noqa: E402

LOADERS = {
    "hindi": lambda root: load_hindi_dataset(root / "hindi-fake-news"),
    "ifnd": lambda root: load_ifnd(root / "ifnd" / "IFND.csv"),
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--datasets", nargs="+", choices=sorted(LOADERS), default=["hindi"])
    parser.add_argument("--data-root", type=Path, default=Path("data/external"))
    parser.add_argument("--benchmark", action="store_true", help="run the benchmark protocols")
    parser.add_argument("--save", action="store_true", help="train on all data and save the model")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--output", type=Path, default=Path("data/processed/content_benchmark.json"))
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    args = parser.parse_args()
    if not (args.benchmark or args.save):
        parser.error("choose --benchmark and/or --save")

    corpora = {}
    for name in args.datasets:
        try:
            corpora[name] = LOADERS[name](args.data_root)
        except FileNotFoundError as exc:
            raise SystemExit(f"{exc}\nRun: python scripts/fetch_datasets.py {name}") from exc
        print(f"loaded {name}: {len(corpora[name])} samples")

    if args.benchmark:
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

    if args.save:
        samples = [s for corpus in corpora.values() for s in corpus]
        model = ContentClassifier().fit(
            [s.text for s in samples],
            [s.label for s in samples],
            languages={s.language for s in samples},
            datasets=list(corpora),
            notes="Char n-gram LR. See docs/benchmark.md for held-out-source performance.",
        )
        print(f"saved model -> {model.save(args.model_path)}")


if __name__ == "__main__":
    main()
