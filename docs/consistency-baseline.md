# Consistency baseline — CURRENT product, no code changes

This is the **current NetSentry product baseline**. It was measured against the unmodified codebase: no application source was changed, nothing was trained, and no verdict thresholds were tuned. The numbers below are exactly what `scripts/eval_consistency.py` printed.

For each of the 50 `run.py::DEMO_STORIES`, the seed text is `title + content` (the `text` a `/v1/check` caller would submit). Each case builds a `NewsItem` the same way `api/routes/check.py` does for user submissions (`source_key=unverified_twitter`, credibility `0.30`, tier `3`, `language="en"`, `label=None`) and calls `pipeline.process_item()`. Before every case, `pipeline._cluster_items` and `pipeline._cluster_centroids` are saved and cleared, and restored afterwards, so each verdict is computed from one fresh cluster. Cosine similarity uses the real cached `paraphrase-multilingual-MiniLM-L12-v2` model with `HF_HUB_OFFLINE=1`; it is evidence only, not a threshold.

Oracle: consistency means invariance to wording, NOT agreement with the editorial seed label. `/v1/check` receives an untrusted tier-3 user claim, so an exact copy can legitimately score differently from a trusted seeded article. The reference is therefore the verdict for the EXACT user submission of the same story. For `exact`, `synonym`, `typo`, `deletion` and `reorder`, the verdict must equal that reference. For `number_date`, inheritance of the reference verdict is recorded as a **risk signal**, not correctness. `seed_label` is retained in the JSONL as metadata only.

## Totals

| Metric | Value |
| --- | --- |
| Total cases written | 236 |
| Cases with a usable label oracle | 236 |
| Unlabeled cases (excluded from flip counts) | 0 |
| Consistent (verdict == exact-submission reference) | 214 |
| Flipped (verdict != exact-submission reference) | 22 |
| Flip rate (flipped / labeled cases) | 9.32% |

## Per-category outcomes

| Category | Total cases | Labeled | Consistent | Flipped | Flip rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| exact | 50 | 50 | 50 | 0 | 0.00% |
| synonym | 4 | 4 | 3 | 1 | 25.00% |
| typo | 32 | 32 | 24 | 8 | 25.00% |
| deletion | 50 | 50 | 46 | 4 | 8.00% |
| reorder | 50 | 50 | 48 | 2 | 4.00% |
| number_date | 50 | 50 | 43 | 7 | 14.00% |

For `number_date`, consistent means the verdict silently inherited the exact-submission reference; that is a risk signal, not a correctness result.

## number_date inheritance

| Metric | Value |
| --- | --- |
| Labeled number_date cases | 50 |
| Inherited exact-submission reference (flip risk) | 43 |
| Changed verdict | 7 |

Perturbations skipped because no target was found: synonym=46, typo=18, deletion=0, reorder=0.

## Worst 10 cases (flipped first, then lowest cosine)

| Case | Category | Reference (exact) | Result | Seed label (metadata) | Cosine | Score |
| --- | --- | --- | --- | --- | ---: | ---: |
| 32-number_date | number_date | UNVERIFIED | FAKE | real | 0.733747 | 0.604041 |
| 33-number_date | number_date | REAL | UNVERIFIED | fake | 0.817865 | 0.512895 |
| 38-number_date | number_date | REAL | UNVERIFIED | fake | 0.848345 | 0.453558 |
| 11-typo | typo | REAL | UNVERIFIED | real | 0.852666 | 0.360295 |
| 15-typo | typo | FAKE | UNVERIFIED | fake | 0.861401 | 0.594576 |
| 44-deletion | deletion | FAKE | UNVERIFIED | fake | 0.863433 | 0.597898 |
| 43-typo | typo | REAL | UNVERIFIED | real | 0.867343 | 0.426891 |
| 15-deletion | deletion | FAKE | UNVERIFIED | fake | 0.871156 | 0.594347 |
| 34-deletion | deletion | UNVERIFIED | REAL | null | 0.948761 | 0.336719 |
| 25-number_date | number_date | UNVERIFIED | FAKE | fake | 0.949587 | 0.611643 |

Full per-case evidence (including explanations and both texts) is in `data/heldout/consistency_baseline.jsonl`.

Reproduce: `.venv311\Scripts\python.exe scripts\eval_consistency.py`
