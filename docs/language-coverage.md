# Embedding coverage by language

Retrieval in this project (matching a claim to a published fact-check) depends on one multilingual embedding
model, `paraphrase-multilingual-MiniLM-L12-v2`. How well it works differs sharply by language.

## What the model was trained on

The model card lists the 50+ languages it was distilled on: `ar bg ca cs da de el en es et fa fi fr fr-ca gl gu he hi hr hu hy id it ja ka ko ku lt lv mk mn mr ms my nb nl pl pt pt-br ro ru sk sl sq sr sv th tr uk ur vi zh-cn zh-tw`
([sentence-transformers pretrained models](https://github.com/UKPLab/sentence-transformers/blob/master/docs/sentence_transformer/pretrained_models.md)).

Of the project's target languages, **Hindi, Marathi, Gujarati and Urdu are covered; Bengali, Tamil, Telugu, Punjabi (and Malayalam, Kannada) are not.**

## What it does to the knowledge base (measured)

`python scripts/probe_similarity.py` samples random pairs of *different* entries per language from the vectors stored in
Qdrant. (Run on the local KB, 73,424 points, 2026-12-03; entries are fact-checks, so this is an upper bound on "unrelated".)

| Language | Entries sampled | Mean | p95 | Pairs >= 0.90 | Reading |
|---|---|---|---|---|---|
| English | 400 | 0.20 | 0.45 | 0.3 % | ok |
| Hindi | 400 | 0.38 | 0.61 | 0.0 % | mildly inflated |
| Marathi | 400 | 0.29 | 0.52 | 0.0 % | ok |
| Gujarati | 400 | 0.40 | 0.64 | 0.0 % | mildly inflated |
| **Telugu** | 400 | **0.68** | **0.94** | **13.4 %** | **collapse** |
| **Tamil** | 400 | **0.79** | **0.95** | **24.1 %** | **collapse** |
| Malayalam | 66 | 0.30 | 0.51 | 0.0 % | ok, but thin sample |
| Bengali, Punjabi, Urdu | 68 / 16 / 16 | 0.30 | 0.56-0.70 | 0.0-0.5 % | too few entries to say |

In Tamil and Telugu a similarity of 0.95 means almost nothing: a quarter of unrelated Tamil pairs score >= 0.90. That is why
real Tamil and Telugu stories were matched to unrelated Telugu fact-checks at 0.946 and 0.969 and called FAKE.

**Why Malayalam and Bengali look fine (a hypothesis, not tested):** imported FakeCovid items keep the *English* claim as their
title, so their embedded text is mostly English even though the language label is Malayalam/Bengali; and the samples are small.
The model is not trained on those scripts either, so native-script queries in them should be expected to behave like Tamil and Telugu.

## What the app does about it

* `RAG_LANGUAGE_MIN_SIM` (in `.env`, default empty = unchanged): per-language retrieval floors. `ta=off,te=off` skips the
  knowledge-base lookup entirely for claims detected as Tamil or Telugu (no RAG signal; the claim is judged on the other signals and
  carries the weak-coverage warning). A number (`hi=0.7`) is the minimum similarity a match needs in that language.
* `python scripts/probe_similarity.py` prints the exact line to add. It only switches off languages with a measured collapse and at
  least 100 sampled entries; thin samples are reported as undecided.

This is a mitigation, not a fix: it makes the system stop trusting retrieval where it is demonstrably unreliable.

## The actual fix: a model that knows the languages

`python scripts/probe_model.py intfloat/multilingual-e5-small --prefix "passage: "` re-embeds a sample of your own KB text with a
candidate model and compares the same statistics with the stored vectors, writing nothing. Candidates worth testing: 
`intfloat/multilingual-e5-small` (384-d, the same size as today), `sentence-transformers/LaBSE` (768-d), `BAAI/bge-m3` (1024-d).
A candidate is worth migrating to only if it removes the Tamil/Telugu collapse **without** making English/Hindi worse, and a high
similarity still means "related" on real claim pairs. Migrating means re-embedding the whole KB into a new collection and
switching `EMBEDDING_MODEL` / `VECTOR_SIZE` / `QDRANT_COLLECTION`; that has not been done or measured.

## Honesty note

Until a better model is in place, Tamil, Telugu, Bengali and Punjabi verdicts should be presented as low confidence. The existing
`coverage_warning` already does this; the probe gives it a measured basis.
