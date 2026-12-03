"""scripts/eval_retrieval.py: the rank metrics, the pair loader and the evaluator (no model needed)."""
from __future__ import annotations

import csv
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def ev():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("eval_retrieval_cli", ROOT / "scripts" / "eval_retrieval.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    return module


class TestRetrievalMetrics:
    def test_a_perfect_model_scores_one_everywhere(self, ev):
        m = ev.retrieval_metrics(np.eye(10))
        assert (m["recall@1"], m["recall@5"], m["mrr"], m["auroc"]) == (1.0, 1.0, 1.0, 1.0)
        assert m["n"] == 10 and m["chance@1"] == 0.1

    def test_a_model_that_ranks_the_right_text_last_scores_zero(self, ev):
        sims = 1.0 - np.eye(6)
        m = ev.retrieval_metrics(sims)
        assert m["recall@1"] == 0.0 and m["auroc"] == 0.0
        assert m["mrr"] == pytest.approx(1 / 6, abs=1e-3)

    def test_a_model_that_cannot_tell_texts_apart_sits_at_chance_not_at_perfect(self, ev):
        """Every score identical (the 'collapse'): the right text is no better than any other."""
        m = ev.retrieval_metrics(np.full((20, 20), 0.9))
        assert m["auroc"] == 0.5
        assert m["recall@1"] == 0.0           # ties share the middle rank, so it is never counted as 'first'
        assert m["recall@5"] == 0.0

    def test_scale_does_not_matter(self, ev):
        rng = np.random.default_rng(1)
        sims = rng.normal(size=(30, 30)) + 3 * np.eye(30)
        squeezed = 0.80 + 0.05 * (sims - sims.min()) / (sims.max() - sims.min())    # e5-style compressed band
        assert ev.retrieval_metrics(sims) == ev.retrieval_metrics(squeezed)

    def test_ranks_are_computed_per_query(self, ev):
        sims = np.array([[0.9, 0.1, 0.2], [0.8, 0.5, 0.1], [0.1, 0.2, 0.7]])   # query 1's right text is 2nd best
        m = ev.retrieval_metrics(sims)
        assert m["recall@1"] == pytest.approx(2 / 3, abs=1e-3)
        assert m["recall@5"] == 1.0
        assert m["mrr"] == pytest.approx((1 + 0.5 + 1) / 3, abs=1e-3)

    @pytest.mark.parametrize("bad", [np.zeros((1, 1)), np.zeros((2, 3)), np.zeros(4), np.zeros((0, 0))])
    def test_degenerate_input_returns_none(self, ev, bad):
        assert ev.retrieval_metrics(bad) is None


class TestStripSiteSuffix:
    @pytest.mark.parametrize("raw, expected", [
        ("ஆக்டோபஸ் சாப்பிடும் இந்த பெண் சீனாவை சேர்ந்தவரா? உண்மை அறிவோம்! | FactCrescendo | The leading fact-checking website in India",
         "ஆக்டோபஸ் சாப்பிடும் இந்த பெண் சீனாவை சேர்ந்தவரா? உண்மை அறிவோம்!"),
        ("Fact Check:मुंबई के NSCI क्वारेंटीन सेंटर का वीडियो त्रिपुरा का है - Vishvas News",
         "Fact Check:मुंबई के NSCI क्वारेंटीन सेंटर का वीडियो त्रिपुरा का है"),
        ("A headline with no site name at all", "A headline with no site name at all"),
        ("Short - Site Name", "Short - Site Name"),            # never strips down to nothing useful
    ])
    def test_strips_only_trailing_site_names(self, ev, raw, expected):
        assert ev.strip_site_suffix(raw) == expected


def _write_csv(path: Path, rows: list[dict]) -> None:
    fields = ["title", "source_title", "lang", "country"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({"country": "India", **row})


class TestLoadPairs:
    def rows(self):
        return [
            {"title": "Claim that onions cure the virus", "source_title": "प्याज खाने से कोरोना ठीक नहीं होता", "lang": "hi"},
            {"title": "Claim that onions cure the virus", "source_title": "प्याज खाने से कोरोना ठीक नहीं होता", "lang": "hi"},
            {"title": "Video shows a lockdown protest crowd", "source_title": "लॉकडाउन में भीड़ का वीडियो पुराना है", "lang": "hi"},
            {"title": "Short", "source_title": "प्याज", "lang": "hi"},
            {"title": "Same text in both columns here", "source_title": "Same text in both columns here", "lang": "en"},
            {"title": "A different English claim about masks", "source_title": "Masks do not reduce oxygen, doctors explain", "lang": "en"},
            {"title": "A claim about a spanish headline here", "source_title": "Detector a video falso que dice algo", "lang": "es"},
        ]

    def test_filters_duplicates_short_identical_and_other_languages(self, ev, tmp_path):
        csv_path = tmp_path / "fc.csv"
        _write_csv(csv_path, self.rows())
        pairs = ev.load_pairs(csv_path, languages=("en", "hi"), per_language=10)
        assert len(pairs["hi"]) == 2                       # duplicate headline and 'Short' dropped
        assert len(pairs["en"]) == 1                       # identical claim/headline row and the es row dropped
        assert all(len(claim) >= 15 and len(headline) >= 15 for items in pairs.values() for claim, headline in items)

    def test_caps_per_language_and_is_deterministic(self, ev, tmp_path):
        rows = [{"title": f"Distinct English claim number {i}", "source_title": f"प्याज खबर संख्या {i} पूरी जानकारी", "lang": "hi"}
                for i in range(40)]
        csv_path = tmp_path / "fc.csv"
        _write_csv(csv_path, rows)
        first = ev.load_pairs(csv_path, languages=("hi",), per_language=7, seed=3)
        again = ev.load_pairs(csv_path, languages=("hi",), per_language=7, seed=3)
        assert len(first["hi"]) == 7 and first == again


class TestEvaluateAndTable:
    def test_evaluate_uses_prefixes_and_scores_each_language(self, ev):
        seen = []

        def encode(texts):
            seen.extend(texts)
            vectors = np.zeros((len(texts), 4))
            for i, text in enumerate(texts):
                vectors[i, int(text.split()[-1]) % 4] = 1.0     # the trailing number picks the axis
            return vectors

        pairs = {"hi": [(f"claim {i}", f"headline {i}") for i in range(4)], "ta": [("only one pair here", "x")]}
        out = ev.evaluate(encode, pairs, query_prefix="query: ", passage_prefix="passage: ")
        assert out["ta"] is None
        assert out["hi"]["recall@1"] == 1.0
        assert "query: claim 0" in seen and "passage: headline 0" in seen

    def test_table_lists_every_language_and_flags_missing_ones(self, ev):
        table = ev.format_table({"hi": ev.retrieval_metrics(np.eye(5)), "ta": None}, "demo-model")
        assert "demo-model" in table and "hi" in table and "not enough pairs" in table
