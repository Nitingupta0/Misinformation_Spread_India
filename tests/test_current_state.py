from __future__ import annotations

import json
import sys
import tempfile
import unittest
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from netsentry.data_pipeline.loader import load_pheme_rnr
from netsentry.data_pipeline.truncate import truncate_by_count, truncate_by_time
from netsentry.graph_builder.graph_builder import build_temporal_graph


def _tweet(
    tweet_id: str,
    user_id: str,
    created_at: str,
    text: str,
    *,
    in_reply_to_status_id: str | None = None,
    mentions: list[dict] | None = None,
) -> dict:
    return {
        "id_str": tweet_id,
        "text": text,
        "created_at": created_at,
        "in_reply_to_status_id_str": in_reply_to_status_id,
        "user": {
            "id_str": user_id,
            "screen_name": f"user_{user_id}",
            "followers_count": 10,
            "friends_count": 5,
            "verified": False,
        },
        "entities": {"user_mentions": mentions or []},
    }


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def _write_sample_pheme(root_dir: Path) -> Path:
    pheme_root = root_dir / "pheme-rnr-dataset"
    thread_dir = pheme_root / "charliehebdo" / "rumours" / "thread-1"

    _write_json(
        thread_dir / "source-tweet" / "source-1.json",
        _tweet("source-1", "user-source", "Wed Jan 07 12:00:00 +0000 2015", "source"),
    )
    _write_json(
        thread_dir / "reactions" / "reply-1.json",
        _tweet(
            "reply-1",
            "user-reply-1",
            "Wed Jan 07 12:10:00 +0000 2015",
            "reply one",
            in_reply_to_status_id="source-1",
            mentions=[{"id_str": "user-source", "screen_name": "user_user-source"}],
        ),
    )
    _write_json(
        thread_dir / "reactions" / "reply-2.json",
        _tweet(
            "reply-2",
            "user-reply-2",
            "Wed Jan 07 13:00:00 +0000 2015",
            "reply two",
            in_reply_to_status_id="reply-1",
            mentions=[{"id_str": "user-reply-1", "screen_name": "user_user-reply-1"}],
        ),
    )
    return pheme_root


class CurrentStateTests(unittest.TestCase):
    def test_loader_resolves_nested_pheme_root_and_sorts_events(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root_dir = Path(tmp_dir)
            _write_sample_pheme(root_dir)

            threads = load_pheme_rnr(root_dir)

        self.assertEqual(len(threads), 1)
        thread = threads[0]
        self.assertEqual(thread["thread_id"], "thread-1")
        self.assertEqual(thread["event"], "charliehebdo")
        self.assertEqual(thread["label"], "rumour")
        self.assertEqual(thread["stats"]["reaction_count"], 2)
        self.assertEqual(thread["stats"]["event_count"], 3)
        self.assertEqual([event["tweet_id"] for event in thread["events"]], ["source-1", "reply-1", "reply-2"])

    def test_early_window_truncation_by_time_and_count(self) -> None:
        events = [
            {"timestamp": datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)},
            {"timestamp": datetime(2026, 1, 1, 12, 10, tzinfo=timezone.utc)},
            {"timestamp": datetime(2026, 1, 1, 13, 0, tzinfo=timezone.utc)},
        ]

        self.assertEqual(len(truncate_by_time(events, minutes=30)), 2)
        self.assertEqual(len(truncate_by_time(events, minutes=60)), 3)
        self.assertEqual(truncate_by_count(events, count=2), events[:2])

    def test_graph_builder_creates_temporal_graph_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root_dir = Path(tmp_dir)
            _write_sample_pheme(root_dir)
            thread = load_pheme_rnr(root_dir)[0]

        graph = build_temporal_graph(thread)
        edge_counts = Counter(edge["edge_type"] for edge in graph["edges"])
        node_ids = {node["node_id"] for node in graph["nodes"]}

        self.assertEqual(graph["thread_id"], "thread-1")
        self.assertEqual(graph["cascade_size"], 3)
        self.assertEqual(graph["depth"], 2)
        self.assertEqual(graph["span_seconds"], 3600.0)
        self.assertEqual(edge_counts["authored"], 3)
        self.assertEqual(edge_counts["reply"], 2)
        self.assertEqual(edge_counts["reply_user"], 2)
        self.assertEqual(edge_counts["mention"], 2)
        self.assertIn("tweet:source-1", node_ids)
        self.assertIn("tweet:reply-2", node_ids)
        self.assertIn("user:user-source", node_ids)
        self.assertIn("user:user-reply-2", node_ids)


if __name__ == "__main__":
    unittest.main()
