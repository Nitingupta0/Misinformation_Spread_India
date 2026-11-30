# Coordinated-amplification detection

Status: **method fixed and measured on a simulator; live ingestion endpoint and dashboard panel available; not yet run on real data; no live signal from RSS input.**

## What was wrong

1. **The live path fabricated coordination.** `actors/adapters.py` turned every anonymous
   share timestamp of a story into a made-up account (`amplifier:<story>:<n>`) whose behaviour was
   identical by construction. Any story with at least one share therefore produced a
   "coordinated cluster" with similarity 1.0, and the verdict text then said *"Coordinated
   amplification signals were detected for this story."* Stories with no share data (every demo
   story) never produced anything. Neither case carried information.
2. **The similarity ignored popularity.** Plain cosine over shared hashtags / URLs / mentions / posting hour
   links accounts that merely follow the same viral content or are active in the same news hour.
3. **`scripts/run_coordination.py` was a stub** that called `detect_coordination()` with no data and
   discarded the result, so no coordination result existed anywhere in the project.

## What changed

* `actors/cluster.py` gained three opt-in, backward-compatible controls (defaults reproduce the old behaviour):
  `idf` (weight shared items by rarity), `min_shared_content` + `evidence_prefixes`
  (require at least *k* shared **artifacts** — URLs or retweeted posts — before two accounts can be linked;
  hashtags and the posting hour alone never link accounts) and `max_feature_df` (bounds work on large corpora).
  Pair generation uses an inverted index instead of an all-pairs sweep when these are used.
* `actors/adapters.py` no longer invents accounts. `actors/detector.py` exposes
  `detect_account_coordination(events)` for real account-level events and keeps `detect_actors(items)` for the pipeline,
  which now (correctly) returns nothing for RSS-style input.
* `scripts/run_coordination.py` is real: `benchmark` (simulator, below) and `pheme` (real data, descriptive).
* Two of the existing tests asserted the buggy behaviour (a story with two anonymous shares must be flagged as
  coordinated); they were replaced by regression tests asserting the opposite.

## Measured results (simulation)

`python scripts/run_coordination.py` → `data/processed/coordination_benchmark.json`.

The simulator (587 accounts, 2,166 events in the example dataset: 46 coordinated ring members, 41 organic fan-group members,
the rest organic) plants coordinated rings that share a private playbook of rare URLs and hashtags and post in tight waves, with camouflage activity, among
organic accounts with Zipf-distributed content popularity, bursty "news hours" and **fan communities** that legitimately overlap on popular hashtags in the same hour
(hard negatives: similar but not coordinated). `min_similarity` is tuned per configuration on dev seeds [100, 101, 102] and results are reported on held-out seeds [0, 1, 2, 3, 4, 5, 6, 7] (mean ± sd over seeds; clusters of fewer than 3 accounts are ignored).

**Headline scenario**

| Configuration | min_sim | Precision | Recall | F1 (±sd) | Organic accounts flagged | Fan-group accounts flagged | Rings recovered |
|---|---|---|---|---|---|---|---|
| legacy_components | 0.6 | 0.16 | 0.66 | **0.25** ± 0.03 | 23.6% | 100% | 46% |
| legacy_louvain | 0.6 | 0.16 | 0.66 | **0.25** ± 0.03 | 23.1% | 100% | 44% |
| robust_any_components | 0.6 | 0.44 | 0.85 | **0.58** ± 0.05 | 1.3% | 93% | 83% |
| robust_any_louvain | 0.6 | 0.44 | 0.85 | **0.58** ± 0.05 | 1.3% | 93% | 83% |
| robust_artifacts_components | 0.5 | 0.75 | 0.96 | **0.84** ± 0.05 | 1.5% | 16% | 98% |
| robust_artifacts_louvain | 0.5 | 0.75 | 0.96 | **0.84** ± 0.05 | 1.5% | 16% | 98% |

**Stress: ring members take part in only half of the waves**

| Configuration | min_sim | Precision | Recall | F1 (±sd) | Organic accounts flagged | Fan-group accounts flagged | Rings recovered |
|---|---|---|---|---|---|---|---|
| legacy_components | 0.2 | 0.07 | 1.00 | **0.14** ± 0.01 | 100.0% | 100% | 100% |
| robust_any_components | 0.5 | 0.18 | 0.56 | **0.28** ± 0.05 | 12.9% | 100% | 29% |
| robust_artifacts_components | 0.5 | 0.54 | 0.41 | **0.46** ± 0.06 | 1.6% | 16% | 23% |

**Stress: campaigns coordinated by hashtags only (no shared URLs)**

| Configuration | min_sim | Precision | Recall | F1 (±sd) | Organic accounts flagged | Fan-group accounts flagged | Rings recovered |
|---|---|---|---|---|---|---|---|
| legacy_components | 0.5 | 0.10 | 0.77 | **0.18** ± 0.03 | 57.2% | 100% | 62% |
| robust_any_components | 0.6 | 0.30 | 0.44 | **0.35** ± 0.06 | 1.4% | 95% | 15% |
| robust_artifacts_components | 0.2 | 0.06 | 0.36 | **0.10** ± 0.03 | 48.5% | 70% | 4% |

### Reading it honestly

* On the headline scenario, requiring shared artifacts and weighting by rarity (`robust_artifacts`) raises F1 from 0.25 to 0.84 and cuts the share of organic
  accounts wrongly flagged from 23.6 % to 1.5 %. Louvain and connected components behave identically here because the planted rings are well separated.
* The `robust_any` profile (any two shared content features, hashtags included) still flags almost every fan group — popular hashtags plus a shared hour look like coordination to it.
* **The method degrades quickly outside its assumptions.** With half the participation F1 falls to 0.46; for hashtag-only campaigns the artifact profile fails (F1 0.10)
  and no configuration is good. Real campaigns that coordinate only through hashtags or timing alone are a blind spot.
* The simulator encodes the assumption that coordination shows up as *shared artifacts*, which is what the co-sharing literature uses
  (shared URLs, co-retweets), but a simulator built by the same author as the detector can flatter it. **These numbers are evidence of method behaviour, not
  an accuracy estimate for real platforms.**

## Live ingestion (`/v1/coordination`)

Feeds that know account identity push account-level events; the monitor keeps a bounded rolling window and flags groups of accounts that share rare URLs/retweets.

| Endpoint | Auth | Purpose |
|---|---|---|
| `POST /v1/coordination/events` | partner tier | push events (`source` + up to 1,000 events) |
| `GET /v1/coordination/clusters` | API key | currently flagged groups (`min_similarity`, `min_cluster_size`) |
| `GET /v1/coordination/status` | API key | buffer size, accounts, events per source |
| `POST /v1/coordination/simulate` | partner tier | inject a **labelled simulated** campaign and report detection quality |
| `DELETE /v1/coordination/events[?source=...]` | partner tier | clear the buffer (or one source) |

```bash
python scripts/push_events.py --sample > sample.jsonl
python scripts/push_events.py sample.jsonl --source myfeed --url http://localhost:8000
```

Event fields: `user_id` and `timestamp` required; optional `tweet_id`, `urls` (http/https, ≤10), `hashtags`, `mentions`, `retweet_of`.
`push_events.py --shift-to-now` replays an old capture as if it had just happened.

Behaviour you should know about:

* **Honest labelling.** Every event carries its `source`. A cluster reports `sources` and is `simulated: true` only if *all* of its evidence came from the simulator
  (`source="simulation"` is reserved and rejected on the ingest endpoint), so a simulated campaign cannot be mistaken for a real detection. The dashboard badges clusters SIMULATED or LIVE.
* **In-memory and bounded.** At most 50,000 events within a 72-hour window; oldest dropped first; lost on restart. Re-sending the same `(user_id, tweet_id)` is ignored.
* **Rarity is measured over all accounts**, including one-off accounts. (A first version pre-filtered to multi-event accounts, which shrank the population until a genuinely rare URL looked universal and the group vanished; there is a regression test.)
* **Simulator accuracy is not real accuracy.** `/simulate` returns precision/recall against its own planted ground truth; see the caveats above.

### Privacy and responsible use

Flagged groups are *behaviourally similar accounts*, not proof of coordination or bad faith — fan communities, newsrooms and ordinary campaigns can look alike (the benchmark's fan-group decoys are flagged 16 % of the time).
Treat output as a lead for human review. Feeds should send **pseudonymous account ids** (the simulator does), and the partner-tier requirement keeps ingestion closed by default.

## Real data

* **PHEME** (`python scripts/run_coordination.py pheme`, after `scripts/build_cache.py`) has **no coordination labels**, so it can only produce descriptive
  statistics (cluster counts/sizes, which feature kinds link accounts). The code path is tested on a synthetic cache; it has **not** been run on the real archive
  (the archive is not in the repo and could not be downloaded in the build environment). Its reply-based threads are also a poor stand-in for amplification campaigns.
* **Story pipeline:** its inputs (RSS items) identify only the publishing outlet, so there are no accounts to compare and a story's `cib_detected` stays false.
  The account-level monitor above is separate and works as soon as any feed pushes account events; real feeds (X/Twitter, Telegram, platform exports) are paid, blocked or unavailable today.

## Suggested next steps

1. Run `pheme` on the real archive and review the top clusters by hand.
2. A real account-level feed (X/Telegram/platform export) into `/v1/coordination/events`; persistence of the buffer.
3. Add temporal-synchrony features (posting within seconds of each other) and re-run the stress scenarios.
4. Label a small real sample (e.g. from a published CIB takedown dataset) to replace the simulator as the yardstick.
