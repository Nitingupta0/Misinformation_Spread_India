"""KB diagnostics: the explain mirror matches the real scorer; safe removal of imported points; cleanup."""

from __future__ import annotations

import asyncio
import importlib.util
import os
import stat
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from config.settings import RAG_HIGH_SIM, RAG_LOW_SIM
from rag import diagnostics as diag
from rag.dataset_import import FAKECOVID_TAG, HINDI_TAG, IMPORT_DATASETS
from rag.knowledge_base import KBMatch, KnowledgeBase
from rag.rag_scorer import RAGScorer

ROOT = Path(__file__).resolve().parents[2]


def match(sim, verdict="fake", dataset="", title="t", date=None) -> KBMatch:
    """Dated recently by default: an undated bulk-imported point counts as old (rag.evidence)."""
    return KBMatch(title=title, content="", source="s", verdict=verdict, url="u", language="en",
                   rag_language_coverage="strong", similarity=sim, dataset=dataset,
                   date=date if date is not None else (datetime.now(timezone.utc) - timedelta(days=30)).isoformat())


# ------------------------------------------------------------------------------ decide()
class TestDecide:
    def test_no_matches(self):
        d = diag.decide([], llm_available=False)
        assert d.band == "no-match" and d.verdict is None

    def test_below_low_threshold_gives_no_signal(self):
        assert diag.decide([match(RAG_LOW_SIM - 0.01)], llm_available=False).band == "none"

    def test_high_similarity_uses_the_matched_verdict_directly(self):
        assert diag.decide([match(RAG_HIGH_SIM + 0.01, "fake")], llm_available=True).verdict == "FAKE"
        assert diag.decide([match(RAG_HIGH_SIM + 0.01, "real")], llm_available=True).verdict == "REAL"

    def test_ambiguous_band_with_llm_is_not_guessed(self):
        d = diag.decide([match(0.6)], llm_available=True)
        assert d.band == "ambiguous" and d.verdict is None

    @pytest.mark.parametrize("sim", [RAG_LOW_SIM, 0.5, 0.7, 0.9])
    def test_without_an_llm_any_ambiguous_match_simply_copies_the_top_verdict(self, sim):
        """Why a bigger KB can change verdicts. 0.5 + (0.9 - 0.5) * sim exceeds the 0.6 FAKE threshold for
        any sim > 0.25, so inside the ambiguous band (>= 0.40) the "blend toward uncertainty" never lands on
        UNVERIFIED: a loosely related debunk makes the claim FAKE, a loosely related 'real' makes it REAL."""
        assert diag.decide([match(sim, "fake")], llm_available=False).verdict == "FAKE"
        assert diag.decide([match(sim, "misleading")], llm_available=False).verdict == "FAKE"
        assert diag.decide([match(sim, "real")], llm_available=False).verdict == "REAL"
        assert diag.decide([match(sim, "unverified")], llm_available=False).verdict == "UNVERIFIED"

    @pytest.mark.parametrize("sim", [0.2, 0.40, 0.41, 0.5, 0.6, 0.7, 0.85, 0.92, 0.93, 0.99])
    @pytest.mark.parametrize("verdict", ["fake", "misleading", "real", "unverified"])
    def test_mirror_agrees_with_the_real_scorer(self, monkeypatch, sim, verdict):
        """If rag_scorer's logic changes, this fails until diagnostics.decide is updated to match."""
        class StubKB:
            async def search(self, _vector, top_k=5):
                return [match(sim, verdict)]

        async def fake_embed(_title, _content=""):
            return [0.0] * 384

        monkeypatch.setattr("rag.rag_scorer.embed_claim", fake_embed)
        monkeypatch.setattr("rag.rag_scorer.RAG_ENABLED", True)
        monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", None, raising=False)

        real = asyncio.run(RAGScorer(kb=StubKB()).score("some claim", ""))
        mirror = diag.decide([match(sim, verdict)], llm_available=False)
        if real is None:
            assert mirror.verdict is None
        else:
            assert (mirror.verdict, round(mirror.fake_score, 6)) == (real.verdict, round(real.fake_score, 6))


# ---------------------------------------------------------------------------- explain()
class TestExplain:
    def test_imported_point_that_flips_the_verdict_is_identified(self):
        matches = [match(0.62, "fake", dataset=FAKECOVID_TAG, title="imported debunk"),
                   match(0.45, "real", title="live item")]
        result = diag.explain(matches, llm_available=False)
        assert result["with_all_points"].verdict == "FAKE"
        assert result["ignoring_imported"].verdict == "REAL"
        assert result["imported_changes_verdict"] is True and result["imported_in_matches"] == 1
        assert result["with_all_points"].top.dataset == FAKECOVID_TAG

    def test_no_imported_points_means_no_change(self):
        result = diag.explain([match(0.6, "fake")], llm_available=False)
        assert result["imported_changes_verdict"] is False and result["imported_in_matches"] == 0

    def test_without_imported_keeps_live_items_only(self):
        kept = diag.without_imported([match(0.9, dataset=HINDI_TAG), match(0.8)])
        assert [m.dataset for m in kept] == [""]


# ------------------------------------------------------------- provenance reaches KBMatch
def test_knowledge_base_search_carries_dataset_provenance():
    hit = lambda payload, score: SimpleNamespace(payload=payload, score=score)  # noqa: E731

    class FakeQdrant:
        async def query_points(self, **_kwargs):
            return SimpleNamespace(points=[hit({"title": "a", "dataset": FAKECOVID_TAG, "verdict": "fake"}, 0.7),
                                           hit({"title": "b", "verdict": "real"}, 0.5)])

    kb = KnowledgeBase()
    kb._client = FakeQdrant()
    matches = asyncio.run(kb.search([0.0] * 384))
    assert [m.dataset for m in matches] == [FAKECOVID_TAG, ""]


# -------------------------------------------------------------- remove only imported points
def _load(name):
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location(f"{name}_cli", ROOT / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


class RecordingQdrant:
    instances: list = []

    def __init__(self, url=None):
        self.url, self.deleted, self.total, self.imported = url, None, 1000, 40
        RecordingQdrant.instances.append(self)

    async def count(self, collection_name, count_filter=None, exact=True):
        return SimpleNamespace(count=self.imported if count_filter is not None else self.total)

    async def delete(self, collection_name, points_selector):
        self.deleted = points_selector
        self.total -= self.imported

    async def close(self):
        pass


@pytest.fixture
def recording_qdrant(monkeypatch):
    qdrant = pytest.importorskip("qdrant_client")
    RecordingQdrant.instances.clear()
    monkeypatch.setattr(qdrant, "AsyncQdrantClient", RecordingQdrant)
    return RecordingQdrant


class TestRemoveImported:
    def test_deletes_only_points_tagged_by_this_importer(self, recording_qdrant, capsys):
        cli = _load("ingest_datasets")
        asyncio.run(cli.remove_imported("http://x", dry_run=False))
        client = recording_qdrant.instances[-1]
        condition = client.deleted.filter.must[0]
        assert condition.key == "dataset"                                     # never a blanket delete
        assert set(condition.match.any) == set(IMPORT_DATASETS)
        out = capsys.readouterr().out
        assert "40 were written by this importer" in out and "960 remain" in out
        assert "Live-ingested points were not touched" in out

    def test_dry_run_counts_but_never_deletes(self, recording_qdrant, capsys):
        cli = _load("ingest_datasets")
        asyncio.run(cli.remove_imported("http://x", dry_run=True))
        assert recording_qdrant.instances[-1].deleted is None
        assert "nothing deleted" in capsys.readouterr().out

    def test_nothing_to_remove(self, recording_qdrant, capsys):
        cli = _load("ingest_datasets")
        original = recording_qdrant.__init__

        def empty(self, url=None):
            original(self, url)
            self.imported = 0

        recording_qdrant.__init__ = empty
        try:
            asyncio.run(cli.remove_imported("http://x", dry_run=False))
        finally:
            recording_qdrant.__init__ = original
        assert recording_qdrant.instances[-1].deleted is None
        assert "Nothing to remove" in capsys.readouterr().out

    def test_cli_flag_routes_to_removal(self, recording_qdrant, monkeypatch, capsys):
        cli = _load("ingest_datasets")
        monkeypatch.setattr(sys, "argv", ["ingest", "--remove-imported", "--dry-run", "--qdrant-url", "http://q:6333"])
        cli.main()
        assert recording_qdrant.instances[-1].url == "http://q:6333"
        assert "nothing deleted" in capsys.readouterr().out


# ------------------------------------------------------- Windows-safe cleanup of git checkouts
def test_remove_tree_handles_read_only_files(tmp_path):
    fetch = _load("fetch_datasets")
    tree = tmp_path / "repo" / ".git" / "objects"
    tree.mkdir(parents=True)
    locked = tree / "pack.idx"
    locked.write_text("x")
    os.chmod(locked, stat.S_IREAD)                                            # what git does; blocks rmtree on Windows
    fetch._remove_tree(tmp_path / "repo")
    assert not (tmp_path / "repo").exists()
    fetch._remove_tree(tmp_path / "does-not-exist")                           # no error when absent
