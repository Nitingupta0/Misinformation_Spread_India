# Phase 6 candidate evaluation (NOT adopted until gate passes)

Frozen reviewed set: `data\heldout\phase6_contradiction_reviewed.jsonl` — 408 rows, 207 contradictions, 201 controls.
Training data: VitaminC **train** split, 6000 pairs (3000 positives), licence CC BY-SA 3.0; case ids disjoint from H.
Embeddings: frozen `paraphrase-multilingual-MiniLM-L12-v2`; logistic regression on `[claim, evidence, |diff|, product]`. Candidate artifact: `models\trained\phase6_candidate.joblib` (not wired into the product).

| Decision layer | TP | FP | FN | TN | Precision | Wilson LB | Recall | Control FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shipped guard | 74 | 7 | 133 | 194 | 0.9136 | 0.8322 | 0.3575 | 0.0348 |
| Candidate layer | 188 | 66 | 19 | 135 | 0.7402 | 0.6829 | 0.9082 | 0.3284 |

Gate: precision >= 0.95, Wilson LB >= 0.90, control FPR <= 0.05, recall above guard, full suite green, and a one-line statement of added value. No adoption until all pass and the user approves.

**Verdict: FAILED GATE — NOT ADOPTED.** Precision 0.7402 < 0.95, Wilson LB 0.6829 < 0.90, control FPR 0.3284 > 0.05. The layer adds recall (0.9082 vs 0.3575) but at an unacceptable false-positive cost on negated-true references — exactly the reviewer's false-positive mode. Per the court sentence, keep the shipped guard and showcase; do not wire this candidate into the product. The artifact remains only as experiment evidence.
