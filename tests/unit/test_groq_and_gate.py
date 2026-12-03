"""Groq request options for reasoning models, empty-reply diagnosis, and the no-LLM fallback gate."""

from __future__ import annotations

import asyncio
import importlib.util
import logging
import os
import subprocess
import sys
from pathlib import Path

import pytest

from rag import diagnostics as diag
from rag import groq_options as go
from rag.groq_throttle import GroqThrottle, parse_retry_after, throttle
from rag.knowledge_base import KBMatch
from rag.rag_scorer import RAGScorer

ROOT = Path(__file__).resolve().parents[2]


def match(sim, verdict="fake", dataset="") -> KBMatch:
    return KBMatch(title="t", content="c", source="s", verdict=verdict, url="u", language="en",
                   rag_language_coverage="strong", similarity=sim, dataset=dataset)


# ------------------------------------------------------------------------ request options
class TestRequestOptions:
    def test_ordinary_models_keep_the_original_small_budget(self):
        assert go.request_options("llama-3.3-70b-versatile", default_max_tokens=100, env={}) == {"max_tokens": 100}
        assert go.request_options("llama-3.1-8b-instant", default_max_tokens=40, env={}) == {"max_tokens": 40}

    @pytest.mark.parametrize("model", ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "deepseek-r1-distill", "qwen/qwen3-32b"])
    def test_reasoning_models_get_room_to_think_and_low_effort(self, model):
        assert go.is_reasoning_model(model)
        assert go.request_options(model, default_max_tokens=100, env={}) == {"max_tokens": 1000, "reasoning_effort": "low"}

    def test_env_overrides(self):
        opts = go.request_options("openai/gpt-oss-120b", default_max_tokens=100,
                                  env={"GROQ_MAX_TOKENS": "2500", "GROQ_REASONING_EFFORT": "HIGH"})
        assert opts == {"max_tokens": 2500, "reasoning_effort": "high"}
        none = go.request_options("openai/gpt-oss-120b", default_max_tokens=100, env={"GROQ_REASONING_EFFORT": "none"})
        assert "reasoning_effort" not in none

    def test_env_bounds_and_junk_are_handled(self):
        assert go.request_options("llama", default_max_tokens=100, env={"GROQ_MAX_TOKENS": "5"})["max_tokens"] == 16
        assert go.request_options("llama", default_max_tokens=100, env={"GROQ_MAX_TOKENS": "999999"})["max_tokens"] == 8000
        assert go.request_options("llama", default_max_tokens=100, env={"GROQ_MAX_TOKENS": "lots"})["max_tokens"] == 100
        assert "reasoning_effort" not in go.request_options("openai/gpt-oss-120b", default_max_tokens=100, env={"GROQ_REASONING_EFFORT": "ludicrous"})

    def test_effort_is_only_sent_to_other_models_when_explicitly_asked(self):
        assert "reasoning_effort" not in go.request_options("llama", default_max_tokens=100, env={})
        assert go.request_options("llama", default_max_tokens=100, env={"GROQ_REASONING_EFFORT": "low"})["reasoning_effort"] == "low"

    def test_reads_the_process_environment_at_call_time(self, monkeypatch):
        monkeypatch.setenv("GROQ_MAX_TOKENS", "321")
        assert go.request_options("llama", default_max_tokens=100)["max_tokens"] == 321


# ------------------------------------------------------------------------ fake aiohttp
class FakeResponse:
    def __init__(self, status, body, headers=None):
        self.status, self._body, self.headers = status, body, headers or {}

    async def json(self):
        return self._body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False


class FakeSession:
    sent: list = []
    reply: tuple = (200, {})
    headers: dict = {}

    def __init__(self, *_a, **_k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False

    def post(self, url, json=None, headers=None, timeout=None):
        FakeSession.sent.append(json)
        return FakeResponse(*FakeSession.reply, headers=FakeSession.headers)


def groq_reply(content, finish="stop"):
    return 200, {"choices": [{"message": {"content": content}, "finish_reason": finish}]}


@pytest.fixture
def groq(monkeypatch):
    FakeSession.sent = []
    FakeSession.headers = {}
    throttle.reset()
    monkeypatch.delenv("GROQ_MAX_RPM", raising=False)
    monkeypatch.setattr("rag.rag_scorer.aiohttp.ClientSession", FakeSession)
    monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", "test-key")
    monkeypatch.setattr("rag.rag_scorer.GROQ_MODEL", "llama-3.3-70b-versatile")
    monkeypatch.delenv("GROQ_MAX_TOKENS", raising=False)
    monkeypatch.delenv("GROQ_REASONING_EFFORT", raising=False)
    return FakeSession


def ask(matches=None):
    return asyncio.run(RAGScorer(kb=object())._ask_groq("a claim", "", matches or [match(0.6)]))


class TestAskGroq:
    def test_parses_a_normal_answer(self, groq):
        groq.reply = groq_reply('{"verdict": "real", "confidence": 0.86}')
        assert ask() == ("REAL", 0.86)
        assert groq.sent[-1]["max_tokens"] == 100 and "reasoning_effort" not in groq.sent[-1]

    def test_a_successful_answer_is_logged_as_proof_the_llm_decided(self, groq, caplog):
        groq.reply = groq_reply('{"verdict": "FAKE", "confidence": 0.9}')
        with caplog.at_level(logging.INFO, logger="rag.rag_scorer"):
            assert ask() == ("FAKE", 0.9)
        assert "Groq arbitrated: verdict=FAKE confidence=0.90" in caplog.text

    def test_reasoning_model_payload_has_room_and_low_effort(self, groq, monkeypatch):
        monkeypatch.setattr("rag.rag_scorer.GROQ_MODEL", "openai/gpt-oss-120b")
        groq.reply = groq_reply('{"verdict": "FAKE", "confidence": 0.7}')
        assert ask() == ("FAKE", 0.7)
        assert groq.sent[-1]["max_tokens"] == 1000 and groq.sent[-1]["reasoning_effort"] == "low"

    def test_empty_content_is_diagnosed_not_swallowed(self, groq, caplog):
        """The failure seen with gpt-oss at max_tokens=100: HTTP 200, finish_reason=length, content empty."""
        groq.reply = groq_reply("", finish="length")
        with caplog.at_level(logging.WARNING, logger="rag.rag_scorer"):
            assert ask() is None
        text = caplog.text
        assert "finish_reason=length" in text and "GROQ_MAX_TOKENS" in text

    def test_http_errors_fall_back(self, groq):
        groq.reply = (404, {"error": {"message": "model not found"}})
        assert ask() is None

    def test_unparseable_or_invalid_verdicts_fall_back(self, groq):
        groq.reply = groq_reply("I think it is probably fine.")
        assert ask() is None
        groq.reply = groq_reply('{"verdict": "MAYBE", "confidence": 0.5}')
        assert ask() is None

    def test_no_key_skips_the_call(self, groq, monkeypatch):
        monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", None)
        assert ask() is None and not groq.sent


def test_ingester_groq_call_uses_the_same_options(monkeypatch):
    from rag import ingester

    FakeSession.sent = []
    FakeSession.reply = groq_reply('{"verdict": "fake"}')
    monkeypatch.setattr("rag.ingester.aiohttp.ClientSession", FakeSession)
    monkeypatch.setattr("rag.ingester.GROQ_API_KEY", "k")
    monkeypatch.setattr("rag.ingester.GROQ_MODEL", "openai/gpt-oss-120b")
    monkeypatch.delenv("GROQ_MAX_TOKENS", raising=False)
    assert asyncio.run(ingester._ask_groq_verdict("title", "summary")) == "fake"
    assert FakeSession.sent[-1]["max_tokens"] == 1000 and FakeSession.sent[-1]["reasoning_effort"] == "low"


# ----------------------------------------------------------------------- the fallback gate
def run_scorer(monkeypatch, sim, verdict, gate):
    class StubKB:
        async def search(self, _vector, top_k=5):
            return [match(sim, verdict)]

    async def fake_embed(_title, _content=""):
        return [0.0] * 384

    monkeypatch.setattr("rag.rag_scorer.embed_claim", fake_embed)
    monkeypatch.setattr("rag.rag_scorer.RAG_ENABLED", True)
    monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", None)
    monkeypatch.setattr("rag.rag_scorer.RAG_FALLBACK_MIN_SIM", gate)
    return asyncio.run(RAGScorer(kb=StubKB()).score("some claim", ""))


class TestFallbackGate:
    def test_default_gate_keeps_current_behaviour(self):
        from config.settings import RAG_FALLBACK_MIN_SIM, RAG_LOW_SIM

        assert RAG_FALLBACK_MIN_SIM == RAG_LOW_SIM

    def test_a_related_debunk_no_longer_decides_a_claim_below_the_gate(self, monkeypatch):
        assert run_scorer(monkeypatch, 0.60, "fake", gate=0.40).verdict == "FAKE"      # today's behaviour
        assert run_scorer(monkeypatch, 0.60, "fake", gate=0.80) is None                # gated: no RAG signal
        assert run_scorer(monkeypatch, 0.85, "fake", gate=0.80).verdict == "FAKE"      # close match still counts

    @pytest.mark.parametrize("gate", [0.40, 0.70, 0.85])
    @pytest.mark.parametrize("sim", [0.41, 0.6, 0.75, 0.9])
    @pytest.mark.parametrize("verdict", ["fake", "real", "unverified"])
    def test_diagnostics_mirror_agrees_with_the_scorer(self, monkeypatch, gate, sim, verdict):
        real = run_scorer(monkeypatch, sim, verdict, gate)
        mirror = diag.decide([match(sim, verdict)], llm_available=False, fallback_min_sim=gate)
        if real is None:
            assert mirror.verdict is None
        else:
            assert (mirror.verdict, round(mirror.fake_score, 6)) == (real.verdict, round(real.fake_score, 6))

    def test_gate_is_never_below_the_low_threshold(self):
        code = "from config.settings import RAG_FALLBACK_MIN_SIM as g; print(g)"
        env = {**os.environ, "RAG_FALLBACK_MIN_SIM": "0.05", "PYTHONPATH": str(ROOT)}
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=ROOT, check=True)
        assert float(out.stdout) == 0.40
        env["RAG_FALLBACK_MIN_SIM"] = "0.8"
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=ROOT, check=True)
        assert float(out.stdout) == 0.8


# ---------------------------------------------------------------------------- the sweep
def _sweep_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("sweep_fallback_cli", ROOT / "scripts" / "sweep_fallback.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


class TestSweep:
    def labelled(self):
        return [
            ("real", [match(0.58, "fake")]), ("real", [match(0.62, "misleading")]), ("real", [match(0.30, "fake")]),
            ("fake", [match(0.88, "fake")]), ("fake", [match(0.81, "misleading")]), ("fake", [match(0.55, "fake")]),
        ]

    def test_rows_count_false_alarms_and_catches(self):
        sweep = _sweep_module()
        rows = {r["gate"]: r for r in sweep.sweep(self.labelled(), thresholds=(0.40, 0.70, 0.90))}
        assert (rows[0.40]["false_alarms"], rows[0.40]["caught"]) == (2, 3)          # today: related debunks cry wolf
        assert (rows[0.70]["false_alarms"], rows[0.70]["caught"]) == (0, 2)          # gate removes them, loses a weak catch
        assert rows[0.70]["fake_no_signal"] == 1 and rows[0.70]["real_no_signal"] == 3
        assert rows[0.90]["caught"] == 0

    def test_recommendation_respects_the_false_alarm_budget(self):
        sweep = _sweep_module()
        rows = sweep.sweep(self.labelled(), thresholds=(0.40, 0.70, 0.90))
        pick = sweep.recommend(rows, max_false_alarm=0.05)
        assert pick["met_budget"] and pick["gate"] == 0.70                          # best catch rate within budget
        assert sweep.recommend(rows, max_false_alarm=0.9)["gate"] == 0.40

    def test_recommendation_when_no_gate_meets_the_budget(self):
        sweep = _sweep_module()
        always_wrong = [("real", [match(0.99, "fake")])] * 3 + [("fake", [match(0.99, "fake")])]
        pick = sweep.recommend(sweep.sweep(always_wrong, thresholds=(0.5, 0.9)), max_false_alarm=0.0)
        assert not pick["met_budget"] and "No gate" in pick["note"]

    def test_persistent_errors_name_the_kb_entry_the_gate_cannot_fix(self):
        sweep = _sweep_module()
        titled = [
            ("real", "A real story", [match(0.97, "fake")]),            # near-duplicate of a debunk: wrong at every gate
            ("real", "Fixed by the gate", [match(0.55, "fake")]),
            ("fake", "A fake story", [match(0.95, "real")]),            # a KB entry stored with the wrong verdict
            ("fake", "Caught", [match(0.95, "fake")]),
        ]
        stuck = sweep.persistent_errors(titled, thresholds=(0.4, 0.7, 0.9))
        assert [(e["label"], e["title"], e["rag_verdict"]) for e in stuck] == [
            ("real", "A real story", "FAKE"), ("fake", "A fake story", "REAL")]
        assert stuck[0]["decided_by"]["similarity"] == 0.97 and stuck[0]["decided_by"]["origin"] == "live feed"

    def test_labelled_stories_come_from_the_demo_set_plus_regression_claims(self):
        sweep = _sweep_module()
        stories = sweep.load_labelled_stories()
        labels = {label for label, _, _ in stories}
        assert labels == {"fake", "real"}
        assert any(title == "Supreme Court upholds electoral bonds judgment" for _, title, _ in stories)
        assert sum(1 for label, _, _ in stories if label == "fake") >= 20


# ------------------------------------------------------------------------ rate limiting
class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


class TestThrottle:
    def test_retry_after_parsing(self):
        assert parse_retry_after({"Retry-After": "7"}) == 7.0
        assert parse_retry_after({"retry-after": "2.5"}) == 2.5
        assert parse_retry_after({"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}) is None
        assert parse_retry_after({}) is None and parse_retry_after(None) is None

    def test_pause_uses_retry_after_clamped_and_expires(self):
        clock = FakeClock()
        t = GroqThrottle(clock)
        assert t.pause_remaining() == 0
        assert t.note_rate_limited(30) == 30 and t.pause_remaining() == 30
        clock.now += 31
        assert t.pause_remaining() == 0
        assert t.note_rate_limited(None) == 10                      # default when the header is absent
        t.note_rate_limited(0.01)
        assert t.pause_remaining() == 10                            # a shorter request never shortens an existing pause
        t.reset()
        assert t.note_rate_limited(0.01) == 1.0 and t.note_rate_limited(9999) == 120.0   # clamped to 1..120 s

    def test_rpm_spacing(self):
        clock, slept = FakeClock(), []

        async def fake_sleep(seconds):
            slept.append(round(seconds, 3))
            clock.now += seconds

        t = GroqThrottle(clock)
        import rag.groq_throttle as mod

        original = mod.asyncio.sleep
        mod.asyncio.sleep = fake_sleep
        try:
            async def burst():
                for _ in range(3):
                    await t.wait_turn({"GROQ_MAX_RPM": "30"})      # one call every 2 s

            asyncio.run(burst())
            assert slept == [2.0, 2.0]                              # first call immediate, then spaced
            slept.clear()
            asyncio.run(t.wait_turn({"GROQ_MAX_RPM": "0"}))         # off
            assert slept == []
        finally:
            mod.asyncio.sleep = original


class TestRateLimitHandling:
    def test_429_pauses_the_llm_and_later_calls_skip_the_request(self, groq, caplog):
        groq.reply = (429, {"error": {"message": "rate limit"}})
        groq.headers = {"Retry-After": "20"}
        with caplog.at_level(logging.WARNING, logger="rag.rag_scorer"):
            assert ask() is None
        assert "rate limited" in caplog.text and "GROQ_MAX_RPM" in caplog.text
        assert 0 < throttle.pause_remaining() <= 20
        before = len(groq.sent)
        groq.reply = groq_reply('{"verdict": "REAL", "confidence": 0.9}')
        assert ask() is None and len(groq.sent) == before            # paused: no request is made at all

    def test_after_the_pause_calls_resume(self, groq):
        throttle.note_rate_limited(5)
        throttle._paused_until = 0.0                                 # pause elapsed
        groq.reply = groq_reply('{"verdict": "REAL", "confidence": 0.9}')
        assert ask() == ("REAL", 0.9)

    def test_one_burst_logs_one_warning_not_dozens(self, groq, caplog):
        groq.reply = (429, {})
        with caplog.at_level(logging.WARNING, logger="rag.rag_scorer"):
            for _ in range(10):
                ask()
        assert len([r for r in caplog.records if "rate limited" in r.message]) == 1
        assert len(groq.sent) == 1                                    # nine calls never reached the network

    def test_ingester_respects_the_shared_pause(self, monkeypatch):
        from rag import ingester

        FakeSession.sent = []
        monkeypatch.setattr("rag.ingester.aiohttp.ClientSession", FakeSession)
        monkeypatch.setattr("rag.ingester.GROQ_API_KEY", "k")
        throttle.reset()
        FakeSession.reply, FakeSession.headers = (429, {}), {"Retry-After": "15"}
        assert asyncio.run(ingester._ask_groq_verdict("t", "s")) is None
        n = len(FakeSession.sent)
        assert asyncio.run(ingester._ask_groq_verdict("t", "s")) is None and len(FakeSession.sent) == n
        throttle.reset()


# --------------------------------------------------------------------------- check_groq
def _check_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("check_groq_cli", ROOT / "scripts" / "check_groq.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


class TestCheckGroq:
    def run(self, reply, headers=None):
        mod = _check_module()
        FakeSession.reply, FakeSession.headers, FakeSession.sent = reply, headers or {}, []
        report = asyncio.run(mod.check(FakeSession(), "secret-key", "openai/gpt-oss-120b", "http://x", {"max_tokens": 1000}))
        return mod, report

    def test_success(self):
        mod, report = self.run(groq_reply('{"verdict":"REAL","confidence":0.9}'), {"x-ratelimit-remaining-requests": "29", "Other": "x"})
        assert report["ok"] and report["verdict"] == "REAL"
        assert report["rate_limits"] == {"x-ratelimit-remaining-requests": "29"}      # only the rate-limit headers are surfaced
        assert "secret-key" not in str(report) and mod.explain(report)[0].startswith("OK")

    def test_the_reasoning_model_failure_is_named(self):
        mod, report = self.run(groq_reply("", finish="length"))
        assert not report["ok"] and report["stage"] == "empty" and report["finish_reason"] == "length"
        assert "GROQ_MAX_TOKENS" in "\n".join(mod.explain(report))

    @pytest.mark.parametrize("status,hint", [(404, "model name"), (401, "key"), (429, "GROQ_MAX_RPM")])
    def test_http_failures_get_a_specific_fix(self, status, hint):
        mod, report = self.run((status, {"error": "x"}))
        assert not report["ok"] and report["stage"] == "http"
        assert hint in "\n".join(mod.explain(report))

    def test_bad_json_and_network_errors(self):
        mod, report = self.run(groq_reply("no json here"))
        assert report["stage"] == "parse"

        class Boom:
            def post(self, *_a, **_k):
                raise OSError("connection refused")

        net = asyncio.run(mod.check(Boom(), "k", "m", "u", {}))
        assert net["stage"] == "network" and "connection refused" in net["error"]


# ------------------------------------------------------------------------- probe_similarity
def _probe_module():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("probe_similarity_cli", ROOT / "scripts" / "probe_similarity.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


class TestProbeSimilarity:
    def test_independent_vectors_look_unrelated(self):
        import numpy as np

        probe = _probe_module()
        vectors = np.random.default_rng(1).normal(size=(200, 384))
        stats = probe.pair_stats(vectors, n_pairs=5000)
        assert abs(stats["mean"]) < 0.05 and stats["share_ge_80"] == 0.0 and stats["entries"] == 200

    def test_collapsed_vectors_are_flagged(self):
        """Vectors dominated by one shared direction (what a weak embedding does to short low-resource text)."""
        import numpy as np

        probe = _probe_module()
        rng = np.random.default_rng(2)
        shared = rng.normal(size=384)
        collapsed = [shared * 10 + rng.normal(size=384) for _ in range(200)]
        stats = probe.pair_stats(collapsed, n_pairs=5000)
        assert stats["mean"] > 0.9 and stats["share_ge_90"] > 0.5
        assert probe.verdict_for(stats, None).startswith("COLLAPSE RISK")

    def test_relative_inflation_versus_english(self):
        probe = _probe_module()
        base = {"p95": 0.40, "share_ge_90": 0.0}
        assert probe.verdict_for({"p95": 0.55, "share_ge_90": 0.0}, base).startswith("inflated")
        assert probe.verdict_for({"p95": 0.45, "share_ge_90": 0.0}, base) == "ok"

    def test_pairs_are_always_distinct_entries_and_edge_cases(self):
        import numpy as np

        probe = _probe_module()
        two = [[1.0, 0.0], [1.0, 0.0]]                       # identical but distinct entries -> similarity 1
        assert probe.pair_stats(two, n_pairs=100)["mean"] == 1.0
        assert probe.pair_stats([[1.0, 0.0]]) is None and probe.pair_stats([]) is None
        assert probe.pair_stats(np.zeros((5, 4)), n_pairs=50)["mean"] == 0.0     # zero vectors do not crash

    def test_deterministic_for_a_seed(self):
        import numpy as np

        probe = _probe_module()
        vectors = np.random.default_rng(3).normal(size=(50, 16))
        assert probe.pair_stats(vectors, n_pairs=500, seed=7) == probe.pair_stats(vectors, n_pairs=500, seed=7)

    def test_report_flags_the_collapsed_language_and_writes_json(self, tmp_path, capsys):
        import json
        from types import SimpleNamespace

        import numpy as np

        probe = _probe_module()
        rng = np.random.default_rng(4)
        shared = rng.normal(size=64)
        data = {
            "en": rng.normal(size=(120, 64)).tolist(),
            "te": [(shared * 10 + rng.normal(size=64)).tolist() for _ in range(120)],   # collapsed
            "ta": [[1.0] * 64],                                                         # too few entries
        }

        async def fake_fetch(_url, _collection, language, _limit):
            return data[language]

        probe.fetch_vectors = fake_fetch
        out = tmp_path / "probe.json"
        args = SimpleNamespace(languages=["en", "te", "ta"], per_language=120, pairs=3000, seed=0,
                               qdrant_url="http://q", output=out)
        assert asyncio.run(probe.main_async(args)) == 0
        text = capsys.readouterr().out
        te_line = next(line for line in text.splitlines() if line.startswith("te"))
        assert "COLLAPSE RISK" in te_line
        assert next(line for line in text.splitlines() if line.startswith("en")).rstrip().endswith("ok")
        assert "not enough entries" in text
        saved = json.loads(out.read_text())
        assert saved["languages"]["ta"] is None and saved["languages"]["te"]["share_ge_90"] > 0.5
        assert saved["suggestion"]["off"] == ["te"] and saved["suggestion"]["env"] == "RAG_LANGUAGE_MIN_SIM=te=off"
        assert "add to .env:  RAG_LANGUAGE_MIN_SIM=te=off" in text


# ------------------------------------------------------- per-language floors + suggestions
class TestLanguageFloors:
    def test_parser(self):
        from config.settings import parse_language_floors

        floors = parse_language_floors("ta=off, TE=none ,hi=0.7,bn = 2 ,xx=abc,=0.5,junk")
        assert floors == {"ta": float("inf"), "te": float("inf"), "hi": 0.7, "bn": 1.0}
        assert parse_language_floors("") == {} and parse_language_floors(None) == {}

    def test_floor_lookup_falls_back_to_the_base_code(self, monkeypatch):
        import config.settings as cfg

        monkeypatch.setattr(cfg, "RAG_LANGUAGE_MIN_SIM", {"hi": 0.7, "ta": float("inf")})
        assert cfg.language_floor("hi") == 0.7 and cfg.language_floor("hi-Latn") == 0.7
        assert cfg.language_floor("en") is None and cfg.language_floor("") is None
        assert cfg.language_floor("TA") == float("inf")

    def run(self, monkeypatch, text, sim, floors, verdict="fake"):
        import config.settings as cfg

        monkeypatch.setattr(cfg, "RAG_LANGUAGE_MIN_SIM", floors)
        calls = {"embed": 0, "search": 0}

        class StubKB:
            async def search(self, _vector, top_k=5):
                calls["search"] += 1
                return [match(sim, verdict)]

        async def fake_embed(_title, _content=""):
            calls["embed"] += 1
            return [0.0] * 384

        monkeypatch.setattr("rag.rag_scorer.embed_claim", fake_embed)
        monkeypatch.setattr("rag.rag_scorer.RAG_ENABLED", True)
        monkeypatch.setattr("rag.rag_scorer.GROQ_API_KEY", None)
        monkeypatch.setattr("rag.rag_scorer.language_floor", cfg.language_floor)
        result = asyncio.run(RAGScorer(kb=StubKB()).score(text, ""))
        return result, calls

    TAMIL = "சென்னையில் புதிய மெட்ரோ பாதை திறக்கப்பட்டது"
    TELUGU = "హైదరాబాద్ మెట్రో కొత్త మార్గంలో ట్రయల్ రన్"

    def test_off_skips_the_lookup_entirely(self, monkeypatch):
        result, calls = self.run(monkeypatch, self.TAMIL, 0.97, {"ta": float("inf")})
        assert result is None and calls == {"embed": 0, "search": 0}             # not even embedded or searched

    def test_off_for_one_language_leaves_the_others_alone(self, monkeypatch):
        result, calls = self.run(monkeypatch, "Hot water cures coronavirus, share now", 0.97, {"ta": float("inf")})
        assert result is not None and result.verdict == "FAKE" and calls["search"] == 1

    def test_numeric_floor_rejects_weak_matches_in_that_language_only(self, monkeypatch):
        # Telugu text is detected as te; a 0.80 floor rejects a 0.70 match but accepts a 0.95 one.
        assert self.run(monkeypatch, self.TELUGU, 0.70, {"te": 0.80})[0] is None
        assert self.run(monkeypatch, self.TELUGU, 0.95, {"te": 0.80})[0].verdict == "FAKE"
        assert self.run(monkeypatch, "Hot water cures coronavirus, share now", 0.70, {"te": 0.80})[0] is not None

    def test_default_is_no_floors(self):
        from config.settings import RAG_LANGUAGE_MIN_SIM

        assert RAG_LANGUAGE_MIN_SIM == {}                                         # behaviour unchanged unless configured

    def test_diagnostics_mirror_respects_floors(self):
        assert diag.decide([match(0.97)], llm_available=False, language="ta", floor=float("inf")).verdict is None
        assert diag.decide([match(0.70)], llm_available=False, floor=0.80).verdict is None
        assert diag.decide([match(0.95)], llm_available=False, floor=0.80).verdict == "FAKE"


class TestSuggestions:
    def stats(self, entries, p95, ge90):
        return {"entries": entries, "p95": p95, "share_ge_90": ge90}

    def test_only_measured_collapses_with_enough_entries_are_switched_off(self):
        probe = _probe_module()
        rows = {
            "en": self.stats(400, 0.45, 0.003), "hi": self.stats(400, 0.61, 0.0),
            "te": self.stats(400, 0.94, 0.134), "ta": self.stats(400, 0.95, 0.241),
            "ml": self.stats(66, 0.51, 0.0), "ur": None,
            "bn": self.stats(60, 0.99, 0.5),                       # looks collapsed but only 60 entries: undecided
        }
        advice = probe.suggest_floors(rows)
        assert advice["off"] == ["te", "ta"]
        assert advice["env"] == "RAG_LANGUAGE_MIN_SIM=te=off,ta=off"
        assert advice["watch"] == ["hi"] and set(advice["undecided_too_few_entries"]) == {"ml", "ur", "bn"}

    def test_nothing_to_suggest(self):
        probe = _probe_module()
        advice = probe.suggest_floors({"en": self.stats(400, 0.4, 0.0)})
        assert advice["off"] == [] and advice["env"] == ""

    def test_the_suggested_env_line_round_trips_through_the_parser(self):
        from config.settings import parse_language_floors

        probe = _probe_module()
        line = probe.suggest_floors({"te": self.stats(400, 0.94, 0.1), "ta": self.stats(400, 0.95, 0.2)})["env"]
        assert parse_language_floors(line.split("=", 1)[1]) == {"te": float("inf"), "ta": float("inf")}


def test_probe_model_comparison_is_relative_to_english():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("probe_model_cli", ROOT / "scripts" / "probe_model.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    mean = lambda m: {"mean": m}  # noqa: E731
    en_now, en_cand = mean(0.20), mean(0.78)  # e5-style: every score is higher, English included
    kw = {"current_en": en_now, "candidate_en": en_cand}
    # Telugu collapsed under the current model (+0.48 over English) but sits level with English under e5 (+0.03)
    assert module.compare(mean(0.68), mean(0.81), **kw).startswith("FIXES the collapse")
    # a uniform rise from ~0.2-0.3 to ~0.8 is a scale change, not degradation
    assert module.compare(mean(0.28), mean(0.81), **kw).startswith("about the same")
    # a language that becomes MORE inflated relative to English under the candidate is flagged
    assert module.compare(mean(0.25), mean(0.95), **kw).startswith("WORSE relative")
    assert module.compare(mean(0.35), mean(0.78), **kw).startswith("better")
    assert module.compare(None, mean(0.5), **kw).startswith("n/a")
    assert module.compare(mean(0.5), mean(0.5)).startswith("n/a (needs English")
