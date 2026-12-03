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
    def __init__(self, status, body):
        self.status, self._body = status, body

    async def json(self):
        return self._body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False


class FakeSession:
    sent: list = []
    reply: tuple = (200, {})

    def __init__(self, *_a, **_k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_exc):
        return False

    def post(self, url, json=None, headers=None, timeout=None):
        FakeSession.sent.append(json)
        return FakeResponse(*FakeSession.reply)


def groq_reply(content, finish="stop"):
    return 200, {"choices": [{"message": {"content": content}, "finish_reason": finish}]}


@pytest.fixture
def groq(monkeypatch):
    FakeSession.sent = []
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

    def test_labelled_stories_come_from_the_demo_set_plus_regression_claims(self):
        sweep = _sweep_module()
        stories = sweep.load_labelled_stories()
        labels = {label for label, _, _ in stories}
        assert labels == {"fake", "real"}
        assert any(title == "Supreme Court upholds electoral bonds judgment" for _, title, _ in stories)
        assert sum(1 for label, _, _ in stories if label == "fake") >= 20
