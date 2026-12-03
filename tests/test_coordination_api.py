"""Live coordination ingestion: buffer semantics, auth, validation, simulation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

import api.middleware.auth as auth_mw
from actors.monitor import CoordinationMonitor, shared_monitor
from api.main import app

HEADERS = {"X-API-Key": "test-master-key"}
NOW = datetime(2026, 11, 30, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(auth_mw, "API_MASTER_KEY", "test-master-key")
    shared_monitor.clear()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    shared_monitor.clear()


def rec(user, minutes_ago, *, urls=(), tweet=None, source="testfeed", retweet=None, tags=()):
    return {
        "user_id": user,
        "timestamp": NOW - timedelta(minutes=minutes_ago),
        "tweet_id": tweet,
        "urls": list(urls),
        "hashtags": list(tags),
        "retweet_of": retweet,
        "source": source,
    }


# --------------------------------------------------------------------------- monitor
class TestMonitor:
    def test_idempotent_on_user_and_tweet_id(self):
        m = CoordinationMonitor()
        first = m.add([rec("a", 5, tweet="t1"), rec("a", 6, tweet="t1")], now=NOW)
        assert (first.accepted, first.duplicates) == (1, 1)
        assert m.add([rec("a", 5, tweet="t1")], now=NOW).duplicates == 1
        assert m.stats()["buffer_events"] == 1

    def test_events_without_tweet_id_are_all_kept(self):
        m = CoordinationMonitor()
        assert m.add([rec("a", 1), rec("a", 2)], now=NOW).accepted == 2

    def test_rejects_stale_future_and_malformed(self):
        m = CoordinationMonitor(window=timedelta(hours=1))
        res = m.add(
            [rec("a", 120, tweet="old"), rec("a", -60, tweet="future"), {"timestamp": NOW}, rec("a", 5, tweet="ok")],
            now=NOW,
        )
        assert (res.accepted, res.rejected) == (1, 3)

    def test_bounded_buffer_drops_oldest(self):
        m = CoordinationMonitor(max_events=5)
        m.add([rec(f"u{i}", 100 - i, tweet=f"t{i}") for i in range(12)], now=NOW)
        assert m.stats()["buffer_events"] == 5
        assert m.stats()["accounts"] == 5

    def test_window_eviction(self):
        m = CoordinationMonitor(window=timedelta(hours=2))
        m.add([rec("a", 90, tweet="t1")], now=NOW)
        later = NOW + timedelta(hours=3)
        fresh = {**rec("b", 1, tweet="t2"), "timestamp": later - timedelta(minutes=1)}
        m.add([fresh], now=later)
        assert m.stats()["accounts"] == 1                 # "a" aged out of the 2h window

    def test_clear_all_and_by_source(self):
        m = CoordinationMonitor()
        m.add([rec("a", 1, tweet="1", source="x"), rec("b", 1, tweet="2", source="y")], now=NOW)
        assert m.clear(source="x") == 1 and m.stats()["sources"] == {"y": 1}
        assert m.clear() == 1 and m.stats()["buffer_events"] == 0

    def test_rare_artifact_is_not_discounted_by_one_off_accounts(self):
        """Regression: pre-filtering to multi-event accounts shrank the population until a
        genuinely rare URL looked universal (IDF weight 0) and the ring vanished."""
        m = CoordinationMonitor()
        urls = [f"https://rare.example/{k}" for k in range(3)]
        records = [rec(f"bot{i}", 30 + w * 100 + i, urls=urls[:2] if w % 2 else urls[1:], tweet=f"b{i}-{w}", source="feed")
                   for i in range(5) for w in range(3)]
        records += [rec(f"u{i}", 7 * i, urls=[f"https://own{i}.example/p"], tweet=f"o{i}", source="feed") for i in range(40)]
        m.add(records, now=NOW)
        assert m.analyze()["flagged_accounts"] == 5

    def test_analysis_flags_a_ring_and_is_cached_until_change(self):
        m = CoordinationMonitor()
        urls = [f"https://rare.example/{k}" for k in range(3)]
        records = [rec(f"bot{i}", 30 + w * 100 + i, urls=urls[:2] if w % 2 else urls[1:], tweet=f"b{i}-{w}", source="feed")
                   for i in range(5) for w in range(3)]
        records += [rec(f"u{i}", 7 * i, urls=[f"https://own{i}.example/p"], tweet=f"o{i}", source="feed") for i in range(40)]
        records += [rec(f"u{i}", 7 * i + 1, urls=[f"https://own2-{i}.example/p"], tweet=f"p{i}", source="feed") for i in range(40)]
        m.add(records, now=NOW)
        first = m.analyze()
        assert first["flagged_accounts"] == 5 and len(first["clusters"]) == 1
        assert first["clusters"][0]["simulated"] is False and first["clusters"][0]["sources"] == ["feed"]
        assert m.analyze() is first                      # cached
        m.add([rec("z", 1, tweet="new")], now=NOW)
        assert m.analyze() is not first                  # invalidated by new data

    def test_simulated_flag_only_when_all_evidence_is_simulated(self):
        m = CoordinationMonitor()
        urls = [f"https://rare.example/{k}" for k in range(3)]
        for i in range(5):
            for w in range(3):
                src = "simulation" if i < 4 else "realfeed"
                m.add([rec(f"bot{i}", 30 + w * 100 + i, urls=urls[:2] if w % 2 else urls[1:], tweet=f"b{i}-{w}", source=src)], now=NOW)
        m.add([rec(f"u{i}", 7 * i, urls=[f"https://own{i}.example/p"], tweet=f"o{i}", source="simulation") for i in range(40)], now=NOW)
        cluster = m.analyze()["clusters"][0]
        assert cluster["simulated"] is False
        assert cluster["sources"] == ["realfeed", "simulation"]


# ------------------------------------------------------------------------------- API
def payload(n=3, source="testfeed"):
    now = datetime.now(timezone.utc)
    return {
        "source": source,
        "events": [
            {"user_id": f"u{i}", "timestamp": (now - timedelta(minutes=i + 1)).isoformat(),
             "tweet_id": f"t{i}", "urls": ["https://x.example/a"]}
            for i in range(n)
        ],
    }


class TestIngestEndpoint:
    def test_requires_a_key(self, client):
        assert client.post("/v1/coordination/events", json=payload()).status_code == 401
        assert client.get("/v1/coordination/clusters").status_code == 401

    def test_ingest_requires_partner_tier(self, client, monkeypatch):
        from api.middleware.auth import ApiKeyInfo

        async def lookup(_key):
            return ApiKeyInfo(key_hash="h", owner="o", tier="free", rate_limit_per_minute=100)

        monkeypatch.setattr(auth_mw, "_lookup_key", lookup)
        assert client.post("/v1/coordination/events", json=payload(), headers=HEADERS).status_code == 403
        assert client.post("/v1/coordination/simulate", headers=HEADERS).status_code == 403
        assert client.delete("/v1/coordination/events", headers=HEADERS).status_code == 403
        assert client.get("/v1/coordination/status", headers=HEADERS).status_code == 200   # reads stay open

    def test_ingest_then_status_then_clear(self, client):
        r = client.post("/v1/coordination/events", json=payload(3), headers=HEADERS)
        assert r.status_code == 200
        assert r.json()["accepted"] == 3 and r.json()["source"] == "testfeed"
        again = client.post("/v1/coordination/events", json=payload(3), headers=HEADERS).json()
        assert again["accepted"] == 0 and again["duplicates"] == 3
        status = client.get("/v1/coordination/status", headers=HEADERS).json()
        assert status["buffer_events"] == 3 and status["sources"] == {"testfeed": 3}
        assert client.delete("/v1/coordination/events?source=testfeed", headers=HEADERS).json()["removed"] == 3
        assert client.get("/v1/coordination/status", headers=HEADERS).json()["buffer_events"] == 0

    @pytest.mark.parametrize("mutate", [
        lambda p: p.update(source="Bad Source!"),
        lambda p: p.update(source="simulation"),
        lambda p: p.update(events=[]),
        lambda p: p["events"][0].update(user_id=""),
        lambda p: p["events"][0].update(urls=["javascript:alert(1)"]),
        lambda p: p["events"][0].update(urls=["https://x.example/" + "a" * 2100]),
        lambda p: p["events"][0].update(urls=["https://x.example"] * 11),
        lambda p: p["events"][0].update(timestamp="not-a-date"),
        lambda p: p.update(events=p["events"] * 400),
    ])
    def test_validation_rejects_bad_input(self, client, mutate):
        body = payload(3)
        mutate(body)
        assert client.post("/v1/coordination/events", json=body, headers=HEADERS).status_code == 422

    def test_stale_events_are_rejected_not_errors(self, client):
        body = payload(1)
        body["events"][0]["timestamp"] = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        r = client.post("/v1/coordination/events", json=body, headers=HEADERS).json()
        assert (r["accepted"], r["rejected"]) == (0, 1)


class TestClustersAndAnalytics:
    def test_clusters_query_validation(self, client):
        assert client.get("/v1/coordination/clusters?min_cluster_size=1", headers=HEADERS).status_code == 422
        assert client.get("/v1/coordination/clusters?min_similarity=2", headers=HEADERS).status_code == 422

    def test_empty_buffer(self, client):
        body = client.get("/v1/coordination/clusters", headers=HEADERS).json()
        assert body["clusters"] == [] and body["flagged_accounts"] == 0

    def test_analytics_includes_account_coordination(self, client):
        body = client.get("/v1/stats/analytics", headers=HEADERS).json()
        assert body["account_coordination"] == {
            "flagged_accounts": 0, "clusters": 0, "buffer_events": 0, "simulated_only": False,
        }


class TestSimulation:
    def test_simulate_injects_labelled_campaign_and_reports_detection(self, client):
        r = client.post("/v1/coordination/simulate", json={"n_organic": 150, "n_rings": 3, "seed": 7}, headers=HEADERS)
        assert r.status_code == 200
        out = r.json()
        assert out["simulated"] is True and "Not an accuracy estimate" in out["note"]
        assert out["planted"]["rings"] == 3 and out["planted"]["ring_accounts"] > 0
        assert out["ingested"]["accepted"] > 0
        assert out["detected"]["recall"] >= 0.6
        assert out["detected"]["organic_flag_rate"] <= 0.1

        clusters = client.get("/v1/coordination/clusters", headers=HEADERS).json()
        assert clusters["clusters"] and all(c["simulated"] for c in clusters["clusters"])
        assert all(m.startswith("acct_") for c in clusters["clusters"] for m in c["members"])  # opaque ids
        analytics = client.get("/v1/stats/analytics", headers=HEADERS).json()["account_coordination"]
        assert analytics["flagged_accounts"] > 0 and analytics["simulated_only"] is True

    def test_simulate_replaces_previous_simulation_but_keeps_real_feeds(self, client):
        client.post("/v1/coordination/events", json=payload(2), headers=HEADERS)
        client.post("/v1/coordination/simulate", json={"n_organic": 60, "n_rings": 1, "seed": 1}, headers=HEADERS)
        one = client.get("/v1/coordination/status", headers=HEADERS).json()
        client.post("/v1/coordination/simulate", json={"n_organic": 60, "n_rings": 1, "seed": 1}, headers=HEADERS)
        two = client.get("/v1/coordination/status", headers=HEADERS).json()
        assert one["sources"]["simulation"] == two["sources"]["simulation"]       # replaced, not accumulated
        assert two["sources"]["testfeed"] == 2                                     # real feed untouched

    def test_simulate_bounds(self, client):
        assert client.post("/v1/coordination/simulate", json={"n_organic": 10**6}, headers=HEADERS).status_code == 422
        assert client.post("/v1/coordination/simulate", json={"n_rings": 0}, headers=HEADERS).status_code == 422
