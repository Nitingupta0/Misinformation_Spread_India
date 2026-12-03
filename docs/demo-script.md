# Evaluation demo script — NetSentry (fill after reliability verification)

> This file is the one-page script for the graded evaluation. Do not present any number
> that has not been measured in `docs/consistency-baseline.md` and the final full-suite run.

## 0. Setup (present this first)
```powershell
# from repo root, branch arpan
$env:API_MASTER_KEY = "demo-key-2026"
.\.venv311\Scripts\python.exe run.py --host 127.0.0.1 --port 8000 --seed-demo
```
Wait ~2–3 min (50 demo stories seed, then MiniLM loads). Degraded mode is expected
(Postgres/Redis/Qdrant absent) and does not block the demo.

## 1. Pages and health
```
GET /                     -> 200
GET /evaluator             -> 200
GET /monitoring            -> 200
GET /v1/health             -> 200 {"status":"ok","api_version":"v1",...}
GET /v1/stories/top?n=3 -H "X-API-Key: demo-key-2026" -> 200, 50 seeded stories
```

## 2. The original bug is fixed
```
POST /v1/check -H "X-API-Key: demo-key-2026" -d @negation.json
```
`negation.json` = `{"text":"Supreme Court did NOT uphold electoral bonds judgment"}`
Expected: **HTTP 200, label FAKE**, explanation names the verified story.

## 3. Consistency on minor deviations
Use the verdict of the **exact user submission** as the oracle — an untrusted tier-3
user copy is not expected to equal the trusted editorial seed verdict.

- Cold-start (clusters cleared before every case): 236 labelled cases, 214 consistent,
  **22 wording flips / 9.32%** — exact 0/50, synonym 1/4, typo 8/32, deletion 4/50,
  reorder 2/50, number/date 7/50. Flips cluster at the 0.35 / 0.60 cutoffs
  (`docs/consistency-baseline.md`).
- Seeded-mode, matching the evaluation scenario (story pre-seeded, then user deviations
  submitted without clearing clusters): pre-fix 3/186 wording flips (1.6%); after fixing
  the truncation defect, **2/136 wording variants flipped (1.47%)** — `30-typo`
  FAKE->UNVERIFIED (score 0.597924) and `31-reorder` UNVERIFIED->FAKE (score 0.600342).
  The other seeded-oracle differences are source-tier asymmetry, not wording sensitivity.

Live examples to show: story 7 (ISRO Chandrayaan-4) seeded REAL; exact, typo, reorder and
synonym user submissions now all UNVERIFIED ~0.394 and mutually consistent (the old FAKE
0.85 override from a truncation-manufactured "no" is gone). Story 30 typo and story 31
reorder show the two residual cutoff cases; state them honestly.

## 3b. Live-ingestion drip feed (the core USP)
Open `http://localhost:8000/evaluator` and scroll to **Drip-Feed Ingestion**.

1. Pick `RUMOR_ARC // AMPLIFICATION → DEBUNK` and press **LOAD**, then **AUTO-PLAY**.
   - Step 1: a tier-3 claim alone → **UNVERIFIED** (no-evidence gate).
   - Step 2–3: WhatsApp / Facebook amplification → graph grows (nodes 2 → 20 → 52,
     cascade 1 → 10 → 26), `tgnn` 0.352 → 0.432 → 0.464, `CIB_DETECTED` turns on.
   - Step 4: AltNews (tier 0) debunk → **FAKE 0.70** (fake floor).
2. Pick `BILL_ARC // UNVERIFIED → CORROBORATED → NEGATION`, LOAD, AUTO-PLAY.
   - Step 1 → UNVERIFIED; Step 2: The Hindu joins the same cluster → **REAL 0.388**
     (MiniLM cosine 0.925, cross-source corroboration, CIB stays off);
     Step 3: negated claim → **FAKE 0.70** via the contradiction guard.
3. Point at the right pane: the live arithmetic
   `tgnn = 0.35*rate + 0.40*cascade + 0.25*depth` and
   `virality = 0.45*rate + 0.35*cascade + 0.20*depth` comes from real graph features.
   Say plainly: **this is the shipped deterministic heuristic, not the trained TGN**;
   the only neural model at ingest is the frozen MiniLM encoder used for clustering.
4. Restart the server and press LOAD + AUTO-PLAY again: identical progression
   (deterministic replay; clusters are in-process, not persisted).

## 4. Test evidence
```
.\.venv311\Scripts\python.exe -m pytest tests/ --ignore=tests/e2e -q
.\.venv311\Scripts\python.exe -m pytest tests/e2e/test_ingestion_demo.py -q
```
Expected: **492 passed** (tracked suite, 2026-12-03; 636.85 s) plus **8 passed**
(ingestion-demo acceptance tests) = **500 passed / 0 failed**.

## 5. Honest limitations to state if asked
- Trained Phase 6 layer failed its gate and is NOT in the product; the shipped detector is a
  transparent heuristic + frozen MiniLM classifier, not a new trained veracity model.
- Weak-language verdicts carry reduced confidence and a public coverage warning.
- No automated verdict on a real court ruling should ship without human review.

## Do NOT present
- Any claim of >=95% model accuracy; the >=95% rule is the agent's change-confidence gate.
- Any number from the earlier inverted Phase 6 held-out set (superseded).
- The temporal/graph scores as "TGNN" or as a trained neural model's output. They are the
  shipped deterministic graph-feature heuristic; the trained TGN remains research-only.
- The ingest demo as persisted state: it is a deterministic replay over in-process clusters.
