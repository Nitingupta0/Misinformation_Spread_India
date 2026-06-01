from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

try:
    import torch  # noqa: F401
    from netsentry.data_pipeline.temporal_adapter import (
        EDGE_FEATURES,
        NODE_FEATURES,
        build_temporal_data,
    )
    HAS_PYG = True
except Exception:  # pragma: no cover - optional dependency
    HAS_PYG = False


@unittest.skipUnless(HAS_PYG, "torch/torch_geometric not installed")
class TemporalAdapterTests(unittest.TestCase):
    def test_build_temporal_data_shapes_and_flags(self) -> None:
        graph = {
            "nodes": [
                {
                    "node_id": "user:u1",
                    "type": "user",
                    "user_id": "u1",
                    "followers_count": 10,
                    "friends_count": 5,
                    "verified": True,
                },
                {
                    "node_id": "tweet:t1",
                    "type": "tweet",
                    "tweet_id": "t1",
                    "user_id": "u1",
                    "kind": "source",
                    "timestamp": datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc),
                    "text": "hello",
                },
                {
                    "node_id": "tweet:t2",
                    "type": "tweet",
                    "tweet_id": "t2",
                    "user_id": "u1",
                    "kind": "reaction",
                    "timestamp": datetime(2026, 1, 1, 0, 1, tzinfo=timezone.utc),
                    "text": "reply",
                },
            ],
            "edges": [
                {
                    "src": "user:u1",
                    "dst": "tweet:t1",
                    "edge_type": "authored",
                    "delta_seconds": 0.0,
                    "event_index": 0,
                },
                {
                    "src": "tweet:t1",
                    "dst": "tweet:t2",
                    "edge_type": "reply",
                    "delta_seconds": 60.0,
                    "event_index": 1,
                },
            ],
        }

        data = build_temporal_data(graph)

        self.assertEqual(data.x.shape[0], 3)
        self.assertEqual(data.x.shape[1], len(NODE_FEATURES))
        self.assertEqual(data.msg.shape[0], 2)
        self.assertEqual(data.msg.shape[1], len(EDGE_FEATURES))
        self.assertEqual(len(data.node_ids), 3)

        user_index = data.node_ids.index("user:u1")
        tweet_index = data.node_ids.index("tweet:t1")
        is_user_index = NODE_FEATURES.index("is_user")
        is_tweet_index = NODE_FEATURES.index("is_tweet")

        self.assertEqual(float(data.x[user_index, is_user_index]), 1.0)
        self.assertEqual(float(data.x[user_index, is_tweet_index]), 0.0)
        self.assertEqual(float(data.x[tweet_index, is_user_index]), 0.0)
        self.assertEqual(float(data.x[tweet_index, is_tweet_index]), 1.0)


if __name__ == "__main__":
    unittest.main()
