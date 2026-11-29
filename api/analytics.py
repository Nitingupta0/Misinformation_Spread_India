"""
Aggregate analytics over recently scored stories.

Pure functions (no I/O) so they are trivially testable; ``api/routes/stats.py``
feeds them whatever the store holds. Everything here is derived from real
``DetectionResult`` objects — there are no illustrative numbers.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from models.detector import DetectionResult

LABELS = ("FAKE", "UNVERIFIED", "REAL")
SCORE_BINS = 10
TIMELINE_HOURS = 24


def _aware(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def _mean(values: list[float]) -> Optional[float]:
    return round(sum(values) / len(values), 3) if values else None


def summarise(results: Iterable[DetectionResult], now: Optional[datetime] = None) -> dict:
    """Summarise results into counts, distributions and an hourly timeline."""
    items = list(results)
    now = _aware(now) if now else datetime.now(timezone.utc)

    by_label = Counter(r.label for r in items)
    by_language = Counter(r.language for r in items)

    # A story can be backed by several sources; count each source mention by tier.
    tier_mentions: Counter[int] = Counter()
    for r in items:
        for s in r.source_breakdown:
            tier_mentions[int(s.get("tier", 3))] += 1

    histogram = [0] * SCORE_BINS
    for r in items:
        histogram[min(int(max(r.final_score, 0.0) * SCORE_BINS), SCORE_BINS - 1)] += 1

    # Hourly timeline, oldest -> newest, always TIMELINE_HOURS buckets so the
    # chart has a stable shape even when the feed is quiet.
    start = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=TIMELINE_HOURS - 1)
    timeline = [
        {"hour": (start + timedelta(hours=i)).isoformat(), **{label: 0 for label in LABELS}, "total": 0}
        for i in range(TIMELINE_HOURS)
    ]
    for r in items:
        idx = int((_aware(r.scored_at) - start).total_seconds() // 3600)
        if 0 <= idx < TIMELINE_HOURS:
            bucket = timeline[idx]
            bucket["total"] += 1
            if r.label in LABELS:
                bucket[r.label] += 1

    cib = [r for r in items if r.cib_detected]
    temporal = [r.tgnn_score for r in items if r.tgnn_score is not None]

    return {
        "total": len(items),
        "by_label": {label: by_label.get(label, 0) for label in LABELS},
        "by_language": dict(by_language.most_common()),
        "source_mentions_by_tier": {str(t): tier_mentions.get(t, 0) for t in (0, 1, 2, 3)},
        "score_histogram": histogram,
        "timeline_24h": timeline,
        "coordinated": {
            "stories_flagged": len(cib),
            "clusters": len({r.actor_cluster_id for r in cib if r.actor_cluster_id}),
        },
        "awaiting_tier1_confirmation": sum(1 for r in items if r.awaiting_tier1_confirmation),
        "weak_coverage_verdicts": sum(1 for r in items if r.rag_language_coverage in ("weak", "none")),
        "mean_confidence": _mean([r.confidence for r in items]),
        "mean_temporal_risk": _mean(temporal),
        "generated_at": now.isoformat(),
    }
