from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from netsentry.coordination.cluster import build_similarity_edges, detect_coordination, vectorize_trace
from netsentry.eval.virality import assign_virality_bins, compute_virality_thresholds


class CoordinationSimilarityTests(unittest.TestCase):
    def test_vectorize_trace_prefixes_behavior_features(self) -> None:
        trace = {
            "hashtags": {"news": 2},
            "domains": {"example.com": 1},
            "urls": {"https://example.com/a": 1},
            "mentioned_users": {"u2": 1},
            "retweeted_tweet_ids": {"rt1": 1},
            "active_hours": {"2026-01-01T10": 3},
        }

        vector = vectorize_trace(trace)

        self.assertEqual(vector["hashtag:news"], 2.0)
        self.assertEqual(vector["domain:example.com"], 1.0)
        self.assertEqual(vector["url:https://example.com/a"], 1.0)
        self.assertEqual(vector["mention:u2"], 1.0)
        self.assertEqual(vector["retweet:rt1"], 1.0)
        self.assertEqual(vector["hour:2026-01-01T10"], 3.0)

    def test_build_similarity_edges_uses_cosine_and_threshold(self) -> None:
        traces = {
            "u1": {"hashtags": {"news": 1}, "domains": {"example.com": 1}},
            "u2": {"hashtags": {"news": 1}, "domains": {"example.com": 1}},
            "u3": {"hashtags": {"sports": 1}, "domains": {"other.com": 1}},
        }

        edges = build_similarity_edges(traces, min_similarity=0.5)

        self.assertEqual(len(edges), 1)
        self.assertEqual(edges[0]["src_user_id"], "u1")
        self.assertEqual(edges[0]["dst_user_id"], "u2")
        self.assertAlmostEqual(edges[0]["similarity"], 1.0)
        self.assertEqual(edges[0]["shared_features"], ["domain:example.com", "hashtag:news"])

    def test_detect_coordination_returns_connected_clusters(self) -> None:
        traces = {
            "u1": {"hashtags": {"news": 1}, "domains": {"example.com": 1}},
            "u2": {"hashtags": {"news": 1}, "domains": {"example.com": 1}},
            "u3": {"hashtags": {"sports": 1}, "domains": {"other.com": 1}},
        }

        clusters = detect_coordination(traces, min_similarity=0.5)

        self.assertEqual(len(clusters), 1)
        self.assertEqual(clusters[0]["members"], ["u1", "u2"])
        self.assertEqual(clusters[0]["size"], 2)
        self.assertAlmostEqual(clusters[0]["avg_similarity"], 1.0)
        self.assertGreater(clusters[0]["suspicion_score"], 0.0)


class ViralityBinTests(unittest.TestCase):
    def test_compute_thresholds_are_per_event(self) -> None:
        threads = [
            {"thread_id": "a-low", "event": "a", "stats": {"reaction_count": 1}},
            {"thread_id": "a-mid", "event": "a", "stats": {"reaction_count": 5}},
            {"thread_id": "a-high", "event": "a", "stats": {"reaction_count": 20}},
            {"thread_id": "b-low", "event": "b", "stats": {"reaction_count": 10}},
            {"thread_id": "b-mid", "event": "b", "stats": {"reaction_count": 50}},
            {"thread_id": "b-high", "event": "b", "stats": {"reaction_count": 100}},
        ]

        thresholds = compute_virality_thresholds(threads)

        self.assertEqual(thresholds["a"], {"low_max": 1.0, "medium_max": 5.0})
        self.assertEqual(thresholds["b"], {"low_max": 10.0, "medium_max": 50.0})

    def test_assign_virality_bins_adds_labels_without_mutating_input(self) -> None:
        threads = [
            {"thread_id": "a-low", "event": "a", "stats": {"reaction_count": 1}},
            {"thread_id": "a-mid", "event": "a", "stats": {"reaction_count": 5}},
            {"thread_id": "a-high", "event": "a", "stats": {"reaction_count": 20}},
        ]

        labeled = assign_virality_bins(threads)

        self.assertEqual([thread["virality_label"] for thread in labeled], ["low", "medium", "high"])
        self.assertEqual([thread["virality_class"] for thread in labeled], [0, 1, 2])
        self.assertEqual([thread["virality_score"] for thread in labeled], [1.0, 5.0, 20.0])
        self.assertNotIn("virality_label", threads[0])


if __name__ == "__main__":
    unittest.main()
