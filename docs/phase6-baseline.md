# Phase 6 guard baseline (measured on final reviewed held-out set)

Frozen set: `data/heldout/phase6_contradiction_reviewed.jsonl` — 408 rows after four independent reviewer subagents reviewed all 414 constructed rows, a fifth spot-checker resolved one disputed row to `discard`, and 6 ambiguous rows were dropped. Final counts: 207 CONTRADICTION pairs, 201 controls. Details in `docs/phase6-review-summary.md`.

Label construction: SUPPORTS -> negated claim is CONTRADICTION (positive) and unnegated claim is a control; REFUTES -> negated claim is a control (negating a refuted claim makes it true). NOT ENOUGH INFO excluded. This supersedes both the earlier inverted construction and all earlier baseline numbers.

| Slice | TP | FP | FN | TN | Precision | Recall | Control FPR |
|---|---:|---:|---:|---:|---:|---:|---:|
| project_demo_stories | 7 | 0 | 0 | 7 | 1.0000 | 1.0000 | 0.0000 |
| tals/vitaminc:test | 67 | 7 | 133 | 194 | 0.9054 | 0.3350 | 0.0348 |
| **Total** | **74** | **7** | **133** | **194** | **0.9136** | **0.3575** | **0.0348** |

The shipped guard misses most VitaminC contradictions (low recall) and still has 7 false FAKE verdicts on controls. A trained layer may only be adopted if it raises recall on the CONTRADICTION pairs while meeting the gate in `docs/phase6-gate.md`: precision >= 0.95, Wilson lower bound >= 0.90, control FPR <= 0.05, no veracity regression, full suite green.

Not included: XNLI (licence UNKNOWN — rejected), Telugu (no verified contradiction set).
