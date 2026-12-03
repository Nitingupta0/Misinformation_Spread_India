"""Hand-entered and Google Fact Check API items: valid records become items, everything else is rejected loudly."""
from __future__ import annotations

import csv
import importlib.util
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rag import curated
from rag.curated import Rejected, build_item, items_from_api_response, load_curated
from rag.evidence import is_unfit
from rag.knowledge_base import KBMatch
from rag.provenance import CURATED_TAG, FACTCHECK_API_TAG, HISTORICAL_DATASETS, IMPORT_DATASETS

ROOT = Path(__file__).resolve().parents[2]
GOOD = {
    "claim": "Government will charge a 2% fee on all online transactions from 1 December", "rating": "False",
    "url": "https://example-checker.test/fact-check/2-percent-fee", "source": "Some Checker", "date": "2026-12-01",
}


class TestBuildItem:
    def test_a_complete_record_becomes_an_item(self):
        item = build_item(tag=CURATED_TAG, headline="Fact Check: no 2% fee", language="en", **GOOD)
        assert (item.title, item.verdict, item.dataset, item.language) == (GOOD["claim"], "fake", CURATED_TAG, "en")
        assert item.date.startswith("2026-12-01") and item.url == GOOD["url"] and item.content == "Fact Check: no 2% fee"

    @pytest.mark.parametrize("change, reason", [
        ({"claim": "short"}, "claim"),
        ({"url": "pib.gov.in/x"}, "url"),
        ({"rating": "Spicy"}, "not a recognised verdict"),
        ({"date": "last tuesday"}, "date"),
        ({"source": ""}, "source"),
    ])
    def test_bad_fields_are_rejected_with_a_reason(self, change, reason):
        with pytest.raises(Rejected, match=reason):
            build_item(tag=CURATED_TAG, **{**GOOD, **change})

    def test_ratings_are_mapped_not_guessed(self):
        verdicts = {r: build_item(tag=CURATED_TAG, **{**GOOD, "rating": r}).verdict
                    for r in ("False", "Fake", "Misleading", "Partly False", "True", "No Evidence")}
        assert verdicts == {"False": "fake", "Fake": "fake", "Misleading": "misleading", "Partly False": "misleading",
                            "True": "real", "No Evidence": "unverified"}

    def test_same_source_and_url_give_the_same_id(self):
        assert build_item(tag=CURATED_TAG, **GOOD).id == build_item(tag=FACTCHECK_API_TAG, **GOOD).id


class TestLoadCurated:
    def write_csv(self, path, rows):
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(curated.FIELDS))
            writer.writeheader()
            writer.writerows(rows)

    def test_valid_rows_load_and_bad_rows_are_numbered(self, tmp_path):
        path = tmp_path / "f.csv"
        self.write_csv(path, [GOOD, {**GOOD, "url": "https://example-checker.test/other", "rating": "nonsense"},
                              {**GOOD, "claim": ""}, GOOD])
        items, problems = load_curated(path)
        assert len(items) == 1
        assert problems[0].startswith("row 3:") and "recognised verdict" in problems[0]
        assert problems[1].startswith("row 4:") and "missing claim" in problems[1]
        assert problems[2].startswith("row 5:") and "duplicate" in problems[2]

    def test_jsonl_and_json_are_read(self, tmp_path):
        import json

        (tmp_path / "f.jsonl").write_text(json.dumps(GOOD) + "\n\n", encoding="utf-8")
        (tmp_path / "f.json").write_text(json.dumps([GOOD]), encoding="utf-8")
        assert len(load_curated(tmp_path / "f.jsonl")[0]) == 1 and len(load_curated(tmp_path / "f.json")[0]) == 1

    def test_a_json_object_instead_of_a_list_is_refused(self, tmp_path):
        (tmp_path / "f.json").write_text("{}", encoding="utf-8")
        with pytest.raises(Rejected):
            load_curated(tmp_path / "f.json")


API = {"claims": [
    {"text": "Indian Army Nursing Officer recruitment notification for 8,959 vacancies", "claimDate": "2026-11-28T00:00:00Z",
     "claimReview": [{"publisher": {"name": "Factly", "site": "factly.in"}, "url": "https://factly.in/nursing-fake",
                      "title": "This notification is fake", "textualRating": "Fake", "languageCode": "en",
                      "reviewDate": "2026-12-01T10:00:00Z"}]},
    {"text": "A claim reviewed with an odd rating", "claimReview": [
        {"publisher": {"name": "X"}, "url": "https://x.test/a", "textualRating": "Spicy", "reviewDate": "2026-12-01"},
        {"publisher": {"name": "X"}, "url": "https://x.test/b", "textualRating": "Spicy", "reviewDate": "2026-12-01"}]},
    {"text": "Claim without a review date or link", "claimReview": [{"publisher": {"name": "Y"}, "textualRating": "False"}]},
    {"text": "No reviews at all"},
]}


class TestApiResponse:
    def test_maps_reviews_and_counts_what_it_skips(self):
        stats = Counter()
        items = items_from_api_response(API, stats)
        assert [(i.source_name, i.verdict, i.dataset) for i in items] == [("Factly", "fake", FACTCHECK_API_TAG)]
        assert stats["unmapped rating: spicy"] == 2
        assert sum(stats.values()) == 3

    def test_empty_response(self):
        assert items_from_api_response({}) == []

    def test_dedupe_keeps_the_first(self):
        item = items_from_api_response(API)[0]
        assert len(curated.dedupe([item, item])) == 1


class TestProvenance:
    def test_only_the_historical_datasets_can_carry_an_import_day_stamp(self):
        assert set(HISTORICAL_DATASETS) < set(IMPORT_DATASETS)
        assert CURATED_TAG in IMPORT_DATASETS and CURATED_TAG not in HISTORICAL_DATASETS

    def test_a_fresh_curated_fact_check_is_usable_evidence(self):
        now = datetime(2026, 12, 3, tzinfo=timezone.utc)
        item = build_item(tag=CURATED_TAG, **GOOD)
        match = KBMatch(title=item.title, content="", source=item.source_name, verdict=item.verdict, url=item.url,
                        language="en", rag_language_coverage="strong", similarity=0.7, dataset=CURATED_TAG,
                        date=item.date, ingested_at=(now - timedelta(hours=1)).isoformat())
        assert not is_unfit(match, now)


def test_probe_newest_age():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("probe_feeds_cli", ROOT / "scripts" / "probe_feeds.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    recent = (datetime.now(timezone.utc) - timedelta(days=3)).strftime("%a, %d %b %Y %H:%M:%S +0000")
    assert module.newest_age(["Sat, 06 Jan 2018 09:40:14 +0000", recent, "garbage"]) in (2, 3)
    assert module.newest_age(["", "garbage"]) is None
