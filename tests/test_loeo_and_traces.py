from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from netsentry.coordination.traces import build_user_traces
from netsentry.eval.loeo import build_loeo_splits


class LoeoSplitTests(unittest.TestCase):
    def test_build_loeo_splits_holds_out_each_event(self) -> None:
        threads = [
            {"thread_id": "c1", "event": "charliehebdo", "label": "rumour"},
            {"thread_id": "c2", "event": "charliehebdo", "label": "non-rumour"},
            {"thread_id": "f1", "event": "ferguson", "label": "rumour"},
            {"thread_id": "s1", "event": "sydneysiege", "label": "non-rumour"},
        ]

        splits = build_loeo_splits(threads)

        self.assertEqual([split["held_out_event"] for split in splits], ["charliehebdo", "ferguson", "sydneysiege"])
        charlie_split = splits[0]
        self.assertEqual(charlie_split["test_ids"], ["c1", "c2"])
        self.assertEqual(charlie_split["train_ids"], ["f1", "s1"])
        self.assertEqual(charlie_split["test_count"], 2)
        self.assertEqual(charlie_split["train_count"], 2)
        self.assertEqual({thread["event"] for thread in charlie_split["test"]}, {"charliehebdo"})
        self.assertNotIn("charliehebdo", {thread["event"] for thread in charlie_split["train"]})

    def test_build_loeo_splits_rejects_missing_event(self) -> None:
        with self.assertRaises(ValueError):
            build_loeo_splits([{"thread_id": "missing-event"}])


class UserTraceTests(unittest.TestCase):
    def test_build_user_traces_extracts_coordination_features(self) -> None:
        events = [
            {
                "tweet_id": "t1",
                "user_id": "u1",
                "timestamp": datetime(2026, 1, 1, 10, 5, tzinfo=timezone.utc),
                "raw": {
                    "entities": {
                        "hashtags": [{"text": "News"}],
                        "urls": [{"expanded_url": "https://example.com/a"}],
                        "user_mentions": [{"id_str": "u2"}],
                    },
                    "retweeted_status": {"id_str": "rt1"},
                },
            },
            {
                "tweet_id": "t2",
                "user_id": "u1",
                "timestamp": datetime(2026, 1, 1, 10, 30, tzinfo=timezone.utc),
                "raw": {
                    "entities": {
                        "hashtags": [{"text": "news"}],
                        "urls": [{"url": "https://example.com/b"}],
                        "user_mentions": [{"id": 3}],
                    }
                },
            },
            {
                "tweet_id": "t3",
                "user_id": "u2",
                "timestamp": datetime(2026, 1, 1, 11, 0, tzinfo=timezone.utc),
                "raw": {"entities": {"hashtags": [{"text": "Update"}]}},
            },
            {
                "tweet_id": "missing-user",
                "user_id": None,
                "timestamp": datetime(2026, 1, 1, 11, 30, tzinfo=timezone.utc),
                "raw": {},
            },
        ]

        traces = build_user_traces(events)

        self.assertEqual(set(traces), {"u1", "u2"})
        self.assertEqual(traces["u1"]["event_count"], 2)
        self.assertEqual(traces["u1"]["tweet_ids"], ["t1", "t2"])
        self.assertEqual(traces["u1"]["hashtags"], {"news": 2})
        self.assertEqual(
            traces["u1"]["urls"],
            {"https://example.com/a": 1, "https://example.com/b": 1},
        )
        self.assertEqual(traces["u1"]["domains"], {"example.com": 2})
        self.assertEqual(traces["u1"]["mentioned_users"], {"u2": 1, "3": 1})
        self.assertEqual(traces["u1"]["retweeted_tweet_ids"], {"rt1": 1})
        self.assertEqual(traces["u1"]["active_hours"], {"2026-01-01T10": 2})
        self.assertEqual(traces["u1"]["first_seen"], datetime(2026, 1, 1, 10, 5, tzinfo=timezone.utc))
        self.assertEqual(traces["u1"]["last_seen"], datetime(2026, 1, 1, 10, 30, tzinfo=timezone.utc))
        self.assertEqual(traces["u2"]["hashtags"], {"update": 1})


if __name__ == "__main__":
    unittest.main()
