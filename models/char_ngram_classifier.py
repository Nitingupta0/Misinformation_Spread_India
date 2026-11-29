"""
Character n-gram baseline classifier used by the content benchmark.

Design notes
------------
* **Script-agnostic.** Features are hashed *character* n-grams, so Devanagari,
  Bengali, Tamil, Telugu etc. work without a tokenizer and without downloading
  any model weights. (The project bans word-level TF-IDF for *deduplication*
  because whitespace tokenisation fails on Indic scripts; character n-grams
  do not have that problem.)
* **Language-gated.** A model records the languages it was trained on and
  refuses to score anything else (``supports``). A Hindi model must never
  produce a confident score for a Tamil claim.
* **Benchmark baseline, not the live scorer.** The production content classifier
  is ``models/content_classifier.py`` (multilingual embeddings). This model is
  dependency-light (scikit-learn only), so it is used to run the held-out-source
  benchmark in ``ml/eval/content_benchmark.py`` anywhere, including CI.
* **Trusted files only.** Models are stored with ``joblib`` (pickle). Only load
  files you trained yourself or obtained from a source you trust.
"""

from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterable, Optional, Sequence

logger = logging.getLogger(__name__)

DEFAULT_MODEL_PATH = Path(os.getenv("CHAR_NGRAM_MODEL_PATH", "models/trained/char_ngram_classifier.joblib"))
MODEL_FORMAT_VERSION = 1


@dataclass
class ClassifierMetadata:
    """Provenance stored next to the weights so a model can never be mistaken for another."""
    languages: list[str]
    n_train: int
    n_features: int
    ngram_range: tuple[int, int]
    datasets: list[str] = field(default_factory=list)
    notes: str = ""
    format_version: int = MODEL_FORMAT_VERSION


class CharNgramClassifier:
    """Binary classifier: P(text is fake/misleading)."""

    def __init__(
        self,
        *,
        n_features: int = 2 ** 18,
        ngram_range: tuple[int, int] = (2, 5),
        C: float = 1.0,
        random_state: int = 0,
    ) -> None:
        from sklearn.feature_extraction.text import HashingVectorizer, TfidfTransformer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        self.n_features = n_features
        self.ngram_range = ngram_range
        self._pipeline = make_pipeline(
            HashingVectorizer(
                analyzer="char_wb",
                ngram_range=ngram_range,
                n_features=n_features,
                alternate_sign=False,
                norm=None,
                lowercase=True,
            ),
            TfidfTransformer(sublinear_tf=True),
            LogisticRegression(C=C, class_weight="balanced", max_iter=1000,
                               solver="liblinear", random_state=random_state),
        )
        self.metadata: Optional[ClassifierMetadata] = None

    # ------------------------------------------------------------------ training
    def fit(
        self,
        texts: Sequence[str],
        labels: Sequence[int],
        *,
        languages: Iterable[str],
        datasets: Iterable[str] = (),
        notes: str = "",
    ) -> "CharNgramClassifier":
        """Train on ``texts`` with ``labels`` (1 = fake, 0 = genuine)."""
        if len(texts) != len(labels):
            raise ValueError("texts and labels must be the same length")
        if len(set(labels)) < 2:
            raise ValueError("Need both classes to train a classifier")
        self._pipeline.fit(list(texts), list(labels))
        self.metadata = ClassifierMetadata(
            languages=sorted(set(languages)),
            n_train=len(texts),
            n_features=self.n_features,
            ngram_range=tuple(self.ngram_range),
            datasets=list(datasets),
            notes=notes,
        )
        return self

    # ----------------------------------------------------------------- inference
    def supports(self, language: Optional[str]) -> bool:
        """True only for languages this model was trained on."""
        if self.metadata is None or not language:
            return False
        return language.split("-")[0] in self.metadata.languages

    def predict_proba(self, texts: Sequence[str]) -> list[float]:
        """P(fake) for each text."""
        if self.metadata is None:
            raise RuntimeError("Classifier is not trained")
        return [float(p) for p in self._pipeline.predict_proba(list(texts))[:, 1]]

    def score(self, text: str, language: Optional[str] = None) -> Optional[float]:
        """P(fake) for one text, or ``None`` if the language is unsupported."""
        if language is not None and not self.supports(language):
            return None
        return self.predict_proba([text])[0]

    # --------------------------------------------------------------- persistence
    def save(self, path: Path | str = DEFAULT_MODEL_PATH) -> Path:
        import joblib

        if self.metadata is None:
            raise RuntimeError("Cannot save an untrained classifier")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipeline": self._pipeline, "metadata": asdict(self.metadata)}, path)
        return path

    @classmethod
    def load(cls, path: Path | str = DEFAULT_MODEL_PATH) -> "CharNgramClassifier":
        import joblib

        payload = joblib.load(Path(path))  # trusted local artifact — see module docstring
        meta = payload["metadata"]
        if meta.get("format_version") != MODEL_FORMAT_VERSION:
            raise ValueError(f"Unsupported model format: {meta.get('format_version')}")
        meta["ngram_range"] = tuple(meta["ngram_range"])
        obj = cls(n_features=meta["n_features"], ngram_range=meta["ngram_range"])
        obj._pipeline = payload["pipeline"]
        obj.metadata = ClassifierMetadata(**meta)
        return obj

    @classmethod
    def load_default(cls) -> Optional["CharNgramClassifier"]:
        """Load the default model if present; ``None`` (never an exception) otherwise."""
        if not DEFAULT_MODEL_PATH.exists():
            return None
        try:
            return cls.load(DEFAULT_MODEL_PATH)
        except Exception as exc:  # corrupt / incompatible file must not break scoring
            logger.warning("Could not load content classifier (%s); using heuristic", exc)
            return None
