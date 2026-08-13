"""
Phase 4 API tests.
Covers: auth (401/valid key), public serializer field stripping,
coverage_warning presence, /v1/check flow, health endpoint, 404s.
All backends mocked — no network, no Postgres, no Redis.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import api.middleware.auth as auth_mw
import api.routes.stories as stories_routes
from api.main import app
from api.serializers import to_public, to_public_dict
from models.detector import DetectionResult


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_result(
    label: str = "FAKE",
    coverage: str = "strong",
    awaiting: bool = False,
    explanation: str = "Score 0.75 explanation.",
) -> DetectionResult:
    return DetectionResult(
        cluster_id="abc123def4567890",
        headline="Test headline",
        content_score=0.8,
        temporal_score=0.5,
        source_score=0.7,
        cross_source_score=0.3,
        final_score=0.75,
        label=label,
        confidence=0.8,
        explanation=explanation,
        source_breakdown=[{"source": "Unverified Twitter", "tier": 3, "credibility": 0.30}],
        rag_language_coverage=coverage,
        awaiting_tier1_confirmation=awaiting,
        topic_tags=["electoral"],
    )


class FakeStore:
    available = True

    def __init__(self, results=None):
        self._results = results or {}

    async def get_top_n(self, n=20, language=None):
        return list(self._results.values())[:n]

    async def get_result(self, cluster_id):
        return self._results.get(cluster_id)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth_mw, "API_MASTER_KEY", "test-master-key")
    result = make_result()
    store = FakeStore({result.cluster_id: result})
    with TestClient(app, raise_server_exceptions=False) as c:
        # Lifespan ran on context entry and wired the real (degraded) store;
        # override with the fake AFTER startup so routes see test data.
        stories_routes.set_backends(store, None)
        yield c


HEADERS = {"X-API-Key": "test-master-key"}


# ---------------------------------------------------------------------------
# Public serializer
# ---------------------------------------------------------------------------

class TestPublicSerializer:
    def test_internal_fields_stripped(self):
        d = to_public_dict(make_result())
        for forbidden in ("content_score", "temporal_score", "source_score",
                          "cross_source_score", "final_score",
                          "rag_verdict", "source_breakdown"):
            assert forbidden not in d

    def test_temporal_and_coordination_fields_exposed(self):
        r = make_result()
        r.tgnn_score = 0.62
        r.virality_score = 0.71
        r.cib_detected = True
        r.actor_cluster_id = "cluster-1"
        d = to_public_dict(r)
        assert d["tgnn_score"] == 0.62
        assert d["virality_score"] == 0.71
        assert d["cib_detected"] is True
        assert d["actor_cluster_id"] == "cluster-1"

    def test_source_gate_debug_text_stripped(self):
        r = make_result(explanation="Score 0.75. [SOURCE GATE: high-risk topic, no Tier 1 confirmation; FAKE label withheld pending verification.]")
        v = to_public(r)
        assert "[SOURCE GATE" not in v.explanation

    def test_coverage_warning_for_weak(self):
        v = to_public(make_result(coverage="weak"))
        assert v.coverage_warning is not None
        assert "Limited fact-checker coverage" in v.coverage_warning

    def test_coverage_warning_for_none(self):
        v = to_public(make_result(coverage="none"))
        assert v.coverage_warning is not None

    def test_no_coverage_warning_for_strong(self):
        v = to_public(make_result(coverage="strong"))
        assert v.coverage_warning is None

    def test_awaiting_tier1_gets_human_explanation(self):
        v = to_public(make_result(awaiting=True))
        assert "withheld pending verification" in v.explanation

    def test_sources_have_only_name_and_tier(self):
        v = to_public(make_result())
        assert v.sources == [{"name": "Unverified Twitter", "tier": 3}]


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class TestAuth:
    def test_missing_key_returns_401(self, client):
        resp = client.get("/v1/stories/top")
        assert resp.status_code == 401

    def test_invalid_key_returns_401(self, client):
        resp = client.get("/v1/stories/top", headers={"X-API-Key": "wrong"})
        assert resp.status_code == 401

    def test_valid_master_key_accepted(self, client):
        resp = client.get("/v1/stories/top", headers=HEADERS)
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Stories endpoints
# ---------------------------------------------------------------------------

class TestStories:
    def test_top_returns_stories(self, client):
        resp = client.get("/v1/stories/top?n=5", headers=HEADERS)
        assert resp.status_code == 200
        body = resp.json()
        assert body["api_version"] == "v1"
        assert body["count"] == 1
        assert body["stories"][0]["label"] == "FAKE"

    def test_top_stories_have_no_internal_fields(self, client):
        resp = client.get("/v1/stories/top", headers=HEADERS)
        story = resp.json()["stories"][0]
        assert "final_score" not in story
        assert "source_breakdown" not in story

    def test_get_story_by_id(self, client):
        resp = client.get("/v1/stories/abc123def4567890", headers=HEADERS)
        assert resp.status_code == 200
        assert resp.json()["id"] == "abc123def4567890"

    def test_get_unknown_story_404(self, client):
        resp = client.get("/v1/stories/nonexistent00000", headers=HEADERS)
        assert resp.status_code == 404

    def test_n_validation(self, client):
        resp = client.get("/v1/stories/top?n=0", headers=HEADERS)
        assert resp.status_code == 422
        resp = client.get("/v1/stories/top?n=101", headers=HEADERS)
        assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Check endpoint
# ---------------------------------------------------------------------------

class TestCheck:
    def test_check_requires_auth(self, client):
        resp = client.post("/v1/check", json={"text": "Some claim to verify here"})
        assert resp.status_code == 401

    def test_check_returns_verdict(self, client):
        resp = client.post(
            "/v1/check",
            json={"text": "EVM machines were hacked in the recent election claims viral post"},
            headers=HEADERS,
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["label"] in ("FAKE", "REAL", "UNVERIFIED")
        assert "confidence" in body
        assert "final_score" not in body   # public serializer enforced

    def test_check_text_too_short_422(self, client):
        resp = client.post("/v1/check", json={"text": "short"}, headers=HEADERS)
        assert resp.status_code == 422

    def test_check_tamil_claim_gets_coverage_warning(self, client):
        resp = client.post(
            "/v1/check",
            json={"text": "இந்த செய்தி உண்மையா என்று சரிபார்க்கவும் தயவுசெய்து உதவுங்கள்"},
            headers=HEADERS,
        )
        assert resp.status_code == 200
        assert resp.json()["coverage_warning"] is not None


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

class TestHealth:
    def test_health_unauthenticated(self, client):
        resp = client.get("/v1/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["api_version"] == "v1"
