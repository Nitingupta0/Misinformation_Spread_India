"""Char-n-gram baseline + shortcut-aware benchmark."""

from __future__ import annotations

import pytest

from ml.eval.content_benchmark import (
    Sample, cross_validate, domain_of, fold_metrics, mask_cues,
)
from models.char_ngram_classifier import CharNgramClassifier

FAKE = ["free laptops for everyone share now", "miracle cure doctors hate this", "government hides truth forward to all"]
REAL = ["parliament passes budget after debate", "court hears appeal on land dispute", "rain forecast for coastal districts"]


def _train(languages=("en",)):
    texts = (FAKE + REAL) * 10
    labels = ([1] * len(FAKE) + [0] * len(REAL)) * 10
    return CharNgramClassifier(n_features=2 ** 12).fit(texts, labels, languages=languages)


class TestClassifier:
    def test_learns_toy_task(self):
        clf = _train()
        p = clf.predict_proba(["free laptops share now", "court hears appeal"])
        assert p[0] > 0.5 > p[1]

    def test_needs_both_classes(self):
        with pytest.raises(ValueError):
            CharNgramClassifier(n_features=2 ** 10).fit(["a b", "c d"], [1, 1], languages=["en"])

    def test_untrained_raises(self):
        with pytest.raises(RuntimeError):
            CharNgramClassifier(n_features=2 ** 10).predict_proba(["x"])

    def test_language_gate(self):
        clf = _train(languages=("hi",))
        assert clf.supports("hi") and clf.supports("hi-Latn")
        assert not clf.supports("ta")
        assert clf.score("anything at all", "ta") is None
        assert clf.score("free laptops share now", "hi") is not None

    def test_save_load_roundtrip(self, tmp_path):
        clf = _train()
        path = clf.save(tmp_path / "m.joblib")
        loaded = CharNgramClassifier.load(path)
        sample = ["free laptops share now"]
        assert loaded.predict_proba(sample) == pytest.approx(clf.predict_proba(sample))
        assert loaded.metadata.languages == ["en"]

    def test_load_default_missing_is_none(self, tmp_path, monkeypatch):
        monkeypatch.setattr("models.char_ngram_classifier.DEFAULT_MODEL_PATH", tmp_path / "absent.joblib")
        assert CharNgramClassifier.load_default() is None

    def test_load_default_corrupt_is_none(self, tmp_path, monkeypatch):
        bad = tmp_path / "bad.joblib"
        bad.write_bytes(b"not a model")
        monkeypatch.setattr("models.char_ngram_classifier.DEFAULT_MODEL_PATH", bad)
        assert CharNgramClassifier.load_default() is None


class TestBenchmark:
    def test_domain_of(self):
        assert domain_of("https://hindi.boomlive.in/fact-check/x") == "boomlive.in"
        assert domain_of("https://www.thehindu.com/a") == "thehindu.com"
        assert domain_of("https://bbc.co.uk/x") == "bbc.co.uk"
        assert domain_of("tribuneindia") == "tribuneindia"

    def test_mask_cues(self):
        assert "fake" not in mask_cues("This FAKE viral claim").lower()
        assert "फैक्ट चेक" not in mask_cues("फैक्ट चेक: यह दावा गलत है")
        assert "parliament" in mask_cues("parliament passes budget")

    def test_fold_metrics_single_class_has_no_auroc(self):
        assert fold_metrics([1, 1, 1], [0.9, 0.8, 0.7])["auroc"] is None
        assert fold_metrics([0, 1], [0.1, 0.9])["auroc"] == 1.0

    def _samples(self):
        out = []
        for i in range(40):
            out.append(Sample(FAKE[i % 3] + f" {i}", 1, f"fakesite{i % 4}.in", "en"))
            out.append(Sample(REAL[i % 3] + f" {i}", 0, f"realsite{i % 4}.in", "en"))
        return out

    def test_cross_validate_both_protocols(self):
        make = lambda: CharNgramClassifier(n_features=2 ** 12)  # noqa: E731
        for protocol in ("random", "source_heldout"):
            r = cross_validate(self._samples(), protocol=protocol, folds=4, make_model=make)
            assert r["folds_run"] >= 2
            assert 0.0 <= r["accuracy"] <= 1.0

    def test_unknown_protocol(self):
        with pytest.raises(ValueError):
            cross_validate(self._samples(), protocol="nope")
