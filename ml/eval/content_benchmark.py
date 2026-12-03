"""
Content-classifier benchmark with *shortcut-aware* evaluation.

Public fake-news corpora are usually assembled by scraping fact-check sites for
the "fake" class and ordinary news sites for the "real" class. A classifier can
then score highly by recognising *where the text came from* (site boilerplate,
fact-check vocabulary) rather than whether the claim is false. A random split
cannot reveal this; held-out-source splits can.

Three protocols are reported for the same model family:

``random``        stratified K-fold — the number most papers report (optimistic)
``source_heldout`` GroupKFold by publishing domain — the model is tested on
                   sites it has never seen (honest estimate of transfer)
``cue_masked``    random split after masking fact-check cue words — shows how
                   much accuracy depends on the label's own vocabulary
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
from urllib.parse import urlparse


@dataclass(frozen=True)
class Sample:
    text: str
    label: int            # 1 = fake / misleading, 0 = genuine
    group: str            # publishing domain / source name (leakage group)
    language: str


# Vocabulary that gives the label away because fact-checkers write it, not
# because it describes the claim. Deliberately small and inspectable.
CUE_PATTERNS = [
    r"fact[\s-]?check", r"\bfake\b", r"\bfalse\b", r"\bhoax\b", r"\bdebunk\w*", r"\bviral\b", r"\bmislead\w*",
    r"\bboom\b", r"alt\s?news", r"\bfactly\b", r"vishvas", r"\bclaim(s|ed)?\b",
    r"फैक्ट\s?चेक", r"फ़ैक्ट\s?चेक", r"फर्जी", r"फ़र्ज़ी", r"झूठ\w*", r"गलत", r"वायरल", r"भ्रामक", r"दावा", r"अफवाह",
    r"जांच", r"पड़ताल",
]
_CUE_RE = re.compile("|".join(CUE_PATTERNS), re.IGNORECASE)


def mask_cues(text: str) -> str:
    """Replace fact-check cue words with a neutral token."""
    return _CUE_RE.sub(" ", text)


def domain_of(url_or_name: str) -> str:
    """Normalise a URL (or already-a-name) to a registrable-ish domain for grouping."""
    value = (url_or_name or "").strip().lower()
    if "://" in value:
        value = urlparse(value).netloc
    value = value.removeprefix("www.")
    parts = value.split(".")
    # hindi.boomlive.in -> boomlive.in ; keeps 2-level suffixes like co.in
    if len(parts) >= 3 and parts[-2] in {"co", "com", "org", "gov", "ac", "net"}:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else value


# ---------------------------------------------------------------------------
# Dataset loaders (third-party data is never committed — see scripts/fetch_datasets.py)
# ---------------------------------------------------------------------------

def load_hindi_dataset(directory: Path | str, *, use_summary_chars: int = 0) -> list[Sample]:
    """Hindi Fake News Detection Dataset (Bonagiri et al., MIT): fake.xlsx + authentic.xlsx.

    Articles are de-duplicated by URL (6,487 + 6,157 raw rows are only 3,503 + 5,183 distinct articles).

    ``use_summary_chars`` appends that many characters of the article summary to
    the headline (0 = headline only, which is the closest match to a claim).
    """
    import pandas as pd  # research-only dependency, see requirements-research.txt

    directory = Path(directory)
    samples: list[Sample] = []
    seen_urls: set[str] = set()
    for filename, label in (("fake.xlsx", 1), ("authentic.xlsx", 0)):
        frame = pd.read_excel(directory / filename)
        for row in frame.itertuples(index=False):
            title = str(getattr(row, "Title", "") or "").strip()
            if not title or title == "nan":
                continue
            # The raw files repeat articles (e.g. 15 Vishvas News pages appear ~200 times each):
            # without this, copies of one article land in both train and test and inflate scores.
            url = str(getattr(row, "URL", "") or "").strip() or title
            if url in seen_urls:
                continue
            seen_urls.add(url)
            text = title
            if use_summary_chars > 0:
                summary = str(getattr(row, "Summary", "") or "")
                text = f"{title}. {summary[:use_summary_chars]}"
            samples.append(Sample(text, label, domain_of(str(getattr(row, "URL", ""))), "hi"))
    return samples


def load_ifnd(path: Path | str) -> list[Sample]:
    """IFND (Indian Fake News Dataset) CSV: Statement, Web, Label (TRUE/Fake). English."""
    import pandas as pd

    frame = pd.read_csv(path, encoding="latin-1")
    samples = []
    for row in frame.itertuples(index=False):
        text = str(getattr(row, "Statement", "") or "").strip()
        label_raw = str(getattr(row, "Label", "")).strip().lower()
        if not text or label_raw not in {"true", "fake"}:
            continue
        samples.append(Sample(text, 1 if label_raw == "fake" else 0,
                              domain_of(str(getattr(row, "Web", ""))), "en"))
    return samples


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

def _ece(y_true: list[int], proba: list[float], bins: int = 10) -> float:
    total = len(y_true)
    ece = 0.0
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, p in enumerate(proba) if lo <= p < hi or (b == bins - 1 and p == 1.0)]
        if not idx:
            continue
        conf = sum(proba[i] for i in idx) / len(idx)
        acc = sum(y_true[i] for i in idx) / len(idx)
        ece += abs(conf - acc) * len(idx) / total
    return ece


def fold_metrics(y_true: list[int], proba: list[float], threshold: float = 0.5) -> dict:
    from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

    y_pred = [1 if p >= threshold else 0 for p in proba]
    out = {
        "n": len(y_true),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "ece": float(_ece(y_true, proba)),
        "auroc": None,
    }
    if len(set(y_true)) == 2:  # AUROC is undefined on a single-class fold
        out["auroc"] = float(roc_auc_score(y_true, proba))
    return out


def cross_validate(
    samples: list[Sample],
    *,
    protocol: str,
    folds: int = 5,
    seed: int = 0,
    transform: Optional[Callable[[str], str]] = None,
    make_model: Optional[Callable[[], object]] = None,
) -> dict:
    """Run one protocol (``random`` | ``source_heldout``) and return averaged metrics."""
    from sklearn.model_selection import GroupKFold, StratifiedKFold

    from models.char_ngram_classifier import CharNgramClassifier

    make_model = make_model or CharNgramClassifier
    texts = [transform(s.text) if transform else s.text for s in samples]
    labels = [s.label for s in samples]
    groups = [s.group for s in samples]
    languages = sorted({s.language for s in samples})

    if protocol == "random":
        splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
        splits = splitter.split(texts, labels)
    elif protocol == "source_heldout":
        n_groups = len(set(groups))
        if n_groups < folds:
            folds = max(2, n_groups)
        splits = GroupKFold(n_splits=folds).split(texts, labels, groups)
    else:
        raise ValueError(f"Unknown protocol: {protocol}")

    per_fold = []
    pooled_true: list[int] = []
    pooled_proba: list[float] = []
    for train_idx, test_idx in splits:
        y_train = [labels[i] for i in train_idx]
        if len(set(y_train)) < 2:
            continue  # cannot train on a single class
        model = make_model()
        model.fit([texts[i] for i in train_idx], y_train, languages=languages)
        proba = model.predict_proba([texts[i] for i in test_idx])
        y_test = [labels[i] for i in test_idx]
        m = fold_metrics(y_test, proba)
        m["test_groups"] = sorted({groups[i] for i in test_idx})[:8]
        m["single_class"] = len(set(y_test)) < 2
        per_fold.append(m)
        pooled_true.extend(y_test)
        pooled_proba.extend(proba)

    # Headline numbers use *pooled out-of-fold* predictions. Averaging per-fold
    # macro-F1 is misleading when a held-out fold contains one class only (e.g. a
    # pure fact-check site), where macro-F1 collapses to a meaningless 1.0.
    pooled = fold_metrics(pooled_true, pooled_proba) if pooled_true else {}
    return {
        "protocol": protocol,
        "folds_run": len(per_fold),
        "single_class_folds": sum(1 for f in per_fold if f["single_class"]),
        "accuracy": pooled.get("accuracy"),
        "macro_f1": pooled.get("macro_f1"),
        "auroc": pooled.get("auroc"),
        "ece": pooled.get("ece"),
        "worst_fold_accuracy": min((f["accuracy"] for f in per_fold), default=None),
        "per_fold": per_fold,
    }


def run_benchmark(samples: list[Sample], *, folds: int = 5, seed: int = 0) -> dict:
    """The three standard protocols plus dataset statistics."""
    n_fake = sum(s.label for s in samples)
    return {
        "dataset": {
            "n": len(samples),
            "fake": n_fake,
            "genuine": len(samples) - n_fake,
            "sources": len({s.group for s in samples}),
            "languages": sorted({s.language for s in samples}),
        },
        "random": cross_validate(samples, protocol="random", folds=folds, seed=seed),
        "source_heldout": cross_validate(samples, protocol="source_heldout", folds=folds, seed=seed),
        "cue_masked_random": cross_validate(samples, protocol="random", folds=folds, seed=seed, transform=mask_cues),
        "cue_masked_source_heldout": cross_validate(
            samples, protocol="source_heldout", folds=folds, seed=seed, transform=mask_cues
        ),
    }
