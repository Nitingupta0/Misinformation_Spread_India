# NetSentry detection-pipeline risk matrix — reliability pass (2026-11-30)

Scope: `POST /v1/check` verdict stability for minor deviations from already-seeded
stories, ahead of the evaluation in ~2 days (~50% of the semester grade;
`docs/progress.md:4`, `docs/grade-recovery-plan.md` "Goal / stakes").

Method: risk-based-testing (Impact × Probability, 5×5 heatmap, failure-mode
analysis for every item scoring ≥10, coverage aligned to zone). Inputs: the risk
table in `docs/grade-recovery-plan.md`, the measured guard baseline in
`docs/phase6-baseline.md:7-13`, the label review in
`docs/phase6-review-summary.md:15-17`, the test counts and seed composition in
`docs/progress.md:45,52`, decision gate B-1 in `docs/PLAN.md:144-151`, and the
negation fix in `nlp/contradiction.py`, `pipeline.py`, `models/detector.py`.

Evidence convention: `file:line` = inspected in this pass. Anything not measured
or not found in the repository is explicitly marked **UNKNOWN**. No new
measurements were taken to write this artifact.

---

## 1. Scored risk table

Scoring scale (from the method): Impact 1–5 (5 = catastrophic), Probability 1–5
(5 = frequent). Composite = Impact × Probability. Zones: CRITICAL 15–25,
HIGH 10–14, MEDIUM 5–9, LOW 1–4.

| ID | Risk item | Impact | Probability | Composite | Zone | Evidence / basis |
|---|---|---:|---:|---:|---|---|
| R1 | Verdict flips on one-word deviation from a seeded story | 5 | 5 | **25** | CRITICAL | Symptom reproduced by user (`docs/progress.md:4`); hard cutoffs at `pipeline.py:52,79`, `config/settings.py:64-65`, `models/detector.py:461-466`; score from `docs/grade-recovery-plan.md` risk table |
| R2 | Negated seeded story still inherits the seed verdict | 5 | 2 | **10** | HIGH | Embedder maps "X"/"not X" to cosine 0.8444 (`nlp/contradiction.py:5-8`), above the 0.70 match threshold; fix + 4 guard tests (`docs/progress.md:41,45`) lower probability |
| R3 | Long/edited text truncated before scoring | 4 | 4 | **16** | CRITICAL | `api/routes/check.py:163` caps title at 200 chars; `pipeline.py:71,136` embed only `content[:200]`; guard reads full text at `pipeline.py:109-110` |
| R4 | Multilingual / Indic deviation uncontrolled | 4 | 3 | **12** | HIGH | 32/50 seeded stories non-English (`docs/progress.md:52`); Indic negation markers substring-matched and two markers deliberately excluded (`nlp/contradiction.py:29-42`); Telugu contradiction set absent (`docs/phase6-baseline.md:15`) |
| R5 | RAG band / threshold edge flips verdict | 4 | 4 | **16** | CRITICAL | Bands 0.40/0.92 (`config/settings.py:82-83`, `rag/rag_scorer.py:100-118`); label cutoffs 0.35/0.60 (`config/settings.py:64-65`); floor 0.65 / ceiling 0.30 / min conf 0.70 (`config/settings.py:77-79`, `models/detector.py:446-458`) |
| R6 | Groq skipped paths change the verdict by environment | 3 | 4 | **12** | HIGH | Key unset → skip (`config/settings.py:29`, `rag/rag_scorer.py:166-167`); HTTP/network/parse errors → similarity fallback (`rag/rag_scorer.py:199-220`, `:138-153`); degraded mode observed (`docs/progress.md:7`) |
| R7 | Repeat submission drifts | 3 | 3 | **9** | MEDIUM | Score from `docs/grade-recovery-plan.md`; 0.092→0.093 drift reported gone after source de-duplication (`docs/progress.md:704`); negative-claim persistence at `pipeline.py:98-103` |

R1–R6 score ≥10 and therefore each has a full failure-mode analysis in §2.
R7 is below the threshold; no failure-mode block is required.

### Heatmap (placement, not a replacement for the table)

```
                    Rare(1)   Unlikely(2)  Possible(3)  Likely(4)   Frequent(5)
  Catastrophic(5)      —          —            —          —        R1 (25)
  Major(4)             —          —          R4 (12)   R3,R5(16)       —
  Moderate(3)          —          —          R7 (9)    R6 (12)         —
  Minor(2)             —          —            —          —           —
  Negligible(1)        —          —            —          —           —
```

Coverage actions per zone: CRITICAL → automate fully, monitor, exploratory each
release; HIGH → automate fully + periodic manual review; MEDIUM → happy path +
key error cases. The actual alignment is assessed in §3.

Churn note: committed churn over the last 3 months is low for these modules
(`pipeline.py` 2, `models/detector.py` 3, `rag/rag_scorer.py` 2,
`config/settings.py` 3 commits; `nlp/contradiction.py` 0 — it is a new,
untracked file). All five are modified or untracked in the current working tree,
so the *uncommitted* churn signal is elevated. No probability score was changed
on churn alone.

---

## 2. Failure-mode analysis (score ≥10)

### R1 — Verdict flips on one-word deviation from a seeded story
**Risk Score: 25 (Impact 5 × Probability 5) — CRITICAL**

- **Trigger:** A one-word synonym swap, typo, deletion, or small word-order edit of
  an already-seeded story is submitted to `/v1/check`. The edited text either
  changes the cluster-match similarity across `CHECK_MATCH_SIMILARITY_THRESHOLD =
  0.70` (`pipeline.py:52,74-79`) or moves the fused score across `FAKE_THRESHOLD
  = 0.60` / `REAL_THRESHOLD = 0.35` (`config/settings.py:64-65`,
  `models/detector.py:461-466`). The narrow guard only fires on an explicit
  negation cue plus ≥0.60 claim coverage (`nlp/contradiction.py:101-119`), so
  non-negation deviations receive no protection.
- **Blast Radius:** Every `/v1/check` verdict for the 50 seeded demo stories
  (25 fake / 15 real / 10 uncertain; `docs/progress.md:52`). Direct grade
  exposure (~50%, `docs/progress.md:4`). Actual affected-story count: **UNKNOWN**
  (no perturbation measurement exists yet).
- **Detection Method:** Required: golden perturbation set — one case per seeded
  story, property oracle "verdict unchanged", consistency rate ≥0.95 with zero
  P0 flips, executed both in-process (`pipeline.process_item`) and over HTTP
  (`TestClient`) per `docs/grade-recovery-plan.md` "Coverage matrix" and
  "Method". **Current status: no such harness found in the repository —
  UNKNOWN whether a parallel subagent is building it.**
- **Current Mitigation:** Cluster matching reuses seeded evidence instead of
  scoring in isolation (`pipeline.py:59-79`); contradiction guard keeps a
  negated claim out of the trusted cluster (`pipeline.py:105-121`, applied last
  at `models/detector.py:597-621`); 477-test green baseline
  (`docs/progress.md:45`); 4 negation regression tests
  (`tests/test_negation_regression.py:66,89,105,151`).
- **Gap:** No property-based deviation oracle and no measured consistency rate;
  the only formal semantic check is negation-specific. A short, title-only
  claim is compared against a long article at a hand-tuned 0.70 threshold
  (`pipeline.py:46-52`) with no boundary tests. **P0.**

### R2 — Negated seeded story still inherits the seed verdict
**Risk Score: 10 (Impact 5 × Probability 2) — HIGH**

- **Trigger:** A claim explicitly negating a trusted, verified-true seeded story
  is submitted. Similarity alone puts it inside the seed cluster: measured
  cosine 0.8444 (`nlp/contradiction.py:5-8`, `tests/test_negation_regression.py:5-6`)
  exceeds the 0.70 match threshold (`pipeline.py:52`). The bug reappears if the
  guard is bypassed, if the reference is not tier ≤1 and labelled real/true/
  verified (`pipeline.py:106-107`), or if the reference itself contains a
  negation cue (`pipeline.py:117`, `nlp/contradiction.py:117`).
- **Blast Radius:** Any user submitting a negated true story receives an
  inherited `REAL` verdict. Debunk-framed references are deliberately excluded
  from the guard (`pipeline.py:116-117`), as are paraphrased negations without
  an explicit cue (`nlp/contradiction.py:112-113`).
- **Detection Method:** 4 tests in `tests/test_negation_regression.py` using real
  cached MiniLM embeddings; revert-to-verify produced 2 failed / 2 passed and
  restore returned green (`docs/progress.md:45`). HTTP smoke: 200,
  `label=FAKE`, confidence 0.7 (`docs/progress.md:45`).
- **Current Mitigation:** English + Indic negation cue lists
  (`nlp/contradiction.py:21-42,67-75`); asymmetric claim coverage ≥0.60
  (`nlp/contradiction.py:59,86-98`); trusted-reference restriction
  (`pipeline.py:105-117`); `contradiction_reference` persisted on the new
  cluster (`pipeline.py:118-121`); guard applied after every other override,
  forcing `FAKE` at `max(FAKE_THRESHOLD+0.05, 0.85)` and clearing
  `fact_checker_verdict`/`floor_applied` (`models/detector.py:597-621`).
- **Gap:** The 0.60 coverage constant is tuned on one reported case
  (`nlp/contradiction.py:53-59`); Hindi `ना` and Bengali `না` are intentionally
  excluded, sacrificing recall (`nlp/contradiction.py:40-42`); no generalized
  NLI evaluation. Per-language negation recall: **UNKNOWN**. **P1.**

### R3 — Long/edited text truncated before scoring
**Risk Score: 16 (Impact 4 × Probability 4) — CRITICAL**

- **Trigger:** A submission longer than 200 characters is edited after
  character 200. `api/routes/check.py:163` truncates the title to
  `body.text[:200]` while `api/routes/check.py:164` keeps full content;
  `_find_matching_cluster` embeds `f"{item.title} {item.content[:200]}"`
  (`pipeline.py:71`) and the centroid cache re-embeds
  `f"{...title} {...content[:200]}"` (`pipeline.py:135-139`). The contradiction
  guard, by contrast, receives full title + full content (`pipeline.py:109-110`).
  Thus the text that decides cluster identity is not the text the guard inspects.
- **Blast Radius:** Any >200-character claim or edited long article; the verdict
  can be driven by a truncated representation that omits the deviation. Number
  of seeded stories longer than 200 chars: **UNKNOWN**.
- **Detection Method:** Required: boundary tests at 199/200/201 characters
  asserting no silent verdict flip, plus a test that the cluster-match input and
  the guard input are the same text. No such test found — **UNKNOWN** whether it
  exists elsewhere.
- **Current Mitigation:** Full text retained in `NewsItem.content`
  (`api/routes/check.py:164`) and passed to the guard (`pipeline.py:109-110`);
  topic tags use `rep.title + rep.content[:500]` (`models/detector.py:477`).
- **Gap:** No 200-char boundary test; no assertion of text parity between
  matching and guard; whether truncation has ever flipped a verdict is
  **UNKNOWN** (not measured in this pass). **P0/P1.**

### R4 — Multilingual / Indic deviation uncontrolled
**Risk Score: 12 (Impact 4 × Probability 3) — HIGH**

- **Trigger:** A one-word deviation in a non-English seeded story. 32 of 50
  seeded stories are non-English: hi 10, bn 4, ta 4, te 4, mr 4, gu 3, pa 3
  (`docs/progress.md:52`). Indic negation cues are matched as substrings
  (`nlp/contradiction.py:29-39`) and two common markers are deliberately
  excluded (`nlp/contradiction.py:40-42`). Weak script coverage lowers the
  confidence multiplier (`config/settings.py:94`, `models/detector.py:468-474`)
  and can change floor application (`models/detector.py:473-474`).
- **Blast Radius:** Up to 32 seeded stories across 7 non-English languages;
  confidence and floor behaviour differ by language even when the label is the
  same. Telugu has no verified contradiction set (`docs/phase6-baseline.md:15`),
  so that language has no measured guard recall at all: **UNKNOWN**.
- **Detection Method:** Existing language/coverage tests:
  `tests/unit/test_nlp.py:20,32,75-160`, `tests/test_pipeline.py:76-113`,
  `tests/test_rag.py:202-219`, `tests/test_api.py:265,274`. Required but absent:
  golden deviation cases for hi/bn/ta/te/mr/gu/pa with a property oracle.
- **Current Mitigation:** Multilingual MiniLM (`nlp/contradiction.py:4-5`), Indic
  cue list including Urdu (`nlp/contradiction.py:31-39`), language annotation
  at `pipeline.py:88-90`, coverage multipliers.
- **Gap:** No perturbation coverage for any non-English seeded story; the guard
  abstains on a known class of Indic negations by design; no per-language
  consistency measurement (all rates **UNKNOWN**). **P1.**

### R5 — RAG band / threshold edge flips verdict
**Risk Score: 16 (Impact 4 × Probability 4) — CRITICAL**

- **Trigger:** A one-word deviation moves `max_sim` across a RAG band boundary:
  <0.40 → no signal (`rag/rag_scorer.py:100-102`), 0.40–0.92 → Groq or
  similarity blend (`rag/rag_scorer.py:120-153`), >0.92 → direct verdict
  (`rag/rag_scorer.py:104-118`); constants at `config/settings.py:82-83`. Or it
  moves the fused score across 0.35/0.60 (`config/settings.py:64-65`,
  `models/detector.py:461-466`), or crosses the floor/ceiling gate at confidence
  0.70 with score floors 0.65/0.30 (`config/settings.py:77-79`,
  `models/detector.py:446-458`). Strict mode lowers the effective fake threshold
  (`tests/test_api.py:354`), adding another edge.
- **Blast Radius:** Every RAG-backed verdict. The measured shipped guard on the
  reviewed holdout has precision 0.9136, recall 0.3575, control FPR 0.0348
  (74 TP / 7 FP / 133 FN / 194 TN over 408 rows; `docs/phase6-baseline.md:7-11`),
  i.e. most contradictions are not caught and 7 controls get a false FAKE.
- **Detection Method:** Existing tests `tests/test_rag.py:73-152` (high/low sim,
  Groq fallback, no matches), `tests/test_api.py:339,354` (threshold override,
  strict). Required: exact boundary tests at sim 0.399/0.400/0.919/0.920/0.921
  and score 0.349/0.350/0.599/0.600 plus confidence 0.699/0.700 and floors
  0.65/0.30.
- **Current Mitigation:** Centralized constants in `config/settings.py`,
  floor/ceiling logic in `models/detector.py:446-458`, verdict-grounded
  explanations (`models/detector.py:479-510`), config validation
  (`tests/unit/test_config.py:54`).
- **Gap:** No exact-cutoff boundary tests; no measurement of how often a
  one-word deviation crosses a cutoff (frequency **UNKNOWN**); the "verdict
  unchanged under minor deviation" property is not asserted anywhere. **P0.**

### R6 — Groq skipped paths change the verdict by environment
**Risk Score: 12 (Impact 3 × Probability 4) — HIGH**

- **Trigger:** `GROQ_API_KEY` unset (`config/settings.py:29`,
  `rag/rag_scorer.py:166-167`), Groq HTTP error (`rag/rag_scorer.py:199`),
  network error (`:203`), unexpected error (`:206`), or unparseable response
  (`:220`). Any of these in the ambiguous 0.40–0.92 band replaces LLM reasoning
  with the similarity-weighted blend (`rag/rag_scorer.py:138-153`). `RAG_ENABLED
  = false` (`config/settings.py:31`) also short-circuits cluster matching
  (`pipeline.py:69-70`).
- **Blast Radius:** All ambiguous-band submissions. Verdict can differ between
  development, CI, and the evaluation environment for identical input. Whether
  `GROQ_API_KEY` is set in the evaluation environment: **UNKNOWN** (the live
  demo ran in "degraded mode", `docs/progress.md:7`).
- **Detection Method:** Existing scorer tests `tests/test_rag.py:103,114,125`
  (unset / available / network error) and ingestion tests
  `tests/rag/test_ingestion.py:34,45`. Required: a verdict-parity test asserting
  the same label with Groq on and off for a fixed ambiguous-band claim, plus
  scorer-level HTTP-error and parse-error cases.
- **Current Mitigation:** Graceful skip/fallback with warnings
  (`rag/rag_scorer.py:138-153,166-206`), B-4 fallback rule "if Groq unavailable,
  keep keyword path — do not let ingestion fail" (`docs/PLAN.md:159`), existing
  fallback tests.
- **Gap:** No on/off parity assertion; the scorer parse-error path is untested
  (only ingestion covers it); no record of the evaluation environment's Groq
  configuration. **P1.**

---

## 3. Coverage alignment

### Current state (measured / documented, not re-measured here)

| Measure | Value | Source |
|---|---|---|
| Full suite | **477 passed / 0 failed** = 473 baseline + 4 negation tests | `docs/progress.md:45`; `docs/grade-recovery-plan.md` constraints |
| Coverage (473-test run) | **63.08%** (2,564/4,065 statements), gate 60% | `docs/progress.md:64` |
| Coverage after the 4 new tests | **UNKNOWN** — no local `--cov` run (documented Windows teardown flake; `docs/grade-recovery-plan.md`) | — |
| Measured contradiction-guard quality | Precision 0.9136, recall 0.3575, control FPR 0.0348 on 408 reviewed rows | `docs/phase6-baseline.md:7-11` |
| Golden perturbation set | **UNKNOWN** — none found in `tests/` or `data/` during this pass | — |

### What exists, mapped to the scored risks

| Zone / item | Existing tests | Assessment |
|---|---|---|
| R1 CRITICAL | `tests/test_pipeline.py:36` (repeat user submissions don't change source score); 4 negation tests; `tests/test_api.py:249` (check returns verdict) | No deviation/consistency oracle. **Insufficient.** |
| R2 HIGH | `tests/test_negation_regression.py:66,89,105,151`; `tests/test_api.py:249`; HTTP smoke in `docs/progress.md:45` | Direct in-process + one documented HTTP smoke; no per-language negation cases. **Partial.** |
| R3 CRITICAL | `tests/unit/test_fetcher.py:91` (content capped to 2000 chars — different boundary); `tests/test_rag.py:63` (title-only RAG text) | No 200-char boundary test in the `/v1/check` path. **Missing.** |
| R4 HIGH | `tests/unit/test_nlp.py:20,32,75-160`; `tests/test_pipeline.py:76-113`; `tests/test_rag.py:202-219`; `tests/test_api.py:265,274` | Language detection and coverage are covered; deviation consistency is not. **Partial.** |
| R5 CRITICAL | `tests/test_rag.py:73-152`; `tests/test_api.py:339,354`; `tests/unit/test_config.py:54` | Band happy paths exist; exact cutoffs (0.40/0.92/0.35/0.60/0.65/0.30/0.70) untested. **Insufficient.** |
| R6 HIGH | `tests/test_rag.py:103,114,125`; `tests/rag/test_ingestion.py:34,45` | Fallback paths exist; on/off verdict parity missing. **Partial.** |
| R7 MEDIUM | `tests/test_pipeline.py:36`; `tests/test_negation_regression.py:151` | Repeat-source and repeat-negation cases exist; concurrency not covered. **Adequate for MEDIUM.** |

### Missing tests (named, by priority)

Per the Phase-5 coverage table, CRITICAL items require 90%+ branch coverage, all
service boundaries, full user journeys + error paths, exploratory testing each
release, and real-time monitoring; HIGH items require 80%+ branch coverage, key
interactions, happy path + top 3 error paths, spot checks, and a dashboard.
The repository has no per-module branch report to compare against those targets
(**UNKNOWN**).

**P0 — required before the evaluation:**

1. `test_golden_perturbation_consistency` — one case per 50 seeded story;
   property oracle `verdict == seed label` for exact seed and
   `verdict unchanged` for one-word synonym / typo / deletion; consistency
   ≥0.95 and zero P0 flips; run both in-process and via HTTP `TestClient`.
2. `test_number_date_change_never_silently_inherits_seed_verdict` — changed
   number/date must be flagged or UNVERIFIED, never silently REAL/FAKE inherited.
3. `test_rag_band_exact_cutoffs` — parametrized at max_sim 0.399/0.400/0.919/0.920/0.921.
4. `test_label_exact_cutoffs` — parametrized at final_score 0.349/0.350/0.599/0.600.
5. `test_floor_confidence_and_floor_cutoffs` — confidence 0.699/0.700 with
   floors 0.65 and 0.30 (`config/settings.py:77-79`).
6. `test_200_char_boundary_no_silent_verdict_flip` — 199/200/201 chars,
   in-process and HTTP.

**P1 — required for HIGH zones:**

7. `test_negated_seed_fake_via_http_testclient` — current 4 negation tests are
   in-process; HTTP path must be asserted as a suite test, not just a smoke note
   (`docs/progress.md:45`).
8. `test_indic_deviation_consistency[hi|bn|ta|te|mr|gu|pa]` — parametrized
   per non-English seeded language.
9. `test_cluster_match_text_equals_guard_text` — parity between
   `pipeline.py:71,136` and `pipeline.py:109-110`.
10. `test_groq_on_off_verdict_parity_ambiguous_band` — same claim, same verdict
    with and without the key.
11. `test_groq_http_error_scorer_fallback` and
    `test_groq_parse_error_scorer_fallback` — scorer-level, not ingestion-level.
12. `test_repeat_submission_verdict_idempotent_under_concurrency` — extends
    `tests/test_pipeline.py:36` from source score to final verdict.
13. `test_no_veracity_regression_vs_phase6_baseline` — eval assertion that
    precision ≥0.9136, recall ≥0.3575, control FPR ≤0.0348 do not regress
    (`docs/phase6-baseline.md:11`). This is an eval, not a unit test.

**Owner / target:** Owner and sprint assignment are **UNKNOWN** — no owner field
exists in `docs/grade-recovery-plan.md`. Practical target: P0 items before the
evaluation (~2 days from 2026-11-30); P1 items in the same reliability pass if
time permits.

---

## 4. Reassessment triggers

Re-score affected items and re-run the §3 gap analysis when any of these fires:

1. **New baseline measurement (mandatory).** This matrix **must be updated after
   the new baseline is measured**. The current numbers are the Phase 6 guard
   baseline (`docs/phase6-baseline.md:11`) and the 477-test count
   (`docs/progress.md:45`); neither reflects the new golden perturbation run.
   Record the measured consistency rate, flip count, coverage, and any changed
   impact/probability scores, then re-derive zones and priorities.
2. Any reproducible P0 verdict flip from the golden perturbation set
   (within 48 hours, per the production-incident cadence).
3. Any change to `nlp/contradiction.py`, `pipeline.py`, `models/detector.py`,
   `config/settings.py:64-83`, or `rag/rag_scorer.py` thresholds/bands.
4. A change in Groq availability, key configuration, model, or API version
   (re-score R6 and R5).
5. A new language or a new seeded story group enters the demo set (re-score R4).
6. The evaluation date, scope, or grading weight changes.
7. Quarterly at minimum, even with no trigger (method requirement).

Continuous signals to watch: code churn by module (see §1 note), defect
clustering in `/v1/check`, near-miss frequency from exploratory sessions, and
coverage trends in the high-risk modules. A near-miss caught only by manual
testing counts as a mitigation gap, not a success.

**Final caveat:** no measurements were produced by this pass. All numbers quoted
here are cited from existing documents or code; all unmeasured quantities are
marked **UNKNOWN**. Do not treat the scores as calibrated probabilities — treat
them as prioritization for the two-day reliability pass.
