"""Popularity-robust coordination detection, planted-ring benchmark and CLI."""

from __future__ import annotations

import importlib.util
import json
import pickle
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from actors.cluster import detect_coordination
from actors.detector import ROBUST_PROFILE, detect_account_coordination
from ml.eval.coordination_benchmark import Scenario, generate, run_benchmark, score_run

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
ROOT = Path(__file__).resolve().parents[2]


def ev(user, minutes, *, urls=(), tags=(), retweet=None, n=[0]):  # noqa: B006 - cheap unique ids
    n[0] += 1
    raw = {"entities": {"urls": [{"expanded_url": u} for u in urls], "hashtags": [{"text": t} for t in tags]}}
    if retweet:
        raw["retweeted_status"] = {"id_str": retweet}
    return {"user_id": user, "timestamp": T0 + timedelta(minutes=minutes), "tweet_id": f"x{n[0]}", "raw": raw}


class TestPopularityRobustness:
    def test_viral_url_is_not_coordination(self):
        """40 unrelated accounts each share the same viral URL + viral tweet once."""
        events = [ev(f"u{i}", i, urls=["https://viral.example/a"], retweet="viral-1") for i in range(40)]
        # Plus some unique noise so IDF has something to contrast against.
        events += [ev(f"u{i}", 500 + i, urls=[f"https://own{i}.example/x"]) for i in range(40)]

        legacy = detect_coordination(events, min_similarity=0.3, min_cluster_size=3)
        robust = detect_account_coordination(events, min_similarity=0.3)
        assert legacy, "sanity: the legacy method does link accounts that only share a viral item"
        assert robust == []

    def test_same_hour_alone_never_links_accounts(self):
        events = [ev(f"u{i}", 5, urls=[f"https://own{i}.example/p"]) for i in range(10)]
        assert detect_account_coordination(events, min_similarity=0.05) == []

    def test_hashtags_alone_do_not_count_as_artifact_evidence(self):
        events = [ev(f"u{i}", i, tags=["popular", "sametag"]) for i in range(8)] * 2
        assert detect_account_coordination(events, min_similarity=0.1) == []
        # ...but the "any content" profile does link them (the documented trade-off).
        any_content = detect_coordination(events, min_similarity=0.1, min_cluster_size=3, idf=False, min_shared_content=2)
        assert any_content

    def test_rare_shared_artifacts_form_a_cluster(self):
        urls = ["https://rare.example/1", "https://rare.example/2", "https://rare.example/3"]
        ring = [ev(f"bot{i}", wave * 600 + i, urls=urls[:2] if wave % 2 else urls[1:]) for i in range(5) for wave in range(3)]
        noise = [ev(f"u{i}", 7 * i, urls=[f"https://own{i}.example/p"]) for i in range(60)]
        clusters = detect_account_coordination(ring + noise, min_similarity=0.5)
        assert len(clusters) == 1
        assert set(clusters[0]["members"]) == {f"bot{i}" for i in range(5)}

    def test_legacy_defaults_unchanged(self):
        """No new option => the original exhaustive behaviour (and result shape)."""
        events = [ev("a", 1, urls=["https://x.example/1"]), ev("b", 1, urls=["https://x.example/1"])]
        clusters = detect_coordination(events, min_similarity=0.5)
        assert [c["members"] for c in clusters] == [["a", "b"]]

    def test_empty_and_tiny_inputs(self):
        assert detect_account_coordination([]) == []
        assert detect_account_coordination([ev("solo", 1, urls=["https://x.example"])]) == []
        assert ROBUST_PROFILE["idf"] is True


class TestPlantedRings:
    def test_generator_is_deterministic_and_labelled(self):
        s = Scenario(n_organic=60, n_rings=2, n_communities=1, seed=3)
        a, truth_a, kind_a = generate(s)
        b, truth_b, _ = generate(s)
        assert len(a) == len(b) and truth_a == truth_b
        assert {"ring", "community", "organic"} == set(kind_a.values())
        assert sum(1 for r in truth_a.values() if r) == sum(1 for k in kind_a.values() if k == "ring")

    def test_robust_method_recovers_planted_rings_with_few_false_flags(self):
        events, truth, kind = generate(Scenario(n_organic=200, n_rings=3, n_communities=2, seed=11))
        clusters = detect_account_coordination(events, min_similarity=0.5)
        scores = score_run(clusters, truth, kind)
        assert scores["recall"] >= 0.8
        assert scores["organic_flag_rate"] <= 0.05

    def test_score_run_metrics(self):
        truth = {"a": "r1", "b": "r1", "c": None, "d": None}
        kind = {"a": "ring", "b": "ring", "c": "organic", "d": "community"}
        perfect = score_run([{"members": ["a", "b"]}], truth, kind)
        assert perfect["f1"] == 1.0 and perfect["rings_recovered"] == 1.0
        sloppy = score_run([{"members": ["a", "c", "d"]}], truth, kind)
        assert sloppy["precision"] < 1.0 and sloppy["organic_flag_rate"] == 1.0
        assert score_run([], truth, kind)["f1"] == 0.0

    def test_run_benchmark_structure_and_disclaimer(self):
        report = run_benchmark(
            dev_seeds=(100,), test_seeds=(0,),
            scenario=Scenario(n_organic=120, n_rings=3, n_communities=2),
            scenarios={"default": {}},
        )
        assert report["simulation"] is True and "not an accuracy estimate" in report["disclaimer"]
        configs = report["scenarios"]["default"]["configs"]
        assert {"legacy_components", "robust_artifacts_components", "robust_any_louvain"} <= set(configs)
        assert configs["robust_artifacts_components"]["f1"] > configs["legacy_components"]["f1"]


def _load_script():
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location("run_coordination_cli", ROOT / "scripts" / "run_coordination.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.remove(str(ROOT / "scripts"))


class TestCli:
    def test_pheme_mode_runs_on_a_cache(self, tmp_path, monkeypatch, capsys):
        events, _truth, _kind = generate(Scenario(n_organic=80, n_rings=2, n_communities=1, seed=5))
        cache = tmp_path / "cache.pkl"
        cache.write_bytes(pickle.dumps([{"events": events}]))
        out = tmp_path / "pheme.json"

        module = _load_script()
        monkeypatch.setattr(sys, "argv", ["run_coordination", "pheme", "--cache", str(cache), "--output", str(out)])
        module.main()

        report = json.loads(out.read_text(encoding="utf-8"))
        assert report["ground_truth"].startswith("none")
        assert {"legacy_components", "robust_artifacts_louvain"} <= set(report["methods"])
        assert report["events"] == len(events)
        assert "wrote" in capsys.readouterr().out

    def test_pheme_mode_missing_cache_explains_next_step(self, tmp_path, monkeypatch):
        module = _load_script()
        monkeypatch.setattr(sys, "argv", ["run_coordination", "pheme", "--cache", str(tmp_path / "none.pkl")])
        try:
            module.main()
        except SystemExit as exc:
            assert "build_cache.py" in str(exc)
        else:  # pragma: no cover
            raise AssertionError("expected SystemExit")
