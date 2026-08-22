"""
Unit tests for api.serializers — PublicVerdict construction and safety rules.
"""

import pytest
from api.serializers import PublicVerdict, to_public, to_public_dict, API_VERSION
from models.detector import DetectionResult


def _make_result(**overrides) -> DetectionResult:
    defaults = dict(
        cluster_id="test_cluster_1",
        headline="Test headline for serializer",
        content_score=0.6,
        temporal_score=0.4,
        source_score=0.3,
        cross_source_score=0.2,
        final_score=0.45,
        label="UNVERIFIED",
        confidence=0.45,
        explanation="Test explanation",
        source_breakdown=[],
        topic_tags=[],
        language="en",
        rag_language_coverage="strong",
    )
    defaults.update(overrides)
    return DetectionResult(**defaults)


class TestToPublic:
    def test_returns_public_verdict(self):
        result = _make_result()
        verdict = to_public(result, language="en")
        assert isinstance(verdict, PublicVerdict)

    def test_verdict_has_required_fields(self):
        result = _make_result()
        verdict = to_public(result, language="en")
        assert verdict.id == "test_cluster_1"
        assert verdict.headline == "Test headline for serializer"
        assert verdict.label in ("FAKE", "REAL", "UNVERIFIED")
        assert 0.0 <= verdict.confidence <= 1.0

    def test_coverage_warning_set_for_weak_language(self):
        result = _make_result(rag_language_coverage="weak")
        verdict = to_public(result, language="pa")
        assert verdict.coverage_warning is not None
        assert "Limited" in verdict.coverage_warning

    def test_coverage_warning_set_for_none_coverage(self):
        result = _make_result(rag_language_coverage="none")
        verdict = to_public(result, language="xx")
        assert verdict.coverage_warning is not None
        assert "No fact-checker" in verdict.coverage_warning

    def test_no_coverage_warning_for_strong_language(self):
        result = _make_result(rag_language_coverage="strong")
        verdict = to_public(result, language="en")
        assert verdict.coverage_warning is None

    def test_debug_mode_includes_breakdown(self):
        result = _make_result()
        verdict = to_public(result, language="en", debug=True)
        assert verdict.score_breakdown is not None
        assert "final_score" in verdict.score_breakdown

    def test_no_breakdown_without_debug(self):
        result = _make_result()
        verdict = to_public(result, language="en", debug=False)
        assert verdict.score_breakdown is None

    def test_source_gate_explanation_appended(self):
        result = _make_result(awaiting_tier1_confirmation=True)
        verdict = to_public(result, language="en")
        assert "withheld pending verification" in verdict.explanation


class TestToPublicDict:
    def test_returns_dict(self):
        result = _make_result()
        d = to_public_dict(result, language="en")
        assert isinstance(d, dict)
        assert "id" in d
        assert "label" in d

    def test_dict_has_api_version(self):
        result = _make_result()
        d = to_public_dict(result, language="en")
        assert d["api_version"] == API_VERSION

    def test_debug_false_strips_breakdown(self):
        result = _make_result()
        d = to_public_dict(result, language="en", debug=False)
        assert "score_breakdown" not in d or d.get("score_breakdown") is None
