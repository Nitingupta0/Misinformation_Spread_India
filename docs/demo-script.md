# Evaluation demo script — NetSentry (fill after reliability verification)

> This file is the one-page script for the graded evaluation. Do not present any number
> that has not been measured in `docs/consistency-baseline.md` and the final full-suite run.

## 0. Setup (present this first)
```powershell
# from repo root, branch arpan
$env:API_MASTER_KEY = "demo-key-2026"
.\.venv311\Scripts\python.exe run.py --host 127.0.0.1 --port 8000 --seed-demo
```
Wait for ~120 s (50 demo stories seed, then MiniLM loads). Degraded mode is expected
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

## 4. Test evidence
```
.\.venv311\Scripts\python.exe -m pytest tests/ -q
```
Expected: **481 passed / 0 failed** (post-fix full suite, 2026-11-30; 487.22 s).

## 5. Honest limitations to state if asked
- Trained Phase 6 layer failed its gate and is NOT in the product; the shipped detector is a
  transparent heuristic + frozen MiniLM classifier, not a new trained veracity model.
- Weak-language verdicts carry reduced confidence and a public coverage warning.
- No automated verdict on a real court ruling should ship without human review.

## Do NOT present
- Any claim of >=95% model accuracy; the >=95% rule is the agent's change-confidence gate.
- Any number from the earlier inverted Phase 6 held-out set (superseded).
