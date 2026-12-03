"""Old, merely related fact-checks must not be cited as evidence about a fresh article (rag.evidence)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from api.serializers import to_public
from config.settings import RAG_HIGH_SIM, RAG_STALE_AFTER_DAYS, RAG_STALE_MIN_SIM
from models.detector import ContentScorer, DetectionResult
from rag import diagnostics as diag
from rag import evidence
from rag.knowledge_base import KBMatch
from rag.provenance import CURATED_TAG, FACTCHECK_API_TAG, HINDI_TAG
from rag.rag_scorer import RAGScorer, RAGVerdict

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def iso(days_ago: int) -> str:
    return (NOW - timedelta(days=days_ago)).isoformat()


def match(sim, verdict="fake", date="", title="A fact-check", dataset="", ingested_at="") -> KBMatch:
    return KBMatch(title=title, content="body", source="Some Checker", verdict=verdict, url="https://x.test/a",
                   language="en", rag_language_coverage="strong", similarity=sim, date=date, dataset=dataset,
                   ingested_at=ingested_at)


class TestAge:
    def test_whole_days(self):
        assert evidence.age_days(iso(400), NOW) == 400

    @pytest.mark.parametrize("raw", ["", None, "not a date", "2018-13-45"])
    def test_unknown_or_unreadable_is_none(self, raw):
        assert evidence.age_days(raw, NOW) is None

    def test_naive_and_z_dates_are_read_as_utc(self):
        assert evidence.age_days("2026-11-23T00:00:00", NOW) == 10
        assert evidence.age_days("2026-11-23T00:00:00Z", NOW) == 10

    def test_rfc2822_dates_are_read(self):
        assert evidence.age_days("Sat, 06 Jan 2018 09:40:14 +0000", NOW) == (NOW - datetime(2018, 1, 6, 9, 40, 14, tzinfo=timezone.utc)).days
        assert evidence.age_days("Wed, 10 Apr 2019 16:33:09 GMT", NOW) > 2700

    def test_to_iso_normalises_or_falls_back(self):
        assert evidence.to_iso("Sat, 06 Jan 2018 09:40:14 +0000") == "2018-01-06T09:40:14+00:00"
        assert evidence.to_iso("2021-02-15 17:04:33+05:30") == "2021-02-15T11:34:33+00:00"
        assert evidence.to_iso("garbage", default="fallback") == "fallback"
        assert evidence.to_iso(None) == ""

    def test_future_dates_do_not_go_negative(self):
        assert evidence.age_days(iso(-5), NOW) == 0


class TestUnfit:
    def test_a_2018_match_that_is_only_related_is_unfit(self):
        """The reported case: a fresh article cited against an unrelated 2018 fact-check."""
        assert evidence.is_unfit(match(0.62, date="2018-05-01T00:00:00+00:00"), NOW)

    def test_an_old_near_identical_match_stays_usable(self):
        """A hoax that keeps circulating looks the same years later, so the old debunk still applies."""
        assert not evidence.is_unfit(match(RAG_STALE_MIN_SIM + 0.01, date="2018-05-01T00:00:00+00:00"), NOW)

    def test_a_recent_related_match_stays_usable(self):
        assert not evidence.is_unfit(match(0.55, date=iso(30)), NOW)

    def test_undated_live_item_is_not_held_against_a_match(self):
        assert not evidence.is_unfit(match(0.55, date=""), NOW)

    def test_undated_bulk_imported_item_is_treated_as_old(self):
        """Imported datasets are historical; an item without a date must not be assumed fresh."""
        assert evidence.is_unfit(match(0.55, date="", dataset=HINDI_TAG), NOW)
        assert not evidence.is_unfit(match(0.85, date="", dataset=HINDI_TAG), NOW)

    def test_import_day_stamp_on_an_imported_item_counts_as_undated(self):
        """The old importer wrote 'now' for missing dates; the dashboard then showed 2026-12-03 for old items."""
        stamped = match(0.55, date="2026-12-03T10:00:00+00:00", dataset=HINDI_TAG,
                        ingested_at="2026-12-03T10:00:05+00:00")
        assert evidence.trusted_date(stamped) == "" and evidence.is_unfit(stamped, NOW)
        assert evidence.describe(stamped, NOW)["date"] is None

    @pytest.mark.parametrize("tag", [CURATED_TAG, FACTCHECK_API_TAG])
    def test_curated_and_api_items_published_today_are_genuinely_fresh(self, tag):
        """Only the historical bulk datasets can carry an import-day stamp; a fact-check from yesterday is real."""
        fresh = match(0.55, date="2026-12-03T08:00:00+00:00", dataset=tag, ingested_at="2026-12-03T10:00:00+00:00")
        assert evidence.trusted_date(fresh) != "" and not evidence.is_unfit(fresh, NOW)

    def test_a_live_item_published_the_day_it_was_ingested_is_genuinely_fresh(self):
        live = match(0.55, date="2026-12-03T10:00:00+00:00", ingested_at="2026-12-03T10:05:00+00:00")
        assert evidence.trusted_date(live) != "" and not evidence.is_unfit(live, NOW)

    def test_rss_style_dates_are_read(self):
        """Live feeds store 'Sat, 06 Jan 2018 09:40:14 +0000'; this used to parse as unknown and bypass the rule."""
        rss = match(0.69, date="Sat, 06 Jan 2018 09:40:14 +0000")
        assert evidence.age_days(rss.date, NOW) > 3000
        assert evidence.is_unfit(rss, NOW)

    def test_boundary_is_strictly_older_than_the_limit(self):
        assert not evidence.is_unfit(match(0.5, date=iso(RAG_STALE_AFTER_DAYS)), NOW)
        assert evidence.is_unfit(match(0.5, date=iso(RAG_STALE_AFTER_DAYS + 1)), NOW)

    def test_the_rule_can_be_switched_off(self):
        old = match(0.5, date="2018-05-01T00:00:00+00:00")
        assert not evidence.is_unfit(old, NOW, stale_after_days=0)

    def test_usable_matches_filters_and_keeps_order(self):
        keep_a, drop, keep_b = match(0.9, date=iso(2000)), match(0.5, date=iso(2000)), match(0.45, date=iso(10))
        assert evidence.usable_matches([keep_a, drop, keep_b], NOW) == [keep_a, keep_b]


class TestRelevanceAndDescription:
    def test_only_near_exact_matches_are_direct(self):
        assert evidence.relevance(RAG_HIGH_SIM + 0.01) == "direct"
        assert evidence.relevance(RAG_HIGH_SIM) == "related"
        assert evidence.relevance(0.6) == "related"

    def test_describe_reports_what_a_client_needs_to_judge_the_evidence(self):
        info = evidence.describe(match(0.7134, date=iso(800)), NOW)
        assert info == {"similarity": 0.713, "date": iso(800), "age_days": 800, "relevance": "related"}


# ------------------------------------------------------------------ scorer + mirror
def _score(monkeypatch, matches, groq_key=None):
    class StubKB:
        async def search(self, _vector, top_k=5):
            return matches

    async def fake_embed(_title, _content=""):
        return [0.0] * 384

    monkeypatch.setattr("rag.rag_scorer.embed_claim", fake_embed)
    monkeypatch.setattr("rag.rag_scorer.RAG_ENABLED", True)
    monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", groq_key, raising=False)
    return asyncio.run(RAGScorer(kb=StubKB()).score("a fresh article about a new event", ""))


OLD = "2018-05-01T00:00:00+00:00"


def recent(days: int = 30) -> str:
    """A date relative to the real clock: RAGScorer uses today's date, so fixed 'recent' dates would age out."""
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()


class TestScorer:
    def test_old_related_fact_check_gives_no_rag_signal(self, monkeypatch):
        assert _score(monkeypatch, [match(0.62, date=OLD)]) is None

    def test_old_related_fact_check_is_not_shown_to_the_llm_either(self, monkeypatch):
        called = []

        async def spy(self, *_a, **_k):
            called.append(1)
            return ("FAKE", 0.9)

        monkeypatch.setattr(RAGScorer, "_ask_groq", spy)
        assert _score(monkeypatch, [match(0.62, date=OLD)], groq_key="k") is None
        assert called == []

    def test_a_fresher_relevant_match_is_used_when_an_old_one_is_dropped(self, monkeypatch):
        recent_new = recent(30)
        result = _score(monkeypatch, [match(0.62, date=OLD, title="old"), match(0.72, date=recent_new, title="new")])
        assert result is not None and result.matched_title == "new"
        assert result.matched_date == recent_new

    def test_old_near_identical_match_still_counts(self, monkeypatch):
        result = _score(monkeypatch, [match(0.86, date=OLD)])
        assert result is not None and result.verdict == "FAKE" and result.matched_date == OLD

    def test_undated_matches_behave_as_before(self, monkeypatch):
        result = _score(monkeypatch, [match(0.62)])
        assert result is not None and result.verdict == "FAKE" and result.matched_date is None

    @pytest.mark.parametrize("sim", [0.45, 0.62, 0.79, 0.81, 0.9, 0.95])
    @pytest.mark.parametrize("date", [OLD, "RECENT", ""])
    def test_diagnostics_mirror_agrees_with_the_scorer(self, monkeypatch, sim, date):
        date = recent(14) if date == "RECENT" else date
        real = _score(monkeypatch, [match(sim, date=date)])
        mirror = diag.decide([match(sim, date=date)], llm_available=False)
        assert (mirror.verdict is None) == (real is None)
        if real is not None:
            assert mirror.verdict == real.verdict


class TestPrompt:
    def test_llm_is_told_the_dates_and_that_related_is_not_the_same_claim(self, monkeypatch):
        sent = []

        class Resp:
            status = 200
            headers: dict = {}

            async def json(self):
                return {"choices": [{"message": {"content": '{"verdict": "UNVERIFIED", "confidence": 0.2}'},
                                     "finish_reason": "stop"}]}

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return False

        class Session:
            def __init__(self, *_a, **_k):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                return False

            def post(self, _url, json=None, **_k):
                sent.append(json)
                return Resp()

        monkeypatch.setattr("rag.rag_scorer.aiohttp.ClientSession", Session)
        monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", "k")
        from rag.groq_throttle import throttle

        throttle.reset()
        published = recent(60)
        result = _score(monkeypatch, [match(0.6, date=published)], groq_key="k")
        prompt = sent[0]["messages"][0]["content"]
        assert f"published={published[:10]}" in prompt
        assert "SAME specific claim" in prompt and "Today's date is" in prompt
        assert result is not None and result.verdict == "UNVERIFIED"


# ------------------------------------------------------------ evidence reaches the API
class TestApiEvidence:
    def test_content_scorer_reports_evidence_for_the_cited_match(self):
        from core.deduplicator import StoryCluster
        from tests.conftest import make_item

        item = make_item(title="Some new claim")
        cluster = StoryCluster(cluster_id=item.id, items=[item])
        scorer = ContentScorer()

        async def fake_score(_title, _content=""):
            return RAGVerdict(verdict="FAKE", confidence=0.7, fake_score=0.8, max_similarity=0.713,
                              rag_language_coverage="strong", matched_source="Checker",
                              matched_url="https://x.test/a", matched_title="T", matched_date=iso(900))

        scorer._rag = type("R", (), {"score": staticmethod(fake_score)})()
        scores, info = asyncio.run(scorer.score_with_evidence(cluster))
        assert scores[1] == "FAKE" and scores[4] == "https://x.test/a"
        assert info["relevance"] == "related" and info["similarity"] == 0.713 and info["age_days"] >= 900

    def test_no_evidence_when_rag_has_no_signal(self):
        from core.deduplicator import StoryCluster
        from tests.conftest import make_item

        item = make_item(title="Some new claim")
        scorer = ContentScorer()
        scorer._rag = type("R", (), {"score": staticmethod(lambda *_a: asyncio.sleep(0, None))})()
        _scores, info = asyncio.run(scorer.score_with_evidence(StoryCluster(cluster_id=item.id, items=[item])))
        assert info is None

    def _result(self, info):
        return DetectionResult(
            cluster_id="c", headline="h", content_score=0.8, temporal_score=0.0, source_score=0.5,
            cross_source_score=0.0, final_score=0.7, label="FAKE", confidence=0.6, explanation="e",
            source_breakdown=[], matched_source="Checker", matched_url="https://x.test/a", matched_title="T",
            evidence=info,
        )

    def test_public_verdict_exposes_similarity_date_age_and_relevance(self):
        public = to_public(self._result({"similarity": 0.7, "date": OLD, "age_days": 3000, "relevance": "related"}))
        assert (public.fact_check_similarity, public.fact_check_date, public.fact_check_age_days,
                public.fact_check_relevance) == (0.7, OLD, 3000, "related")

    def test_public_verdict_without_evidence_has_nulls(self):
        public = to_public(self._result(None))
        assert public.fact_check_similarity is None and public.fact_check_relevance is None


def test_the_detector_explanation_does_not_call_a_related_match_closely_matching():
    from core.deduplicator import StoryCluster
    from models.detector import FakeNewsDetector
    from tests.conftest import make_item

    async def run(relevance_label):
        item = make_item(title="Fresh article")
        detector = FakeNewsDetector()

        async def fake(_cluster):
            return ((0.9, "FAKE", 0.9, "Checker", "https://x.test/a", "Old debunk"),
                    {"similarity": 0.6, "date": OLD, "age_days": 3000, "relevance": relevance_label})

        detector._content.score_with_evidence = fake
        return await detector.detect(StoryCluster(cluster_id=item.id, items=[item]))

    related = asyncio.run(run("related"))
    direct = asyncio.run(run("direct"))
    assert related.label == "FAKE" and direct.label == "FAKE"
    assert "closely matching" not in related.explanation and "related fact-check" in related.explanation
    assert "years ago" in related.explanation
    assert "closely matching fact-check" in direct.explanation


# ------------------------------------------------ diagnostics sees what the scorer sees
class TestDiagnosticsUseTheScorersCandidates:
    def test_explain_only_considers_the_nearest_few_like_the_real_scorer(self):
        """The scorer retrieves SEARCH_TOP_K points. A fresher but far weaker 6th match must not decide."""
        from rag.rag_scorer import SEARCH_TOP_K

        stale = [match(0.60 - i * 0.01, date=OLD, title=f"old {i}") for i in range(SEARCH_TOP_K)]
        far = match(0.45, date=recent(14), title="fresh but unrelated")
        result = diag.explain(stale + [far], llm_available=False)
        assert result["with_all_points"].verdict is None          # all five candidates are old and related
        assert "old" in result["with_all_points"].note


# ------------------------------------------------------------------ what may be shown as evidence
class TestCitation:
    def test_should_cite_rules(self):
        from config.settings import RAG_CITE_MIN_SIM

        assert evidence.should_cite(match(RAG_HIGH_SIM + 0.01), "FAKE", used_llm=False)
        assert evidence.should_cite(match(0.5), "FAKE", used_llm=True)               # the LLM ruled from it
        assert evidence.should_cite(match(0.5), "REAL", used_llm=True)
        assert not evidence.should_cite(match(0.5), "UNVERIFIED", used_llm=True)      # it did not settle the claim
        assert not evidence.should_cite(match(RAG_CITE_MIN_SIM - 0.01), "FAKE", used_llm=False)
        assert evidence.should_cite(match(RAG_CITE_MIN_SIM), "FAKE", used_llm=False)
        assert evidence.should_cite(match(RAG_CITE_MIN_SIM + 0.05), "UNVERIFIED", used_llm=True)

    def test_a_weak_unrelated_match_is_not_cited_but_the_verdict_is_unchanged(self, monkeypatch):
        """The cricket result next to a Ganesh Visarjan video: similarity 0.49, 209 days old, LLM says UNVERIFIED."""
        async def llm(self, *_a, **_k):
            return ("UNVERIFIED", 0.2)

        monkeypatch.setattr(RAGScorer, "_ask_groq", llm)
        result = _score(monkeypatch, [match(0.49, date=recent(209), title="Ganesh Visarjan video")], groq_key="k")
        assert result is not None and result.verdict == "UNVERIFIED" and result.used_llm
        assert (result.matched_url, result.matched_title, result.matched_source, result.matched_date) == (None,) * 4
        assert result.max_similarity == 0.49                      # the score itself is untouched

    def test_an_llm_ruling_keeps_its_evidence_even_at_moderate_similarity(self, monkeypatch):
        async def llm(self, *_a, **_k):
            return ("FAKE", 0.8)

        monkeypatch.setattr(RAGScorer, "_ask_groq", llm)
        result = _score(monkeypatch, [match(0.55, date=recent(30), title="same claim")], groq_key="k")
        assert result.verdict == "FAKE" and result.matched_title == "same claim"

    def test_without_an_llm_a_weakly_similar_verdict_is_not_shown_as_proof(self, monkeypatch):
        weak = _score(monkeypatch, [match(0.5, date=recent(30))])
        strong = _score(monkeypatch, [match(0.7, date=recent(30))])
        assert weak.verdict == "FAKE" and weak.matched_url is None        # verdict as before, but no link to wave around
        assert strong.verdict == "FAKE" and strong.matched_url == "https://x.test/a"

    def test_no_citation_means_no_evidence_block_in_the_api(self):
        from core.deduplicator import StoryCluster
        from tests.conftest import make_item

        item = make_item(title="Some new claim")
        scorer = ContentScorer()

        async def uncited(_title, _content=""):
            return RAGVerdict(verdict="UNVERIFIED", confidence=0.2, fake_score=0.5, max_similarity=0.49,
                              rag_language_coverage="strong")

        scorer._rag = type("R", (), {"score": staticmethod(uncited)})()
        _scores, info = asyncio.run(scorer.score_with_evidence(StoryCluster(cluster_id=item.id, items=[item])))
        assert info is None


# -------------------------------------------------- very close match to a fresh fact-check
class TestFreshDirect:
    def test_is_direct_rules(self):
        from config.settings import RAG_FRESH_DAYS, RAG_FRESH_DIRECT_SIM

        assert evidence.is_direct(match(RAG_HIGH_SIM + 0.01, date=OLD), NOW)                 # near-exact: any age
        assert evidence.is_direct(match(RAG_FRESH_DIRECT_SIM, date=iso(10)), NOW)            # very close and fresh
        assert not evidence.is_direct(match(RAG_FRESH_DIRECT_SIM - 0.01, date=iso(10)), NOW)  # close, not enough
        assert not evidence.is_direct(match(0.88, date=iso(RAG_FRESH_DAYS + 1)), NOW)         # close but not fresh
        assert not evidence.is_direct(match(0.88, date=""), NOW)                              # unknown date: not fresh

    def test_the_nursing_notice_case_is_decided_without_the_llm(self, monkeypatch):
        """Debunk titled like the claim (similarity 0.853, published today): FAKE, cited, LLM never consulted."""
        called = []

        async def llm(self, *_a, **_k):
            called.append(1)
            return ("UNVERIFIED", 0.2)

        monkeypatch.setattr(RAGScorer, "_ask_groq", llm)
        result = _score(monkeypatch, [match(0.853, date=recent(0), title="Notification for 8,959 vacancies is fake")],
                        groq_key="k")
        assert called == [] and result.verdict == "FAKE" and result.direct and result.matched_url == "https://x.test/a"

    def test_the_same_similarity_on_an_old_fact_check_still_goes_to_the_llm(self, monkeypatch):
        async def llm(self, *_a, **_k):
            return ("UNVERIFIED", 0.2)

        monkeypatch.setattr(RAGScorer, "_ask_groq", llm)
        result = _score(monkeypatch, [match(0.853, date=recent(200))], groq_key="k")
        assert result.verdict == "UNVERIFIED" and not result.direct

    @pytest.mark.parametrize("sim", [0.84, 0.853, 0.9, 0.95])
    @pytest.mark.parametrize("date", ["FRESH", "OLD", ""])
    def test_diagnostics_mirror_agrees_with_the_scorer(self, monkeypatch, sim, date):
        d = recent(20) if date == "FRESH" else (recent(200) if date == "OLD" else "")
        real = _score(monkeypatch, [match(sim, date=d)])
        mirror = diag.decide([match(sim, date=d)], llm_available=False)
        assert (mirror.verdict is None) == (real is None)
        if real is not None:
            assert (mirror.band == "high") == real.direct and mirror.verdict == real.verdict
