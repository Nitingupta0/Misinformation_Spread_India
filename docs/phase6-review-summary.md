# Phase 6 held-out label review (2026-11-29)

Four independent reviewer subagents reviewed `data/heldout/phase6_review_chunk_1..4.csv` against `data/heldout/phase6_reviewer_brief.md`, judging every row without copying the constructed label. They wrote `phase6_reviewed_chunk_1..4.csv`.

| Chunk | Rows reviewed | Rows differing from constructed label | Discards |
|---|---:|---:|---:|
| 1 | 104 | 6 | 4 |
| 2 | 104 | 5 | 1 |
| 3 | 104 | 0 | 0 |
| 4 | 102 | 3 | 0 |
| **Total** | **414** | **15** | **5** |

A fifth independent spot-checker reviewed the 15 disputed rows with prior decisions hidden (`phase6_spotcheck.csv` -> `phase6_spotcheck_result.csv`). It agreed with the prior decision on 14/15; on the remaining row (a reference saying "less than 2 minutes" cannot establish "more than 1 minute") `discard` is the correct call, so that row was dropped too.

Final: **9 label corrections + 6 discards** across 15 disputed rows. Frozen reviewed set: `data/heldout/phase6_contradiction_reviewed.jsonl` — 408 rows (207 contradictions, 201 controls). Duplicate IDs were suffixed `-dupN` to keep rows distinct.

Reviewer decisions replace `constructed_label` as the ground truth for the gate. A candidate training layer is under evaluation in `docs/phase6-candidate-eval.md`; none has been adopted or wired into the product.
