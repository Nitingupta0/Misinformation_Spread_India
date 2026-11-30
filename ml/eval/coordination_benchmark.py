"""
Synthetic coordination benchmark with *planted ground truth*.

Real coordination (CIB) has no public ground-truth labels, so detection quality
cannot be measured on organic data such as PHEME. This module builds a simulated
platform in which coordinated "rings" are planted among organic users, with the
confounders that fool naive detectors:

* **Popularity.** Content popularity is heavy-tailed (Zipf): many unrelated
  accounts share the same viral URLs, hashtags and tweets.
* **Bursts.** A share of all activity is squeezed into a few "news" hours, so
  unrelated accounts often post in the same hour.
* **Fan communities.** Groups of organic accounts that genuinely overlap on a
  couple of popular hashtags in the same hour — similar, but not coordinated.
* **Camouflage.** Ring members also post ordinary organic content.

Coordinated rings share a private *playbook* (a few rare URLs and campaign
hashtags) and post in tight waves.

IMPORTANT: results on this simulator measure whether an algorithm separates the
patterns *as simulated here*. They are evidence of method behaviour, not an
estimate of accuracy on real platform data.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from statistics import mean, pstdev
from typing import Callable, Optional

from actors.cluster import detect_coordination

BASE_TIME = datetime(2026, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class Scenario:
    n_organic: int = 500
    n_rings: int = 6
    ring_size: tuple[int, int] = (5, 10)
    n_communities: int = 4
    community_size: tuple[int, int] = (8, 15)
    n_urls: int = 300
    n_hashtags: int = 100
    n_viral_tweets: int = 5
    camouflage_events: tuple[int, int] = (2, 4)
    wave_participation: float = 0.85
    hashtag_only_rings: bool = False  # campaigns coordinated by hashtags alone (no shared URLs)
    hours: int = 72
    burst_share: float = 0.3
    seed: int = 0


def _zipf_weights(n: int, s: float = 1.1) -> list[float]:
    return [1.0 / ((rank + 1) ** s) for rank in range(n)]


def _event(user: str, when: datetime, tweet_id: str, *, urls=(), hashtags=(), mentions=(), retweet=None) -> dict:
    raw: dict = {
        "entities": {
            "urls": [{"expanded_url": url} for url in urls],
            "hashtags": [{"text": tag} for tag in hashtags],
            "user_mentions": [{"id_str": m} for m in mentions],
        }
    }
    if retweet is not None:
        raw["retweeted_status"] = {"id_str": retweet}
    return {"user_id": user, "timestamp": when, "tweet_id": tweet_id, "raw": raw}


def generate(scenario: Scenario) -> tuple[list[dict], dict[str, Optional[str]], dict[str, str]]:
    """Return ``(events, ring_truth, kind)``.

    ``ring_truth`` maps each user to its ring id (``None`` if not coordinated);
    ``kind`` maps each user to ``"ring"``, ``"community"`` or ``"organic"``.
    """
    rng = random.Random(scenario.seed)
    urls = [f"https://site{i % 40}.example/story/{i}" for i in range(scenario.n_urls)]
    url_w = _zipf_weights(scenario.n_urls)
    tags = [f"topic{i}" for i in range(scenario.n_hashtags)]
    tag_w = _zipf_weights(scenario.n_hashtags)
    viral = [f"viral-{i}" for i in range(scenario.n_viral_tweets)]
    burst_hours = rng.sample(range(scenario.hours), 6)

    events: list[dict] = []
    truth: dict[str, Optional[str]] = {}
    kind: dict[str, str] = {}
    counter = 0

    def next_id() -> str:
        nonlocal counter
        counter += 1
        return f"t{counter}"

    def organic_time() -> datetime:
        if rng.random() < scenario.burst_share:
            hour = rng.choice(burst_hours)
        else:
            hour = rng.randrange(scenario.hours)
        return BASE_TIME + timedelta(hours=hour, minutes=rng.randrange(60), seconds=rng.randrange(60))

    def organic_event(user: str) -> dict:
        used_url = [rng.choices(urls, url_w)[0]] if rng.random() < 0.6 else []
        used_tag = [rng.choices(tags, tag_w)[0]] if rng.random() < 0.5 else []
        rt = rng.choice(viral) if rng.random() < 0.1 else None
        return _event(user, organic_time(), next_id(), urls=used_url, hashtags=used_tag, retweet=rt)

    # Organic users.
    for i in range(scenario.n_organic):
        user = f"u{i}"
        truth[user], kind[user] = None, "organic"
        for _ in range(2 + int(rng.expovariate(0.5))):
            events.append(organic_event(user))

    # Fan communities: legitimately overlapping, NOT coordinated.
    for c in range(scenario.n_communities):
        size = rng.randint(*scenario.community_size)
        shared_tags = rng.sample(tags[:10], 2)  # popular hashtags
        hour = rng.randrange(scenario.hours)
        for m in range(size):
            user = f"fan{c}_{m}"
            truth[user], kind[user] = None, "community"
            for _ in range(rng.randint(2, 3)):
                when = BASE_TIME + timedelta(hours=hour, minutes=rng.randrange(60))
                events.append(_event(user, when, next_id(), hashtags=shared_tags, urls=[rng.choices(urls, url_w)[0]]))
            events.append(organic_event(user))

    # Coordinated rings: private playbook + tight waves + camouflage.
    for r in range(scenario.n_rings):
        ring = f"ring{r}"
        size = rng.randint(*scenario.ring_size)
        playbook_urls = [] if scenario.hashtag_only_rings else [f"https://rare{r}-{k}.example/post" for k in range(4)]
        playbook_tags = [f"campaign{r}a", f"campaign{r}b"]
        waves = [rng.randrange(scenario.hours) for _ in range(3)]
        for m in range(size):
            user = f"{ring}_m{m}"
            truth[user], kind[user] = ring, "ring"
            for wave_hour in waves:
                if rng.random() > scenario.wave_participation:
                    continue
                when = BASE_TIME + timedelta(hours=wave_hour, minutes=rng.randrange(10))
                events.append(_event(
                    user, when, next_id(),
                    urls=rng.sample(playbook_urls, rng.randint(1, 2)) if playbook_urls else [],
                    hashtags=[rng.choice(playbook_tags)],
                ))
            for _ in range(rng.randint(*scenario.camouflage_events)):
                events.append(organic_event(user))

    rng.shuffle(events)
    return events, truth, kind


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------

LEGACY = {"idf": False, "min_shared_content": 0}
# Popularity-robust: IDF weighting + at least two shared *content* features of any kind.
ROBUST_ANY = {"idf": True, "min_shared_content": 2}
# Artifact evidence: IDF weighting + at least two shared URLs/retweets (not hashtags alone).
ROBUST_ARTIFACTS = {"idf": True, "min_shared_content": 2, "evidence_prefixes": ("url", "retweet")}
PROFILES = {"legacy": LEGACY, "robust_any": ROBUST_ANY, "robust_artifacts": ROBUST_ARTIFACTS}
METHODS = ("components", "louvain")
SCENARIOS = {
    "default": {},
    "low_participation": {"wave_participation": 0.5},
    "hashtag_only_rings": {"hashtag_only_rings": True},
}
MIN_SIMILARITY_GRID = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7)
MIN_CLUSTER_SIZE = 3


def score_run(clusters: list[dict], truth: dict[str, Optional[str]], kind: dict[str, str]) -> dict:
    flagged = {member for cluster in clusters for member in cluster["members"]}
    ring_users = {u for u, ring in truth.items() if ring}
    tp = len(flagged & ring_users)
    fp = len(flagged - ring_users)
    fn = len(ring_users - flagged)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    def rate(selected: str) -> float:
        group = [u for u, k in kind.items() if k == selected]
        return len(flagged & set(group)) / len(group) if group else 0.0

    # A ring counts as recovered if >= 70% of its members sit in one cluster.
    rings = {ring for ring in truth.values() if ring}
    recovered = 0
    for ring in rings:
        members = {u for u, r in truth.items() if r == ring}
        best = max((len(members & set(c["members"])) for c in clusters), default=0)
        if best >= 0.7 * len(members):
            recovered += 1
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "organic_flag_rate": rate("organic"),
        "community_flag_rate": rate("community"),
        "rings_recovered": recovered / len(rings) if rings else 0.0,
        "clusters": len(clusters),
    }


def _run(events: list[dict], *, method: str, min_similarity: float, profile: dict) -> list[dict]:
    return detect_coordination(
        events,
        method=method,
        min_similarity=min_similarity,
        min_cluster_size=MIN_CLUSTER_SIZE,
        **profile,
    )


def _agg(rows: list[dict]) -> dict:
    out = {}
    for key in rows[0]:
        values = [row[key] for row in rows]
        out[key] = round(mean(values), 4)
        out[f"{key}_sd"] = round(pstdev(values), 4)
    return out


def _tune_and_test(
    base: Scenario,
    profile: dict,
    method: str,
    dev_seeds: tuple[int, ...],
    test_seeds: tuple[int, ...],
    cache: dict,
) -> dict:
    def data(seed: int):
        key = (tuple(sorted(base.__dict__.items())), seed)
        if key not in cache:
            cache[key] = generate(Scenario(**{**base.__dict__, "seed": seed}))
        return cache[key]

    dev = [data(s) for s in dev_seeds]
    test = [data(s) for s in test_seeds]
    best_threshold, best_f1 = MIN_SIMILARITY_GRID[0], -1.0
    for threshold in MIN_SIMILARITY_GRID:
        f1 = mean(
            score_run(_run(ev, method=method, min_similarity=threshold, profile=profile), tr, kd)["f1"]
            for ev, tr, kd in dev
        )
        if f1 > best_f1:
            best_threshold, best_f1 = threshold, f1
    rows = [
        score_run(_run(ev, method=method, min_similarity=best_threshold, profile=profile), tr, kd)
        for ev, tr, kd in test
    ]
    return {"method": method, "min_similarity": best_threshold, "dev_f1": round(best_f1, 4), **_agg(rows)}


def run_benchmark(
    *,
    dev_seeds: tuple[int, ...] = (100, 101, 102),
    test_seeds: tuple[int, ...] = tuple(range(8)),
    scenario: Scenario | None = None,
    scenarios: dict[str, dict] | None = None,
    progress: Callable[[str], None] = lambda _msg: None,
) -> dict:
    """For every scenario x profile x method: tune ``min_similarity`` on dev seeds,
    report on held-out test seeds."""
    base = scenario or Scenario()
    scenarios = scenarios or SCENARIOS
    cache: dict = {}
    results: dict = {}
    example = None
    for scenario_name, overrides in scenarios.items():
        scen = Scenario(**{**base.__dict__, **overrides})
        if example is None:
            events, truth, kind = generate(Scenario(**{**scen.__dict__, "seed": test_seeds[0]}))
            example = {
                "events": len(events),
                "users": len(truth),
                "ring_users": sum(1 for r in truth.values() if r),
                "community_users": sum(1 for k in kind.values() if k == "community"),
            }
        results[scenario_name] = {"overrides": overrides, "configs": {}}
        for profile_name, profile in PROFILES.items():
            # Both methods on the headline scenario; components only on stress tests (runtime).
            methods = METHODS if scenario_name == "default" else ("components",)
            for method in methods:
                name = f"{profile_name}_{method}"
                res = _tune_and_test(scen, profile, method, dev_seeds, test_seeds, cache)
                results[scenario_name]["configs"][name] = {"profile": {k: list(v) if isinstance(v, tuple) else v for k, v in profile.items()}, **res}
                progress(f"[{scenario_name}] {name}: thr={res['min_similarity']} F1={res['f1']:.3f}")

    return {
        "simulation": True,
        "disclaimer": (
            "Synthetic data with planted rings. Measures algorithm behaviour on the simulated patterns; "
            "it is not an accuracy estimate on real platform data."
        ),
        "base_scenario": {k: (list(v) if isinstance(v, tuple) else v) for k, v in base.__dict__.items()},
        "dev_seeds": list(dev_seeds),
        "test_seeds": list(test_seeds),
        "example_dataset": example,
        "min_cluster_size": MIN_CLUSTER_SIZE,
        "scenarios": results,
    }
