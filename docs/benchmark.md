# Content-classifier benchmark

**What this measures.** How well a lightweight, script-agnostic baseline
(`models/char_ngram_classifier.py`: hashed character 2–5-grams → TF-IDF →
logistic regression) separates fake from genuine news headlines in two public
Indian corpora — and, more importantly, how much of that accuracy survives when
the test sites were never seen during training. The production classifier
(`models/content_classifier.py`, multilingual MiniLM embeddings) is a separate
model; see [the last section](#applying-this-to-the-production-classifier).

Reproduce: `make benchmark` (≈6 min on a laptop CPU). Raw numbers, including
per-fold detail, are in [`data/processed/content_benchmark.json`](../data/processed/content_benchmark.json).

## Datasets

| | Hindi Fake News Detection Dataset | IFND (Indian Fake News Dataset) |
|---|---|---|
| Language | Hindi | English |
| Samples (after de-duplication) | 8,686 (3,503 fake / 5,183 genuine) | 56,714 (18,914 fake / 37,800 genuine) |
| Publishing sources | 10 | 29 |
| Text used | headline only | statement (headline) only |
| Licence | MIT — Bonagiri et al., ACM COMPASS 2021 | not stated by the mirror — benchmarking only, never redistributed |

Note: about 20 % of IFND (11,321 rows, all labelled fake) come from a source named `augment` that appears to be synthetic augmentation. It is kept here as one source, and the effect of removing it has not been measured.

Datasets are downloaded on demand (`scripts/fetch_datasets.py`) into the
git-ignored `data/external/`; nothing third-party is committed.

## Protocols

| Protocol | Split | Why |
|---|---|---|
| `random` | stratified 5-fold | The number most papers report. Same sites appear in train and test. |
| `source_heldout` | 5-fold **grouped by publishing domain** | Test sites are never seen in training — a more honest estimate of transfer to new outlets. |
| `cue_masked_*` | either of the above after removing fact-check vocabulary ("fact check", "फैक्ट चेक", "फर्जी", "viral", "hoax", "claim"…) | Shows how much accuracy rides on the *label's own wording* rather than the claim. |

Headline metrics are computed on **pooled out-of-fold predictions**. (Averaging
per-fold macro-F1 is misleading here: some held-out folds contain a single class,
e.g. a pure fact-check site, where macro-F1 degenerates.)

## Results

| Dataset | Protocol | Macro-F1 | Accuracy | AUROC | ECE ↓ |
|---|---|---|---|---|---|
| Hindi | random | 0.955 | 0.957 | 0.992 | 0.103 |
| Hindi | **source held-out** | **0.857** | 0.870 | 0.940 | 0.098 |
| Hindi | random, cues masked | 0.949 | 0.951 | 0.988 | 0.129 |
| Hindi | source held-out, cues masked | 0.876 | 0.883 | 0.952 | 0.132 |
| IFND (English) | random | 0.960 | 0.965 | 0.987 | 0.049 |
| IFND (English) | **source held-out** | **0.933** | 0.941 | 0.965 | 0.057 |
| IFND (English) | random, cues masked | 0.952 | 0.958 | 0.984 | 0.060 |
| IFND (English) | source held-out, cues masked | 0.919 | 0.928 | 0.958 | 0.068 |

## Correction note

An earlier version of this page reported Hindi results on the raw files (12,644 rows). Those files repeat articles — for example 15 Vishvas News pages appear about 200 times each, so only 3,503 of the 6,487 "fake" rows and 5,183 of the 6,157 "authentic" rows are distinct. Copies of one article landed in both train and test and inflated the scores (random split 0.964 -> 0.955 macro-F1, unseen sources 0.887 -> 0.857). The loader now de-duplicates by URL and the numbers above are the corrected ones. IFND is essentially clean (0.6 % duplicate statements) and was unaffected.

## Reading the results honestly

1. **Moving from a random split to unseen sources costs accuracy** — about 9.8 macro-F1 points in Hindi and 2.7 in English — and the held-out numbers are the better guide to real-world performance.
2. **The worst held-out case is far worse than the average.** In Hindi one held-out fold reaches only 40 % accuracy (the sites held out together are boomlive.in), even though ranking quality stays good (AUROC 0.94): a decision threshold learned on other sites does not transfer. In English the worst fold is 87 %.
3. **Masking fact-check wording has no consistent effect.** Hindi random 0.955 -> 0.949, but held-out *improves* 0.857 -> 0.876; English drops about 1 point in both protocols. With one split structure and no repeated seeds, differences of this size should not be read as a finding.
4. **This is not claim verification.** Labels come from *where an article was published* (fact-check sites vs. news sites), not from an independent judgement of each claim. A high score means "reads like text those sites publish", which correlates with — but is not — falsity. Some outlets (e.g. Aaj Tak, Asianet, OneIndia) appear in both classes, so source held-out is a good but imperfect leakage control.

## Applying this to the production classifier

`data/processed/content_classifier_metrics.json` reports the production
embedding classifier at **0.940 macro-F1 on a random 80/20 split** (32,306 train /
8,077 test rows). That is the `random` protocol above, which for the baseline
overstated unseen-source performance by 2.7–9.8 macro-F1 points. **Nobody has yet
measured the production model under `source_heldout`**, so its 0.940 should be read
as an upper bound on transfer to new outlets, not an expected live accuracy.

`ml/eval/content_benchmark.py` is model-agnostic: `cross_validate(..., make_model=...)`
accepts any object with `fit(texts, labels, languages=...)` and `predict_proba(texts)`.
Running the production model through it needs the MiniLM weights (a ~120 MB download)
and a small adapter around `models/train_classifier.py`; that is the highest-value
next experiment for the capstone write-up.

## Limitations and next steps

- Headline-level text only; WhatsApp-style forwards, code-mixed text and long articles are not evaluated.
- No temporal split — real deployment faces topic drift.
- Weak-coverage languages (Tamil, Marathi, Gujarati, Punjabi) have no training data here.
- Next: add a claim-level labelled set (e.g. fact-checked claims with verdicts from the RAG knowledge base), a multilingual-embedding variant for comparison, and threshold calibration per source type.

Citation for the Hindi data: Akash, B. S., Badam, J., Raju, K. V. L. N. and Chakraborty, D. *A poster on learnings from an attempt to build an NLP-based fake news classification system for Hindi.* ACM COMPASS 2021.
