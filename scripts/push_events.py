"""Push account-level events to a running NetSentry API (POST /v1/coordination/events).

Input is JSON Lines, one event per line:

  {"user_id": "a1", "timestamp": "2026-11-30T10:15:00Z", "tweet_id": "t9",
   "urls": ["https://example.org/x"], "hashtags": ["tag"], "mentions": ["u7"], "retweet_of": "t1"}

Only ``user_id`` and ``timestamp`` are required. Events older than the monitor window (72 h by
default) are rejected by the server; use ``--shift-to-now`` to replay an older capture as if it
had just happened (relative timing is preserved).

Examples
--------
  python scripts/push_events.py events.jsonl --source myfeed
  python scripts/push_events.py capture.jsonl --source export --shift-to-now --url http://localhost:8001
  python scripts/push_events.py --sample > sample.jsonl     # a small labelled-free demo capture

Use pseudonymous account ids: flagged groups are shown in the dashboard and API.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

BATCH = 500


def parse_ts(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def load_events(lines: Iterable[str]) -> list[dict]:
    events = []
    for number, line in enumerate(lines, 1):
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
            parse_ts(record["timestamp"])
            record["user_id"]
        except (ValueError, KeyError, TypeError) as exc:
            raise SystemExit(f"line {number}: not a valid event ({exc!r})") from exc
        events.append(record)
    return events


def shift_to_now(events: list[dict], *, now: datetime | None = None) -> list[dict]:
    """Rebase timestamps so the newest event is one minute ago, preserving relative timing."""
    if not events:
        return events
    now = now or datetime.now(timezone.utc)
    offset = now - timedelta(minutes=1) - max(parse_ts(e["timestamp"]) for e in events)
    return [{**e, "timestamp": (parse_ts(e["timestamp"]) + offset).isoformat()} for e in events]


def batches(events: list[dict], size: int = BATCH) -> Iterator[list[dict]]:
    for start in range(0, len(events), size):
        yield events[start : start + size]


def post(url: str, key: str, source: str, events: list[dict]) -> dict:
    request = urllib.request.Request(
        f"{url.rstrip('/')}/v1/coordination/events",
        data=json.dumps({"source": source, "events": events}).encode(),
        headers={"Content-Type": "application/json", "X-API-Key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:300]
        raise SystemExit(f"server answered {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"could not reach {url}: {exc.reason}") from exc


def sample_events() -> list[dict]:
    """A tiny capture: one coordinated group (shared rare URLs, tight waves) among ordinary accounts."""
    base = datetime.now(timezone.utc) - timedelta(hours=6)
    events: list[dict] = []
    rare = [f"https://rare-campaign.example/post/{k}" for k in range(3)]
    for member in range(6):
        for wave in range(3):
            events.append({
                "user_id": f"acct_ring_{member}",
                "timestamp": (base + timedelta(hours=wave * 2, minutes=member)).isoformat(),
                "tweet_id": f"ring-{member}-{wave}",
                "urls": rare[:2] if wave % 2 else rare[1:],
                "hashtags": ["campaign"],
            })
    for user in range(60):
        for post_no in range(2):
            events.append({
                "user_id": f"acct_organic_{user}",
                "timestamp": (base + timedelta(minutes=3 * user + 7 * post_no)).isoformat(),
                "tweet_id": f"org-{user}-{post_no}",
                "urls": [f"https://news{user % 9}.example/story/{user}-{post_no}"],
            })
    return events


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?", type=Path, help="JSONL file of events ('-' for stdin)")
    parser.add_argument("--source", default="manual", help="feed name: lowercase letters, digits, - and _")
    parser.add_argument("--url", default=os.getenv("NETSENTRY_URL", "http://localhost:8000"))
    parser.add_argument("--key", default=os.getenv("NETSENTRY_KEY", "demo-key-2026"), help="partner-tier API key")
    parser.add_argument("--shift-to-now", action="store_true", help="rebase timestamps so the newest is ~now")
    parser.add_argument("--sample", action="store_true", help="print a small demo capture (JSONL) and exit")
    args = parser.parse_args()

    if args.sample:
        for event in sample_events():
            print(json.dumps(event))
        return
    if args.file is None:
        parser.error("give a JSONL file, '-' for stdin, or --sample")

    lines = sys.stdin if str(args.file) == "-" else args.file.read_text(encoding="utf-8").splitlines()
    events = load_events(lines)
    if args.shift_to_now:
        events = shift_to_now(events)

    totals = {"accepted": 0, "duplicates": 0, "rejected": 0}
    for chunk in batches(events):
        result = post(args.url, args.key, args.source, chunk)
        for name in totals:
            totals[name] += result[name]
    print(f"pushed {len(events)} events from '{args.source}': {totals}")
    print(f"see clusters: {args.url.rstrip('/')}/v1/coordination/clusters  (or the dashboard's System Overview tab)")


if __name__ == "__main__":
    main()
