"""Bulk fact-check dataset import: verdict mapping, language, scope, dedupe, schema reuse, CLI."""

from __future__ import annotations

import asyncio
import csv
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from rag import dataset_import as di
from rag.ingester import FactCheckItem, upsert_items

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ["ID", "verifiedby", "country", "class", "title", "published_date", "country1", "article_source",
          "ref_url", "source_title", "content_text", "lang"]


def row(**over):
    base = {
        "ID": "FC1", "verifiedby": " Factly", "country": " India", "class": "FALSE",
        "title": " Hot water cures coronavirus ", "published_date": "2020/04/02 ", "country1": "",
        "article_source": "https://factly.in/a", "ref_url": "https://poynter.example/x",
        "source_title": "Does hot water cure it? - Factly", "content_text": "body text " * 40, "lang": "en",
    }
    return {**base, **over}


def write_csv(path: Path, rows: list[dict]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return path


# ------------------------------------------------------------------------------ verdicts
@pytest.mark.parametrize("raw,expected", [
    ("FALSE", "fake"), ("False", "fake"), ("  Mostly False ", "fake"), ("Pants on Fire", "fake"),
    ("Misleading", "misleading"), ("PARTLY FALSE", "misleading"), ("Mixture", "misleading"), ("Miscaptioned", "misleading"),
    ("No Evidence", "unverified"), ("Unproven", "unverified"),
    ("True", "real"), ("Mostly True", "real"), ("Correct Attribution", "real"),
    ("Explanatory", None), ("News", None), ("(Org. doesn't apply rating)", None), ("Labeled Satire", None),
    ("", None), (None, None), ("some brand new rating", None),
])
def test_map_verdict(raw, expected):
    assert di.map_verdict(raw) == expected


def test_every_mapped_verdict_is_understood_by_the_scorer():
    from rag.rag_scorer import _verdict_to_fake_score

    fake = _verdict_to_fake_score("fake")
    assert _verdict_to_fake_score("misleading") > 0.5 and fake > 0.5
    assert _verdict_to_fake_score("real") < 0.5
    assert _verdict_to_fake_score("unverified") == 0.5


# -------------------------------------------------------------------------------- sources
def test_registered_orgs_reuse_registry_credibility_and_one_display_name():
    for raw in ("BOOM FactCheck", "BOOM", " boom live "):
        key, name, cred, tier = di.source_profile(raw, default_tier=1, default_credibility=0.8)
        assert (key, name, tier) == ("fc:boom", "BOOM", 0) and cred > 0.9


def test_unregistered_org_gets_caller_defaults_and_namespaced_key():
    key, name, cred, tier = di.source_profile("Digiteye India", default_tier=1, default_credibility=0.8)
    assert key == "fc:digiteyeindia" and name == "Digiteye India" and (cred, tier) == (0.8, 1)
    assert di.source_profile("", default_tier=2, default_credibility=0.5)[0] == "fc:unknown"


# ------------------------------------------------------------------------------- language
@pytest.mark.parametrize("dataset_lang,text,expected", [
    ("en", "Is hot water a cure for coronavirus?", "en"),
    ("tl", "An English headline mislabelled as Tagalog", "en"),       # dataset label is wrong
    ("hi", "यह दावा गलत है कि गर्म पानी से कोरोना ठीक होता है", "hi"),
    ("en", "यह दावा गलत है कि गर्म पानी से कोरोना ठीक होता है", "hi"),   # script beats a wrong label
    ("ml", "Latin transliteration only", "ml"),                         # detector is blind to Malayalam
    ("ur", "Latin transliteration only", "ur"),
    ("es", "Texto en español", "es"),
    ("", "", "en"),
])
def test_resolve_language(dataset_lang, text, expected):
    assert di.resolve_language(dataset_lang, text) == expected


# ------------------------------------------------------------------------------ FakeCovid
class TestFakeCovid:
    def test_builds_items_with_provenance_and_scorer_compatible_fields(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [row()])
        (item,) = list(di.load_fakecovid(path))
        assert item.title == "Hot water cures coronavirus"
        assert item.verdict == "fake" and item.language == "en"
        assert item.source_key == "fc:factly" and item.source_name == "Factly" and item.tier == 0
        assert item.url == "https://factly.in/a" and item.dataset == "fakecovid (CC0-1.0)"
        assert item.content == "Does hot water cure it? - Factly"        # headline, not boilerplate-laden body
        assert item.date.startswith("2020-04-02")
        assert item.rag_language_coverage in {"strong", "partial", "weak", "none"}

    def test_scope_filtering(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [
            row(ID="1"),
            row(ID="2", country=" Spain", verifiedby="Maldita.es", article_source="https://maldita.example/1", lang="es"),
            row(ID="3", country=" Nepal", verifiedby="X", article_source="https://x.example/3", lang="ta",
                source_title="தவறான தகவல்", content_text="தவறான தகவல்"),
        ])
        assert len(list(di.load_fakecovid(path, scope="india"))) == 1
        assert len(list(di.load_fakecovid(path, scope="indic"))) == 2        # + the Tamil article
        assert len(list(di.load_fakecovid(path, scope="all"))) == 3
        with pytest.raises(ValueError):
            list(di.load_fakecovid(path, scope="bogus"))

    def test_skips_are_counted_with_reasons(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [
            row(ID="1"),
            row(ID="2", **{"class": "Explanatory"}, article_source="https://factly.in/b"),
            row(ID="3", article_source="", ref_url=""),
            row(ID="4", title="  "),
            row(ID="5"),                                                     # same article again
            row(ID="6", country=" Brazil", article_source="https://x.example/6"),
        ])
        stats = di.ImportStats()
        items = list(di.load_fakecovid(path, stats=stats))
        assert len(items) == 1
        assert stats.read == 6
        assert stats.skipped == {"rating is not a verdict": 1, "missing claim or link": 2, "duplicate": 1, "out of scope": 1}

    def test_ids_are_deterministic(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [row()])
        assert [i.id for i in di.load_fakecovid(path)] == [i.id for i in di.load_fakecovid(path)]

    def test_falls_back_to_reference_url(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [row(article_source="")])
        assert next(iter(di.load_fakecovid(path))).url == "https://poynter.example/x"

    def test_huge_fields_do_not_break_the_reader(self, tmp_path):
        path = write_csv(tmp_path / "fc.csv", [row(content_text="x" * 500_000)])
        assert len(list(di.load_fakecovid(path))) == 1


# ---------------------------------------------------------------------------- Hindi data
class TestHindi:
    def test_row_to_item(self):
        item = di.hindi_row_to_item({"URL": "https://hindi.boomlive.in/fact-check/x-1", "Title": "यह फोटो तमिलनाडु की नहीं है",
                                     "Summary": "सार " * 50, "dates": "2021-02-15 17:04:33+05:30"})
        assert item.verdict == "fake" and item.language == "hi" and item.source_key == "fc:boom" and item.tier == 0
        assert item.date.startswith("2021-02-15") and item.dataset == "hindi-fake-news (MIT)"

    def test_unrecognised_outlet_and_bad_rows_are_skipped_not_guessed(self):
        stats = di.ImportStats()
        assert di.hindi_row_to_item({"URL": "https://random-blog.example/p", "Title": "t"}, stats) is None
        assert di.hindi_row_to_item({"URL": "not a url", "Title": "t"}, stats) is None
        assert di.hindi_row_to_item({"URL": "https://aajtak.in/x", "Title": "nan"}, stats) is None
        assert sum(stats.skipped.values()) == 3

    def test_workbook_duplicates_are_collapsed(self, tmp_path):
        openpyxl = pytest.importorskip("openpyxl")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Unnamed: 0", "URL", "Title", "Authors", "Summary", "Keywords", "dates"])
        for _ in range(5):                                                   # the real file repeats articles ~200x
            ws.append([0, "https://www.vishvasnews.com/viral/fact-check-a/", "फैक्ट चेक: झूठा दावा", "a", "सार", "k", "2021-01-01 10:00:00"])
        ws.append([1, "https://www.vishvasnews.com/viral/fact-check-b/", "फैक्ट चेक: दूसरा दावा", "a", "सार", "k", "2021-01-02 10:00:00"])
        wb.save(tmp_path / "fake.xlsx")
        stats = di.ImportStats()
        items = list(di.load_hindi(tmp_path, stats=stats))
        assert len(items) == 2 and stats.read == 6 and stats.skipped["duplicate"] == 4


def test_benchmark_loader_dedupes_by_url(tmp_path):
    pytest.importorskip("pandas")
    openpyxl = pytest.importorskip("openpyxl")
    from ml.eval.content_benchmark import load_hindi_dataset

    for name, label_rows in (("fake.xlsx", 4), ("authentic.xlsx", 2)):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["URL", "Title", "Summary"])
        for _ in range(label_rows):
            ws.append([f"https://hindi.example/{name}", f"शीर्षक {name}", "सार"])
        wb.save(tmp_path / name)
    assert len(load_hindi_dataset(tmp_path)) == 2                            # one per distinct article


# ------------------------------------------------------------------------- summary/dedupe
def make_item(i, **over) -> FactCheckItem:
    base = {
        "id": f"{i:016x}", "title": f"claim {i}", "content": "c", "url": f"https://x.example/{i}", "source_key": "fc:t",
        "source_name": "T", "verdict": "fake", "language": "en", "rag_language_coverage": "strong", "credibility": 0.8,
        "tier": 1, "date": "2020-01-01T00:00:00+00:00",
    }
    return FactCheckItem(**{**base, **over})


def test_dedupe_and_summarize():
    items = [make_item(1), make_item(1), make_item(2, language="ta", verdict="misleading", dataset="d")]
    unique = di.dedupe(items)
    assert [i.id for i in unique] == [f"{1:016x}", f"{2:016x}"]
    s = di.summarize(unique)
    assert s["items"] == 2 and s["by_verdict"] == {"fake": 1, "misleading": 1} and s["indic_language_items"] == 1


# --------------------------------------------------------------------- Qdrant (fakes only)
class FakeClient:
    def __init__(self):
        self.points, self.created, self.upserts = [], False, 0

    async def get_collections(self):
        return SimpleNamespace(collections=[])

    async def create_collection(self, **_kwargs):
        self.created = True

    async def upsert(self, collection_name, points):
        from qdrant_client.http.models import UpdateStatus

        self.upserts += 1
        self.points.extend(points)
        return SimpleNamespace(status=UpdateStatus.COMPLETED)


class FakeModel:
    def encode(self, texts, show_progress_bar=False):
        return np.ones((len(texts), 384), dtype=float)


def test_upsert_in_batches_reuses_the_production_schema():
    client, progress = FakeClient(), []
    items = [make_item(i, dataset="fakecovid (CC0-1.0)") for i in range(1, 6)]
    written = asyncio.run(di.upsert_in_batches(client, FakeModel(), items, batch_size=2,
                                               progress=lambda done, total, ok: progress.append((done, total, ok))))
    assert written == 5 and client.created and client.upserts == 3
    assert progress[-1] == (5, 5, 5)
    payload = client.points[0].payload
    assert payload["verdict"] == "fake" and payload["dataset"] == "fakecovid (CC0-1.0)"
    assert {"title", "content", "source", "source_name", "url", "date", "language", "rag_language_coverage",
            "topic_tags", "credibility", "tier", "ingested_at"} <= set(payload)


def test_ids_make_reimport_idempotent():
    a, b = FakeClient(), FakeClient()
    items = [make_item(1), make_item(2)]
    asyncio.run(di.upsert_in_batches(a, FakeModel(), items))
    asyncio.run(di.upsert_in_batches(b, FakeModel(), items))
    assert [p.id for p in a.points] == [p.id for p in b.points]               # same ids -> overwrite, not duplicate


def test_live_items_do_not_get_a_dataset_field():
    client = FakeClient()
    asyncio.run(upsert_items(client, FakeModel(), [make_item(1)]))
    assert "dataset" not in client.points[0].payload


# ------------------------------------------------------------------------------------ CLI
def _cli():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("ingest_datasets_cli", ROOT / "scripts" / "ingest_datasets.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


def test_cli_dry_run_reports_and_exports(tmp_path, monkeypatch, capsys):
    (tmp_path / "fakecovid").mkdir()
    write_csv(tmp_path / "fakecovid" / "FakeCovid_July2020.csv", [row(), row(ID="2", article_source="https://factly.in/b")])
    out = tmp_path / "preview.jsonl"
    monkeypatch.setattr(sys, "argv", ["ingest", "--datasets", "fakecovid", "--data-root", str(tmp_path),
                                      "--dry-run", "--export", str(out)])
    _cli().main()
    text = capsys.readouterr().out
    assert "2 fact-check items ready" in text and "nothing embedded or stored" in text
    lines = out.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2 and json.loads(lines[0])["dataset"] == "fakecovid (CC0-1.0)"


def test_cli_missing_data_names_the_fix(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["ingest", "--datasets", "fakecovid", "--data-root", str(tmp_path), "--dry-run"])
    with pytest.raises(SystemExit) as exc:
        _cli().main()
    assert "fetch_datasets.py fakecovid" in str(exc.value)


def test_cli_limit_caps_items(tmp_path, monkeypatch, capsys):
    (tmp_path / "fakecovid").mkdir()
    write_csv(tmp_path / "fakecovid" / "FakeCovid_July2020.csv",
              [row(ID=str(n), article_source=f"https://factly.in/{n}") for n in range(5)])
    monkeypatch.setattr(sys, "argv", ["ingest", "--datasets", "fakecovid", "--data-root", str(tmp_path), "--dry-run", "--limit", "3"])
    _cli().main()
    assert "3 fact-check items ready" in capsys.readouterr().out
