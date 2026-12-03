"""Prove, in one request, whether Groq works with your current settings.

    python scripts/check_groq.py

Sends one small classification request using exactly the options the app uses (model, token budget,
reasoning effort from .env) and reports the HTTP status, latency, finish_reason, token usage, the
parsed verdict and your remaining rate-limit headroom. It never prints the API key.
Exit code 0 only if Groq answered with a parseable verdict.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

from _bootstrap import bootstrap_src

bootstrap_src()

PROMPT = (
    "You are a fact-check assistant. Answer with strict JSON only: "
    '{"verdict": "FAKE"|"REAL"|"UNVERIFIED", "confidence": 0.0-1.0}\n\n'
    "CLAIM: The Supreme Court of India upheld its judgment striking down the electoral bonds scheme.\n"
    "FACT-CHECKER CONTEXT: [Example] (real): The Supreme Court struck down the electoral bonds scheme in 2024."
)
RATE_HEADERS = ("retry-after", "x-ratelimit-remaining-requests", "x-ratelimit-limit-requests",
                "x-ratelimit-remaining-tokens", "x-ratelimit-limit-tokens")


def parse_verdict(text: str) -> tuple[str, float] | None:
    start, end = text.find("{"), text.rfind("}") + 1
    try:
        data = json.loads(text[start:end])
        verdict = str(data["verdict"]).upper()
        return (verdict, float(data["confidence"])) if verdict in {"FAKE", "REAL", "UNVERIFIED"} else None
    except (ValueError, KeyError, TypeError):
        return None


async def check(session, api_key: str, model: str, url: str, options: dict) -> dict:
    """One request; returns a report dict (never raises for HTTP-level problems)."""
    payload = {"model": model, "messages": [{"role": "user", "content": PROMPT}], "temperature": 0.0, **options}
    started = time.monotonic()
    try:
        async with session.post(url, json=payload, headers={"Authorization": f"Bearer {api_key}"}) as resp:
            body = await resp.json()
            headers = {k: v for k, v in dict(resp.headers).items() if k.lower() in RATE_HEADERS}
            status = resp.status
    except Exception as exc:
        return {"ok": False, "stage": "network", "error": f"{type(exc).__name__}: {exc}"}

    report = {"ok": False, "status": status, "latency_s": round(time.monotonic() - started, 2), "rate_limits": headers,
              "model": model, "options": options}
    if status != 200:
        report.update(stage="http", error=json.dumps(body)[:300])
        return report
    choice = (body.get("choices") or [{}])[0]
    text = (choice.get("message") or {}).get("content") or ""
    report.update(finish_reason=choice.get("finish_reason"), usage=body.get("usage"), reply=text.strip()[:200])
    parsed = parse_verdict(text)
    if not text.strip():
        report.update(stage="empty", error="empty content: a reasoning model ran out of tokens; raise GROQ_MAX_TOKENS")
    elif parsed is None:
        report.update(stage="parse", error="reply is not the expected JSON")
    else:
        report.update(ok=True, verdict=parsed[0], confidence=parsed[1])
    return report


def explain(report: dict) -> list[str]:
    if report["ok"]:
        return [f"OK: Groq answered {report['verdict']} (confidence {report['confidence']}) in {report['latency_s']}s."]
    stage, status = report.get("stage"), report.get("status")
    lines = [f"FAILED at stage '{stage}': {report.get('error', '')}"]
    if status == 404:
        lines.append("Fix: the model name is not available to your key. List valid ids: GET https://api.groq.com/openai/v1/models")
    elif status in (401, 403):
        lines.append("Fix: the API key is missing, wrong or not allowed to use this model.")
    elif status == 429:
        lines.append("Fix: rate limited. Wait for retry-after, and set GROQ_MAX_RPM to your plan's requests-per-minute.")
    elif stage == "empty":
        lines.append("Fix: set GROQ_MAX_TOKENS=1000 (reasoning models) or choose a non-reasoning GROQ_MODEL.")
    return lines


async def main() -> int:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    import aiohttp

    from rag.groq_options import request_options
    from rag.rag_scorer import GROQ_API_URL

    api_key = os.getenv("GROQ_API_KEY")
    model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    if not api_key:
        print("GROQ_API_KEY is not set (checked the environment and .env): the app will use the similarity fallback only.")
        return 1
    options = request_options(model, default_max_tokens=100)
    print(f"Model: {model}   options: {options}   key: set")
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
        report = await check(session, api_key, model, GROQ_API_URL, options)
    for key in ("status", "latency_s", "finish_reason", "usage", "reply", "rate_limits"):
        if key in report:
            print(f"{key}: {report[key]}")
    print()
    print("\n".join(explain(report)))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
