# Phase 6 adoption gate (written before any training)

Status: **gate defined and guard baseline measured — no training or application code changed.**
Source: court verdict `.court/20261129-183459/VERDICT.md` (GUILTY 12–0). This document satisfies condition 1 (define the gate) and records condition 2 (clear the data) as verified from primary sources.

- Held-out set: `data/heldout/phase6_contradiction.jsonl` (464 rows: 207 contradiction pairs, 257 matched controls), built by `scripts/build_phase6_holdout.py` (requires `pyarrow`, installed in `.venv311` for this one-off data-prep step).
- Measured guard baseline on the reviewed frozen set: `docs/phase6-baseline.md` — precision 0.9136, recall 0.3575, control FPR 0.0347 (409 rows after 15 reviewer corrections and 5 discards). The earlier 1.0000/0.1498/0.0000 and 0.8571/0.3478/0.0580 numbers are superseded.
- **Not yet done:** full human sign-off on the constructed held-out labels. Training and adoption remain blocked until that sign-off exists and the full gate in §2 is run.

## 1. Two different "95%" numbers — do not conflate them

| Meaning | Where it comes from | What it controls |
|---|---|---|
| "No changes unless 95% or more sure" | `docs/AGENTS.md` / user instruction | The **orchestrator's confidence** that a proposed change is correct. It is a human/agent judgment gate, not a model accuracy number. |
| ">=95% better than the guard" | Phase 6 trial case (proposed) | A **model performance** claim that was never defined. The jury convicted it as unmeasurable. |

The old ">=95% better" phrasing is **retired**. The gate below replaces it with a measurable, falsifiable test. A passing score does not grant permission to change code unless the orchestrator is also >=95% sure the change is correct.

## 2. The measurable gate (all three must pass)

### 2.1 Held-out set H (source-disjoint)

H is a contradiction-labeled set that **never appears in training, validation, or model selection**:

- **In-domain adversarial slice (primary for the shipped guard):** the shipped `DEMO_STORIES` trusted-`real` stories (e.g. electoral bonds) with a deterministic "It is not true that …" negation applied to each title, label `CONTRADICTION`; the untouched titles are the matched `NOT CONTRADICTION` controls. This slice matches exactly what the guard is designed to catch (explicit negation of a trusted true story). These pairs are produced by the project itself and never used for training.
- **English general-contradiction slice (diagnostic):** rows from the `tals/vitaminc` **test** split, transformed the same way: `REFUTES` claims become `CONTRADICTION` pairs, `SUPPORTS` claims become matched controls. Verified via HF datasets-server `size`: train 370,653 / validation 63,054 / test 55,197 rows; labels `SUPPORTS`, `REFUTES`, `NOT ENOUGH INFO`; fields include `claim`, `evidence`, `case_id`, `wiki_revision_id`. Before use, drop any row whose `case_id`, `wiki_revision_id`, or normalized `claim` text appears in any training file, and drop rows whose evidence already contains a negation cue (so the guard's "reference has no negation cue" rule is not violated by construction). The guard is expected to abstain on this slice; it is used to measure what a trained layer would add, not to pass the guard gate.
- **Indic contradiction slice:** `midas/bbc_hindi_nli` (MIT) and `NirantK/hda_nli_hindi` (MIT), Hindi only, using their published validation/test splits. No Telugu claim is fabricated or machine-translated into a verdict; Telugu remains **out of scope** for this gate.

Minimum size for a stable estimate: **>=200 contradiction pairs** and **>=200 matched true-claim controls** in H. If fewer are available after de-duplication, the gate is **not runnable** and the guard stays.

### 2.2 Metric

For each pair in H, the system decides `CONTRADICTION` or `NOT CONTRADICTION`.

- **Primary metric — precision on contradiction pairs:** `TP / (TP + FP)`, must be **>= 0.95**, with a 95% Wilson lower confidence bound **>= 0.90** at the observed sample size.
- **Control metric — false-positive rate on matched true-claim controls:** must be **<= 0.05** (i.e. the layer must not cry FAKE on claims that merely look similar to a verified story).
- **No-regression metric:** overall veracity accuracy on the shipped `tests/` suite and on H's control slice must be **>= the shipped deterministic guard's** accuracy. A trained layer that improves contradiction recall but loses veracity accuracy fails.

The primary metric is precision, not overall accuracy, because the shipped guard is intentionally high-precision; the layer is only allowed to add recall if it does not add false FAKE verdicts on real news.

### 2.3 Guard baseline

Before any training, run the shipped `nlp/contradiction.py` guard over H, record `TP/FP/FN/TN`, precision, recall, and control false-positive rate in `docs/phase6-baseline.md`. The trained layer must beat that recorded baseline on recall **without** exceeding the precision and control limits above. If the baseline already reaches 1.00 recall on H, the layer has nothing to add and is rejected.

### 2.4 Adoption decision

Adopt the trained layer only if all of the following are true:

1. H is fixed, source-disjoint, human-verified, and written down before training starts.
2. The guard baseline is measured and stored in `docs/phase6-baseline.md`.
3. The trained layer passes every metric in 2.2 on H.
4. The full pytest suite is green (baseline 477 passed / 0 failed on branch `arpan`).
5. The orchestrator is separately >=95% sure the code change is correct.
6. The final report states in one sentence what the layer adds beyond the guard.

Anything less means: keep the shipped guard and the showcase. No retraining, no new model artifact.

## 3. Licence clearance (condition 2 — verified from primary sources)

| Dataset | Licence | Verified fact | Decision |
|---|---|---|---|
| `tals/vitaminc` | **CC BY-SA 3.0** | HF card front matter; splits and labels verified via datasets-server API | Usable with attribution and share-alike on any derived data. Do not claim model weights are licence-free; keep derived datasets under the same licence. |
| `utahnlp/x-fact` | **MIT** | HF API `license:mit`; 25 languages; splits train/dev/test/ood/zeroshot; fine-grained veracity labels (`mostly false`, `partly true/misleading`, …) | Usable. Labels need an explicit mapping to binary veracity before scoring; Indic coverage is hi/bn/gu/mr/pa/ta, no en/te. |
| `facebook/xnli` | **UNKNOWN** | HF API has no licence field or tag; card has no licence section | **Rejected.** Do not ship data with an unverified licence. |
| `stanfordnlp/snli` | **CC BY-SA 4.0** | HF API `license:cc-by-sa-4.0`; 570k en pairs; labels entailment/contradiction/neutral | Use as the English contradiction substitute for XNLI. |
| `midas/bbc_hindi_nli`, `NirantK/hda_nli_hindi` | **MIT** | HF API `license:mit`, `language:hi`, NLI task | Use as the Hindi contradiction substitute for XNLI. |
| Telugu contradiction data | — | None verified | Out of scope. Do not machine-translate held-out claims into a verdict. |

## 4. Human review

The verdict path must include human review before an automated FAKE label on a real court ruling reaches users, per the court sentence. Any trained layer stays behind the shipped guard and never overrides it with a `fact_checker_verdict` it did not obtain.

## 5. What is explicitly NOT authorised yet

- Downloading or retraining any model artifact.
- Changing `nlp/contradiction.py`, `pipeline.py`, `models/detector.py`, or thresholds.
- Adding XNLI data to training.
- Claiming the phase is "complete" because a notebook scores well in-domain.
