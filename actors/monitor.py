"""
Rolling account-event buffer + coordination analysis for live ingestion.

Account-level events (who shared which URL / retweeted which post, and when) are
pushed in by feeds that *do* know account identity — X/Telegram monitors, platform
exports, or the built-in simulator — and the monitor keeps a bounded recent window
and answers "which groups of accounts currently behave suspiciously alike?".

Properties worth knowing:

* **In-memory only.** The buffer is per-process and is lost on restart.
* **Bounded.** At most ``max_events`` events inside a sliding ``window``; oldest are dropped first.
* **Source-labelled.** Every event carries the feed it came from (e.g. ``"simulation"``).
  A cluster reports its sources and ``simulated=True`` only if *all* its evidence is simulated,
  so simulated campaigns can never be mistaken for real detections.
* **Idempotent.** Re-sending the same ``(user_id, tweet_id)`` is ignored.
"""

from __future__ import annotations

import threading
from collections import Counter, OrderedDict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable, Optional

from actors.detector import detect_account_coordination

SIMULATION_SOURCE = "simulation"


@dataclass(frozen=True)
class IngestResult:
    accepted: int
    duplicates: int
    rejected: int
    buffer_events: int


def _aware(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def to_trace_event(record: dict) -> dict:
    """Convert a flat ingestion record into the trace-event shape used by the detector."""
    raw: dict[str, Any] = {
        "entities": {
            "urls": [{"expanded_url": u} for u in record.get("urls") or []],
            "hashtags": [{"text": t} for t in record.get("hashtags") or []],
            "user_mentions": [{"id_str": m} for m in record.get("mentions") or []],
        }
    }
    if record.get("retweet_of"):
        raw["retweeted_status"] = {"id_str": record["retweet_of"]}
    return {
        "user_id": str(record["user_id"]),
        "timestamp": _aware(record["timestamp"]),
        "tweet_id": record.get("tweet_id"),
        "raw": raw,
        "_source": record.get("source", "unknown"),
    }


class CoordinationMonitor:
    def __init__(self, *, max_events: int = 50_000, window: timedelta = timedelta(hours=72)) -> None:
        self.max_events = max_events
        self.window = window
        self._events: "OrderedDict[tuple[str, str], dict]" = OrderedDict()
        self._anon_counter = 0
        self._version = 0
        self._cache: Optional[tuple[tuple, dict]] = None
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ writes
    def add(self, records: Iterable[dict], *, now: Optional[datetime] = None) -> IngestResult:
        now = _aware(now) if now else datetime.now(timezone.utc)
        accepted = duplicates = rejected = 0
        with self._lock:
            for record in records:
                try:
                    event = to_trace_event(record)
                except (KeyError, TypeError, ValueError):
                    rejected += 1
                    continue
                if event["timestamp"] < now - self.window or event["timestamp"] > now + timedelta(minutes=5):
                    rejected += 1
                    continue
                tweet_id = event["tweet_id"]
                if tweet_id is None:
                    self._anon_counter += 1
                    key = (event["user_id"], f"anon-{self._anon_counter}")
                else:
                    key = (event["user_id"], str(tweet_id))
                if key in self._events:
                    duplicates += 1
                    continue
                self._events[key] = event
                accepted += 1
            self._evict(now)
            if accepted:
                self._version += 1
            size = len(self._events)
        return IngestResult(accepted, duplicates, rejected, size)

    def clear(self, *, source: Optional[str] = None) -> int:
        """Drop all events (or only those from ``source``). Returns how many were removed."""
        with self._lock:
            if source is None:
                removed = len(self._events)
                self._events.clear()
            else:
                doomed = [k for k, e in self._events.items() if e["_source"] == source]
                for key in doomed:
                    del self._events[key]
                removed = len(doomed)
            if removed:
                self._version += 1
        return removed

    def _evict(self, now: datetime) -> None:
        cutoff = now - self.window
        stale = [k for k, e in self._events.items() if e["timestamp"] < cutoff]
        for key in stale:
            del self._events[key]
        while len(self._events) > self.max_events:
            self._events.popitem(last=False)

    # ------------------------------------------------------------------- reads
    def stats(self) -> dict:
        with self._lock:
            sources = Counter(e["_source"] for e in self._events.values())
            accounts = {e["user_id"] for e in self._events.values()}
            return {
                "buffer_events": len(self._events),
                "accounts": len(accounts),
                "sources": dict(sources),
                "window_hours": self.window.total_seconds() / 3600,
                "max_events": self.max_events,
            }

    def analyze(self, *, min_similarity: float = 0.5, min_cluster_size: int = 3) -> dict:
        """Cluster currently-buffered accounts. Cached until the buffer changes."""
        with self._lock:
            key = (self._version, min_similarity, min_cluster_size)
            if self._cache and self._cache[0] == key:
                return self._cache[1]
            snapshot = list(self._events.values())
            version = self._version

        # All accounts take part (no activity pre-filter): rarity weighting must be measured
        # against the whole population, otherwise dropping one-off accounts shrinks the
        # denominator and a genuinely rare artifact can look universal.
        events = snapshot
        sources_by_account: dict[str, set[str]] = {}
        for e in snapshot:
            sources_by_account.setdefault(e["user_id"], set()).add(e["_source"])

        clusters = detect_account_coordination(
            events, min_similarity=min_similarity, min_cluster_size=min_cluster_size
        )
        out_clusters = []
        for cluster in clusters:
            sources = sorted({s for m in cluster["members"] for s in sources_by_account.get(m, ())})
            feature_kinds = Counter(
                f.split(":", 1)[0] for edge in cluster["edges"] for f in edge["shared_features"]
            )
            out_clusters.append(
                {
                    "cluster_id": cluster["cluster_id"],
                    "size": cluster["size"],
                    "members": cluster["members"],
                    "avg_similarity": round(cluster["avg_similarity"], 4),
                    "suspicion_score": round(cluster["suspicion_score"], 4),
                    "shared_feature_kinds": dict(feature_kinds.most_common(4)),
                    "sources": sources,
                    "simulated": sources == [SIMULATION_SOURCE],
                }
            )
        result = {
            "clusters": out_clusters,
            "flagged_accounts": len({m for c in out_clusters for m in c["members"]}),
            "analyzed_accounts": len(sources_by_account),
            "buffer_events": len(snapshot),
            "min_similarity": min_similarity,
            "min_cluster_size": min_cluster_size,
            "method": "idf-weighted similarity; accounts must share >= 2 URLs/retweets (see docs/coordination.md)",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        with self._lock:
            if self._version == version:
                self._cache = ((version, min_similarity, min_cluster_size), result)
        return result


# Process-wide instance shared by the API routes.
shared_monitor = CoordinationMonitor()
