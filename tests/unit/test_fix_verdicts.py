"""scripts/fix_verdicts.py: only live-fed points marked real whose headline says otherwise are relabelled."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def script():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("fix_verdicts_cli", ROOT / "scripts" / "fix_verdicts.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    return module


def test_plan_relabels_only_wrong_real_points(script):
    points = [
        (1, {"title": "Monkey dancing at Ram idol? Video Is Not Real", "content": "", "verdict": "real"}),
        (2, {"title": "वायरल वीडियो का सच", "content": "", "verdict": "real"}),
        (3, {"title": "The claim is true: the scheme was announced", "content": "", "verdict": "real"}),
        (4, {"title": "A viral post is fake", "content": "", "verdict": "fake"}),               # not 'real': untouched
        (5, {"title": "Video Is Not Real", "content": "", "verdict": "real", "dataset": "fakecovid (CC0-1.0)"}),  # imported
    ]
    assert script.plan_relabels(points) == [
        (1, "real", "fake", "Monkey dancing at Ram idol? Video Is Not Real"),
        (2, "real", "misleading", "वायरल वीडियो का सच"),
    ]
