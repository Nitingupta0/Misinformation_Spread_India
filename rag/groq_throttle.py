"""
Back-pressure for Groq calls.

Seeding the demo (or ingesting a large batch) asks the LLM about many claims in a burst. A free or
low tier key then answers HTTP 429 for every call after the first few, and each failed call logs a
warning and falls back anyway. This module makes that orderly:

* After a 429 the LLM is **paused** (honouring ``Retry-After``, clamped to 1..120 s); while paused,
  callers skip the request immediately and use the fallback, instead of hammering a limit that is
  already exhausted.
* Optional spacing ``GROQ_MAX_RPM`` (calls per minute, default 0 = off) smooths bursts so the limit is
  not reached in the first place. Set it to your plan's requests-per-minute limit.

State is per process and in memory.
"""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Callable, Mapping
from typing import Optional

MIN_PAUSE_S = 1.0
MAX_PAUSE_S = 120.0
DEFAULT_PAUSE_S = 10.0


def parse_retry_after(headers: Optional[Mapping[str, str]]) -> Optional[float]:
    """Seconds from a ``Retry-After`` header (numeric form only), or ``None``."""
    if not headers:
        return None
    value = headers.get("Retry-After") or headers.get("retry-after")
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


class GroqThrottle:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._paused_until = 0.0
        self._next_slot = 0.0
        self._lock: Optional[asyncio.Lock] = None

    def pause_remaining(self) -> float:
        """Seconds the LLM stays paused after a 429 (0 when callable)."""
        return max(0.0, self._paused_until - self._clock())

    def note_rate_limited(self, retry_after: Optional[float]) -> float:
        """Pause LLM calls; returns the pause length in seconds."""
        pause = min(max(retry_after if retry_after is not None else DEFAULT_PAUSE_S, MIN_PAUSE_S), MAX_PAUSE_S)
        self._paused_until = max(self._paused_until, self._clock() + pause)
        return pause

    def reset(self) -> None:
        self._paused_until = 0.0
        self._next_slot = 0.0

    async def wait_turn(self, env: Optional[Mapping[str, str]] = None) -> None:
        """Space calls out to ``GROQ_MAX_RPM`` per minute (no-op when unset or 0)."""
        env = os.environ if env is None else env
        raw = (env.get("GROQ_MAX_RPM") or "").strip()
        rpm = int(raw) if raw.isdigit() else 0
        if rpm <= 0:
            return
        if self._lock is None:
            self._lock = asyncio.Lock()
        async with self._lock:
            now = self._clock()
            wait = max(0.0, self._next_slot - now)
            self._next_slot = max(now, self._next_slot) + 60.0 / rpm
        if wait:
            await asyncio.sleep(wait)


# Shared by the scorer and the ingester so one 429 pauses both.
throttle = GroqThrottle()
