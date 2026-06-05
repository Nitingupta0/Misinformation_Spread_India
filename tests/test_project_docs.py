from __future__ import annotations

import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]


class ProjectDocsTests(unittest.TestCase):
    def test_approach_tracks_phase_1_baseline_before_gnn_upgrade(self) -> None:
        approach = (ROOT_DIR / "approach.md").read_text(encoding="utf-8")

        self.assertIn("Phase 1A: Baseline metrics and calibration", approach)
        self.assertIn("baseline_metrics.json", approach)
        self.assertIn("Phase 1B: Temporal GNN upgrade", approach)

    def test_progress_tracks_active_phase_and_verification_command(self) -> None:
        progress = (ROOT_DIR / "progress.md").read_text(encoding="utf-8")

        self.assertIn("Current phase: Phase 1A baseline metrics and calibration", progress)
        self.assertIn("Run `scripts/train_baseline.py`", progress)
        self.assertIn("python -m unittest discover -s tests", progress)


if __name__ == "__main__":
    unittest.main()
