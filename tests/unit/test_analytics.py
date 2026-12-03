"""Live analytics: pure aggregation + /v1/stats/analytics endpoint."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import api.middleware.auth as auth_mw

import api.routes.stats as stats_routes
from api.analytics import SCORE_BINS, TIMELINE_HOURS, summarise
from api.main import app
from models.detector import DetectionResult

NOW = datetime(2026, 11, 29, 12, 30, tzinfo=timezone.utc)


def _r(label="FAKE", lang="en", score=0.7, age_h=0.0, tiers=(3,), cib=False, cluster=None,
       awaiting=False, coverage="strong", tgnn=0.4, conf=0.8):
    return DetectionResult(
        cluster_id=f"id-{label}-{lang}-{score}-{age_h}", headline="h", content_score=0.5,
        temporal_score=0.5, source_score=0.5, cross_source_score=0.5, final_score=score,
        label=label, confidence=conf, explanation="e",
        source_breakdown=[{"source": "s", "tier": t} for t in tiers],
        language=lang, rag_language_coverage=coverage, awaiting_tier1_confirmation=awaiting,
        cib_detected=cib, actor_cluster_id=cluster, tgnn_score=tgnn,
        scored_at=NOW - timedelta(hours=age_h),
    )


class TestSummarise:
    def test_empty(self):
        s = summarise([], now=NOW)
        assert s["total"] == 0
        assert s["by_label"] == {"FAKE": 0, "UNVERIFIED": 0, "REAL": 0}
        assert len(s["timeline_24h"]) == TIMELINE_HOURS
        assert len(s["score_histogram"]) == SCORE_BINS
        assert s["mean_confidence"] is None

    def test_counts_and_distributions(self):
        s = summarise([
            _r("FAKE", "hi", 0.9, tiers=(0, 3)),
            _r("FAKE", "en", 0.65),
            _r("REAL", "en", 0.1, tiers=(1,)),
            _r("UNVERIFIED", "ta", 0.5, awaiting=True, coverage="weak"),
        ], now=NOW)
        assert s["total"] == 4
        assert s["by_label"] == {"FAKE": 2, "UNVERIFIED": 1, "REAL": 1}
        assert s["by_language"] == {"en": 2, "hi": 1, "ta": 1}
        assert s["source_mentions_by_tier"] == {"0": 1, "1": 1, "2": 0, "3": 3}
        assert s["awaiting_tier1_confirmation"] == 1
        assert s["weak_coverage_verdicts"] == 1
        assert sum(s["score_histogram"]) == 4

    def test_score_one_lands_in_last_bin(self):
        s = summarise([_r(score=1.0), _r(score=0.0)], now=NOW)
        assert s["score_histogram"][-1] == 1 and s["score_histogram"][0] == 1

    def test_timeline_buckets_by_hour_and_drops_old(self):
        s = summarise([_r(age_h=0.2), _r(age_h=0.4), _r("REAL", age_h=5), _r(age_h=48)], now=NOW)
        tl = s["timeline_24h"]
        assert tl[-1]["total"] == 2 and tl[-1]["FAKE"] == 2
        assert tl[-6]["REAL"] == 1
        assert sum(b["total"] for b in tl) == 3            # the 48h-old item is outside the window

    def test_coordination_and_means(self):
        s = summarise([_r(cib=True, cluster="c1"), _r(cib=True, cluster="c1"), _r(cib=True, cluster="c2"), _r()],
                      now=NOW)
        assert s["coordinated"] == {"stories_flagged": 3, "clusters": 2}
        assert s["mean_temporal_risk"] == 0.4
        assert s["mean_confidence"] == 0.8

    def test_naive_timestamps_are_treated_as_utc(self):
        r = _r(age_h=1)
        r.scored_at = r.scored_at.replace(tzinfo=None)
        assert summarise([r], now=NOW)["total"] == 1


class _Store:
    available = True

    def __init__(self, results):
        self._results = results

    async def get_recent(self, limit=1000):
        return self._results[:limit]


class TestEndpoint:
    HEADERS = {"X-API-Key": "test-master-key"}

    @pytest.fixture(autouse=True)
    def _auth(self, monkeypatch):
        monkeypatch.setattr(auth_mw, "API_MASTER_KEY", "test-master-key")

    def test_requires_an_api_key(self):
        with TestClient(app) as client:
            assert client.get("/v1/stats/analytics").status_code == 401
            assert client.get("/v1/stats/analytics", headers={"X-API-Key": "wrong"}).status_code == 401

    def test_without_store_returns_empty_summary(self):
        stats_routes.set_store(None)
        with TestClient(app) as client:
            # lifespan re-binds the real store; point the router back at None afterwards
            stats_routes.set_store(None)
            body = client.get("/v1/stats/analytics", headers=self.HEADERS).json()
        assert body["total"] == 0 and body["api_version"] == "v1"

    def test_with_store(self):
        with TestClient(app) as client:
            stats_routes.set_store(_Store([_r("FAKE"), _r("REAL")]))
            body = client.get("/v1/stats/analytics?limit=10", headers=self.HEADERS).json()
            stats_routes.set_store(None)
        assert body["total"] == 2
        assert body["by_label"]["FAKE"] == 1

    def test_limit_is_validated(self):
        with TestClient(app) as client:
            assert client.get("/v1/stats/analytics?limit=0", headers=self.HEADERS).status_code == 422
            assert client.get("/v1/stats/analytics?limit=99999", headers=self.HEADERS).status_code == 422
