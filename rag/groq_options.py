"""
Request options for Groq chat calls that work with both instruction models and reasoning models.

Reasoning models (for example ``openai/gpt-oss-120b``) spend part of ``max_tokens`` on hidden reasoning
before they write the answer. With the 100 or 40 tokens these prompts originally allowed, the whole
budget is used up thinking, the reply is cut off (``finish_reason: length``) and ``content`` is empty,
so every call "succeeds" with HTTP 200 and then fails to parse. These helpers give such models a larger
budget and a low reasoning effort, and keep the original small budget for ordinary models.

Environment overrides (read at call time, so a .env loaded by run.py is honoured):
  GROQ_MAX_TOKENS          integer, 16..8000
  GROQ_REASONING_EFFORT    low | medium | high, or "none" to send no reasoning_effort at all
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Optional

REASONING_MODEL_MARKERS = ("gpt-oss", "reasoning", "deepseek-r1", "qwq", "qwen3")
REASONING_MIN_TOKENS = 1000
_VALID_EFFORT = {"low", "medium", "high"}


def is_reasoning_model(model: str) -> bool:
    name = (model or "").lower()
    return any(marker in name for marker in REASONING_MODEL_MARKERS)


def request_options(model: str, *, default_max_tokens: int, env: Optional[Mapping[str, str]] = None) -> dict:
    """``max_tokens`` (and ``reasoning_effort`` where it applies) for a chat-completions payload."""
    env = os.environ if env is None else env
    reasoning = is_reasoning_model(model)

    max_tokens = max(default_max_tokens, REASONING_MIN_TOKENS) if reasoning else default_max_tokens
    configured = (env.get("GROQ_MAX_TOKENS") or "").strip()
    if configured.isdigit():
        max_tokens = min(max(int(configured), 16), 8000)

    options: dict = {"max_tokens": max_tokens}
    effort = (env.get("GROQ_REASONING_EFFORT") or ("low" if reasoning else "")).strip().lower()
    if effort in _VALID_EFFORT and (reasoning or env.get("GROQ_REASONING_EFFORT")):
        options["reasoning_effort"] = effort
    return options
