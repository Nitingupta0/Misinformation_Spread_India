from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from netsentry.data_pipeline.features import (
    FEATURE_NAMES,
    extract_graph_features,
    vectorize_feature_dict,
)
from netsentry.eval.targets import compute_time_to_peak_hours


class FeatureExtractionTests(unittest.TestCase):
    def test_extract_graph_features_counts_nodes_edges_and_deltas(self) -> None:
        graph = {
            "nodes": [
                {"node_id": "user:u1", "type": "user"},
                {"node_id": "user:u2", "type": "user"},
                {"node_id": "tweet:t1", "type": "tweet"},
                {"node_id": "tweet:t2", "type": "tweet"},
            ],
            "edges": [
                {"edge_type": "authored", "delta_seconds": 0.0},
                {"edge_type": "reply", "delta_seconds": 30.0},
                {"edge_type": "reply_user", "delta_seconds": 30.0},
                {"edge_type": "mention", "delta_seconds": 60.0},
            ],
            "cascade_size": 4,
            "depth": 2,
            "span_seconds": 120.0,
        }

        features = extract_graph_features(graph)

        self.assertEqual(features["node_count"], 4.0)
        self.assertEqual(features["user_count"], 2.0)
        self.assertEqual(features["tweet_count"], 2.0)
        self.assertEqual(features["edge_authored"], 1.0)
        self.assertEqual(features["edge_reply"], 1.0)
        self.assertEqual(features["edge_reply_user"], 1.0)
        self.assertEqual(features["edge_mention"], 1.0)
        self.assertEqual(features["cascade_size"], 4.0)
        self.assertEqual(features["depth"], 2.0)
        self.assertEqual(features["span_seconds"], 120.0)
        self.assertEqual(features["min_delta_seconds"], 0.0)
        self.assertEqual(features["max_delta_seconds"], 60.0)
        self.assertAlmostEqual(features["mean_delta_seconds"], 30.0)

        vector = vectorize_feature_dict(features, FEATURE_NAMES)
        self.assertEqual(len(vector), len(FEATURE_NAMES))


class TargetComputationTests(unittest.TestCase):
    def test_time_to_peak_hours_uses_peak_activity_bin(self) -> None:
        start = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
        events = [
            {"timestamp": start + timedelta(minutes=5)},
            {"timestamp": start + timedelta(minutes=10)},
            {"timestamp": start + timedelta(hours=1, minutes=5)},
            {"timestamp": start + timedelta(hours=1, minutes=10)},
            {"timestamp": start + timedelta(hours=1, minutes=20)},
        ]

        time_to_peak = compute_time_to_peak_hours(events)

        self.assertEqual(time_to_peak, 1.0)


if __name__ == "__main__":
    unittest.main()
