# Evaluation demo script — NetSentry (fill after reliability verification)

> This file is the one-page script for the graded evaluation. Do not present any number
> that has not been measured in `docs/consistency-baseline.md` and the final full-suite run.

## 0. Setup (present this first)
```powershell
# from repo root, branch arpan
$env:API_MASTER_KEY = "demo-key-2026"
.\.venv311\Scripts\python.exe run.py --host 127.0.0.1 --port 8000 --seed-demo
# use .\.venv\Scripts\python.exe if your environment is named .venv
```
Wait ~2–3 min (50 demo stories seed, then MiniLM loads). Degraded mode is expected
(Postgres/Redis/Qdrant absent) and does not block the demo.

## 1. Pages and health
```
GET /                     -> 200
GET /evaluator             -> 200
GET /monitoring            -> 200
GET /v1/health             -> 200 {"status":"ok","api_version":"v1",...}
GET /v1/stories/top?n=3 -H "X-API-Key: demo-key-2026" -> 200 (3 of 50 seeded stories)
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

1. Pick `RUMOR_ARC // 7 STAGES` and press **LOAD**, then **AUTO-PLAY**.
   - Steps 1–5: a tier-3 claim then WhatsApp / Facebook / Twitter / Facebook amplification
     → **UNVERIFIED** throughout, graph grows NODES 2 → 16 → 38 → 79 → 136,
     CASCADE 1 → 8 → 19 → 40 → 69, `tgnn` 0.352 → 0.428 → 0.451 → 0.492 → 0.550,
     CIB OFF → ON, actor cluster grows to 28.
   - Steps 6–7: AltNews and Newschecker (tier 0) → **FAKE 0.70**, cascade 70/71,
     `TIER0_FLOOR` + `TIER0_VERDICT` gate chips.
2. Pick `BILL_ARC // 20 STAGES`, LOAD, AUTO-PLAY. This is the full-depth arc:
   - Steps 1–5: tier-3 claim + WhatsApp/Facebook/Twitter amplification (spreads 2/4/6/8),
     then Thinanthi tier-2 → **UNVERIFIED** (cascade 3 → 25).
   - Step 6: The Hindu joins, but a single trusted report is **withheld** by the source
     gate → still **UNVERIFIED**.
   - Step 7: PTI resolves the gate → **REAL** (`LABEL_PROPAGATION` chip); steps 8–10
     (NDTV, Indian Express, PIB) stay **REAL**.
   - Steps 11–13: AltNews/BOOM/Factly confirmations → **REAL** with `TIER0_CEILING`.
   - Steps 14–15: two negations → **FAKE 0.70** via `CONTRADICTION_GUARD`
     (cosine 0.812/0.967 vs nearest cluster).
   - Steps 16–20: The Hindu/ANI/AltNews/PIB/Hindu recovery → **REAL** each time;
     affirmative duplicates leave the negation clusters and rejoin the verified story.
     Final cascade 38, actors 8, tgnn 0.488.
3. Walk the left rail: 8 pipeline stages light up per step (INGEST → LANGUAGE →
   MINILM EMBED MATCH → CLUSTER STATE → 4 SCORERS → WEIGHTED FUSION →
   OVERRIDES/GATES → VERDICT), with the gate chips and the score-evolution chart.
4. Right pane: the live arithmetic
   `tgnn = 0.35*rate + 0.40*cascade + 0.25*depth` and
   `virality = 0.45*rate + 0.35*cascade + 0.20*depth` comes from the real radial
   cascade graph and feature table. Say plainly: **this is the shipped deterministic
   heuristic, not the trained TGN**; the only neural model at ingest is the frozen
   MiniLM encoder used for clustering.
5. Restart the server and press LOAD + AUTO-PLAY again: identical progression
   (deterministic replay; clusters are in-process, not persisted).

## 4. Test evidence
```
.\.venv311\Scripts\python.exe -m pytest tests/ --ignore=tests/e2e -q
.\.venv311\Scripts\python.exe -m pytest tests/e2e/test_ingestion_demo.py -q
```
Expected: **492 passed** (core tracked suite, 2026-12-03) plus **9 passed**
(ingestion-demo acceptance tests) = **501 passed / 0 failed**.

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
