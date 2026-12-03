# Grade-recovery test plan (2026-11-30) — one page

## Goal / stakes
Make `POST /v1/check` reliable and consistent for minor wording deviations from
already-seeded stories before the evaluation in 2 days (~50% of the semester grade).
Observed symptom: a one-word deviation from a pre-seeded story can flip or distort
the verdict. This is a **new reliability task**, not a reopening of the closed
Phase 6 trained-adoption decision.

## Constraints (binding)
- ALWAYS stay on branch `arpan`; no checkout/worktrees; no commits/pushes by this work.
- No application change unless >=95% sure after measured evidence; no hallucination.
- Court/grill/doubt for decisions; keep `docs/progress.md` + `.opencode/TASK_TRACKER.md` current.
- No local `--cov` (Windows teardown flake). Baseline: 477 passed / 0 failed.
- Four unrelated uncommitted security edits from a concurrent process/user stay untouched.

## Risk assessment (risk-based-testing)
| Item | Impact | Probability | Score | Zone |
|---|---:|---:|---:|---|
| Verdict flips on one-word deviation from seeded story | 5 (grade) | 5 (reproduced) | 25 | CRITICAL |
| Negated seeded story still inherits seed verdict | 5 | 2 (fixed+guarded) | 10 | HIGH |
| Long/edited text truncated before scoring | 4 | 4 | 16 | CRITICAL |
| Multilingual / Indic deviation uncontrolled | 4 | 3 | 12 | HIGH |
| Repeat submission drifts | 3 | 3 | 9 | MEDIUM |

Failure-mode analysis is required for every score >=10 (in the risk artifact produced in Step 4).

## Evidence artifacts
- Risk matrix / failure modes: `docs/grade-risk-matrix.md` (R1 flip=25 CRITICAL, R3 truncation=16, R5 RAG edge=16; 13 named missing tests; UNKNOWNs explicit).
- Code-path map: see `.court/grade-recovery-case.md` (0.70 cluster gate, seed-representative scoring, 200-char cuts, RAG bands/floors).
- Consistency baseline (pending): `docs/consistency-baseline.md`.

## Coverage matrix (requirements -> tests)
All 50 demo stories are the golden source. Each gets these perturbation cases:
| Scenario | Type | Oracle (property, not exact string) | Priority |
|---|---|---|---|
| Exact seed text | happy | verdict == seed label | P0 |
| One-word synonym swap | boundary | verdict unchanged | P0 |
| Single-character typo | error | verdict unchanged | P0 |
| One word deleted | edge | verdict unchanged | P0 |
| Word order changed slightly | edge | verdict unchanged | P1 |
| Number/date changed | edge | flagged or UNVERIFIED, never silently inherited | P0 |
| Direct negation | known bug | verdict FAKE vs trusted real seed | P0 |
| Repeat submission | concurrency | identical verdict, no drift | P1 |
| Indic seed + deviation | world | verdict unchanged | P1 |
| Text >200 chars | boundary | no silent truncation-driven flip | P1 |

## Method (ai-system-testing / exploratory-testing)
- Golden dataset >=50 cases (one per seeded story) with metadata `category`, `difficulty`.
- Property/statistical assertions: consistency rate >=0.95, not exact-string matching.
- Run in-process (`pipeline.process_item`) AND HTTP (`/v1/check` via TestClient) so serializer behaviour is covered.
- Structured session logs (SBTM charters) for exploratory spikes; every finding must reproduce.
- Every reproducible bug becomes a red-first regression test (bug-reproduction skill).

## Entry criteria
- Branch `arpan`; 477-test suite green; demo seed data available; no application edits yet.

## Exit criteria (demo-ready)
- Consistency >=0.95 on the golden perturbation set, with zero P0 flips.
- Negation regression tests (4) remain green; no veracity regression vs guard baseline.
- Full suite green (>=477 passed / 0 failed); live `/v1/check` smoke for 3 seeded stories + 3 deviations.
- One-page demo script in `docs/` showing the exact commands/stories to present.
- Docs kept current throughout, **including `README.md`** (`docs/progress.md`, `.opencode/TASK_TRACKER.md`, this plan, risk matrix, baseline/eval reports, and a short README status/usage note). No stale claims about test counts or model behaviour.

## Time-box / buffer
- Day 1: evidence + root cause + court decision (70% of day); 30% buffer for surprises.
- Day 2: implement + verify + demo script (75%); 25% buffer for re-testing.
- Testing starts immediately, not at the end; do not back-load.
