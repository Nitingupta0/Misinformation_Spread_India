# NetSentry — Progress Tracker

> Last updated: 2026-12-03
> Status: Full audit round (2026-12-03) — re-ran the tracked suite (**492 core + 9 ingestion = 501 passed**), smoke/unit/integration (**142 passed**), blackbox/routes (**12 passed**), frontend contract (36), ruff/bandit/compileall clean. Re-ran the 169 uncommitted e2e tier tests: **128 passed / 41 failed** (pre-existing M4 assertions, not shipped, not in CI). Refreshed stale docs (README counts/commands, GUIDE endpoints+counts, PLAN, qa-report banner, demo-script, run.md) and committed the local `content_classifier.joblib` so a clean clone is model-backed. Added a `/v1/ingest/reset` test and fixed the stale `/v1/stories/recent` blackbox route. Ground-reality report: `docs/ground-reality-2026-12-03.md` (TGN 0.180 vs baseline 0.489; no TTT; time-to-peak unimplemented; MuRIL unused; coordination unvalidated; RAG corpus external).
> Status: Live-ingestion demo (2026-12-03) — master-keyed `POST /v1/ingest` + `/v1/ingest/{timeline,graph,state,scenario,replay,reset,sources}` feed the same `process_item` pipeline from caller-chosen source/tier/credibility/label with simulated amplification; `/evaluator` presenter now shows KPI strip, an **8-stage pipeline trace**, verdict timeline, score-evolution chart, radial cascade graph, graph features, live heuristic arithmetic, coordination/CIB panel and cluster-items table — permanently labelled deterministic (not the trained TGN). 9 acceptance tests; core tracked suite **492 passed** + 9 = **501 passed** locally; live `rumor_arc` (7 steps) UNVERIFIED×5→FAKE×2 with cascade 1→71 and tgnn 0.352→0.554, `bill_arc` (20 steps) UNVERIFIED×6 → REAL×7 → FAKE×2 → REAL×5 with cascade 3→38; restart replay reproduced identical results. Seed expansion skipped by user decision ("50 is enough"). Court retrial pending.
> Status: Consistency-fix round (CLOSED, 2026-11-30) — user said "fix these" after a clean-seeded 9-base × 7-variant `/v1/check` matrix exposed six failure modes (shouting, negation misses, contaminated clusters, debunk polarity, tier-3 fake seeds, novel claims defaulting to REAL). Shipped fixes: NFKC/casefold/punctuation normalisation before embedding; lexical-coverage fallback match (cosine ≥0.50 + ≥60% claim coverage); negation-flip de-contamination; polarised guard for verified debunks; coverage-guarded known-story label propagation; trusted labelled-cluster preference over unlabelled user clusters; UNVERIFIED no-evidence gate for all-tier-3 clusters with no fact-check/RAG verdict. 11 new real-embedding regression tests. Combined targeted run: **18 passed / 1 warning in 258.94s**. Full suite: **492 passed / 0 failed / 11 warnings in 642.32s**. Clean-seeded live matrix: **63/63 (100%)**, up from 39/63 (61.9%) baseline; all seven variant kinds and all nine bases passed. Branch `arpan`; no commits/pushes.
> Status: Reliability pass (2026-11-30) — user reported that a one-word deviation from a seeded story can change the verdict; evaluation in 2 days is ~50% of the grade. Measured with the correct oracle (the exact user submission): cold start 22/236 = 9.32% wording flips, seeded mode post-fix **2/136 = 1.47%**; most apparent seeded "flips" are source-tier asymmetry, not wording sensitivity. A genuine defect was found and fixed: the 200-char title slice manufactured a "no" negation cue from "nominal", forcing a true ISRO story to FAKE 0.85; `pipeline.py` now passes full `item.content` to the guard, pinned by a new regression test (RED→GREEN→manual-revert-RED verified). Post-fix story 7 is internally consistent and the FAKE override is gone. Plan/risk matrix/court case/README updated. Post-fix full suite: **481 passed / 0 failed / 11 warnings in 487.22 s** (480 before this fix + 1 new truncation regression test).
> Status: Negation-bug fix (2026-11-29) — user-reported electoral-bonds case **reproduced, root-caused and fixed**: negated true story (cosine 0.8444) had been merged into the verified cluster and inherited its seeded `real` label. A narrow query-time contradiction guard now blocks cluster reuse and returns FAKE. Real-embedding regression tests green; revert-to-verify red→green confirmed; real `/v1/check` repro now FAKE. A reviewer pass found and we fixed two false-positive modes (negated-true references; Indic substring cues) plus repeat-submission drift and fabricated fact-checker provenance. Court verdict GUILTY 12–0; in-house trained layer deferred pending contradiction-labeled data.
> Status: Phase 6 CLOSED (2026-11-29) — trained candidate FAILED the measurable gate (precision 0.7402, Wilson LB 0.6829, FPR 0.3284) and was NOT adopted. A continued-development court trial `.court/20261129-223307` (6 jurors) ruled GUILTY 6–0 on hardening the guard with a numeric/date rule; an independent VitaminC validation probe showed it cuts recall 0.4633→0.2500 while still missing the gate, so no source change was made. Shipped guard and showcase stay as-is; full suite baseline 477 passed / 0 failed.
> Status: Live verification round (2026-11-28) — dev server brought up (`run.py --seed-demo`, 127.0.0.1:8000, degraded mode); all public pages + `/v1/health` + `/v1/stats` 200; **50 demo stories seeded**; authed API 200 with the demo key. **H-7 reproduced live** (server `.env` key ≠ client `demo-key-2026` → 401) and resolved for the demo by launching with `API_MASTER_KEY=demo-key-2026` (shell env overrides `.env`; file untouched). One user-flagged verdict observation deferred (not investigated). No code changed.
> Status: QA round (2026-11-28) — full QA pass on `arpan` @ `be2e0a9`: suite **473 passed / 0 failed**, coverage **63.08%** (2,564/4,065 statements, gate 60%), ruff/bandit/compileall/compose green, live smoke green; verdict **GO (conditional)**. No application code changed. Report: `docs/qa-report-2026-11-28.md`.
> Status: Doc-refresh round (2026-11-28) — current suite is **473 passed / 0 failed**, coverage **63%** (2564/4065 statements, gate 60%). Pass-count claims swept across tracked docs (README/GUIDE/PLAN/TEAMMATES/demo-state/report_deepseek/todos/progress). No code changed; historical round records preserved.
> Status: §N — pre-merge verification + live site bring-up complete: suite **400 passed / 0 failed / 0 skipped**, coverage **64.88%** (gate 60%), repo-wide ruff clean. `.dockerignore` now ships the two trained heads so a container run is model-backed rather than heuristic-only, and the ingester's impossible HTTP healthcheck is disabled — both pinned by `tests/test_docker_delivery.py`. Stack rebuilt 2026-10-17 12:07 and smoke-verified end-to-end (`/v1/check` → `UNVERIFIED`, `/v1/virality` → `high` P=0.989, benchmark + stats + every page 200) and browser-verified. **Running at http://localhost:8001 (key `demo-key-2026`) for manual testing; not merged yet.**
> Status: §K complete — virality model shipped to a live surface (logistic **0.690** vs centroid 0.3935 on identical LOEO folds; committed artifact + `POST /v1/virality` + `GET /v1/virality/benchmark` + /evaluator panel); supervisor `scripts/run_supervised.py` built; requirements synced; suite **400 passed**, coverage **64.86%** (gate 60%). TGN/graph closed as auxiliary (pure-graph 0.17–0.19, hybrid 0.18–0.33). CI lint remediated (§L): 5 ruff errors auto-fixed (`scripts/mt_batch.py`, `scripts/mt_probe.py`, `ml/temporal/tgn.py`).
> Status: ✅ Mentor-demo readiness assessed on `arpan` at `92f20ad`; test suite 384 passed (superseded — current: 473), 64.26% coverage. The API accepts user-submitted text, but one fictional RAG-disabled input returned `REAL` without a fact-check match, so this is not yet reliable unseen-claim verification.
> Source of truth: [PLAN.md](PLAN.md)  
> Goal: define an honest mentor demo and distinguish a runnable prototype from completion of the original research scope.

## Coordination detection fix + benchmark (2026-11-30)

- **Bug fixed:** the live adapter fabricated one account per anonymous share, so every shared story was reported as "coordinated" (similarity 1.0) and the verdict text claimed coordinated amplification; stories without share data never fired. `scripts/run_coordination.py` was a stub, so no coordination result existed. Two existing tests asserted the buggy behaviour and were replaced.
- **Method:** `actors/cluster.py` gained opt-in `idf`, `min_shared_content`/`evidence_prefixes`, `max_feature_df` (defaults unchanged); `actors/detector.py` adds `detect_account_coordination` with the validated robust profile; `detect_actors` no longer invents accounts.
- **Measured (simulation, held-out seeds):** F1 0.25 -> 0.84, organic false-flag rate 23.6 % -> 1.5 % on the headline scenario; F1 0.46 with half participation; F1 0.10 for hashtag-only campaigns. `data/processed/coordination_benchmark.json`, `docs/coordination.md`.
- **Not done:** real-PHEME run (archive unavailable here); live account-level feed; the dashboard COORDINATED tile stays 0 for RSS-only input (tooltip explains).
- Validation: `pytest tests/` all passing; `ruff check .` clean.

---

## Extension: 404 diagnosis (2026-11-30)

- Reported: card showed "Check failed — Not Found". Reproduced with another FastAPI app on :8000 and NetSentry on :8001 (default address). "Not Found" is the other app's 404, i.e. the extension reached a server that is not NetSentry.
- Fix: 404 now says the address is probably not the NetSentry API; on a local address the extension probes `/v1/health` on common local ports and names a NetSentry server it finds (also in Test connection and the unreachable-server message). Never probes non-local hosts. 8 new Node tests (23 total); verified in real Chromium.
- Follow-up: the card and Test connection now also say what the server at the address calls itself (`/openapi.json` title/version) and whether it has `/v1/check`; success names the server. 28 Node tests.
- `scripts/doctor.py` (+ `make doctor`): stdlib-only local diagnostic — scans ports 8000-8010/8080, tells NetSentry from other apps, classifies `.env`/key (never printing it), runs a real `/v1/check` round trip and the main read endpoints, checks the extension build. 21 tests using real local fake servers.
- Note: an unpacked extension does not auto-update; reload it at `chrome://extensions` after pulling.

---

## Live coordination ingestion (2026-11-30)

- **New:** `actors/monitor.py` (bounded, idempotent, source-labelled rolling buffer + cached analysis), `api/routes/coordination.py` (`POST/DELETE /v1/coordination/events`, `GET /clusters`, `GET /status`, `POST /simulate`), `scripts/push_events.py`, dashboard *Account Coordination* panel, `account_coordination` summary in `/v1/stats/analytics`, `docs/coordination.md` ingestion + privacy sections.
- **Safety:** writes need partner tier; `source="simulation"` is reserved so simulated data is always labelled (clusters report `simulated` only when all evidence is simulated); simulator account ids are opaque hashes; input validated (http(s) urls, size caps, 1,000-event batches).
- **Bug caught by tests:** pre-filtering to multi-event accounts shrank the population and zeroed the rarity weight of a genuinely rare URL; rarity is now measured over all accounts.
- **Verified:** real browser (one-click simulation -> 6 SIMULATED clusters), CLI push of an external feed (LIVE cluster alongside simulated ones), auth/validation/error paths; 520 + new tests passing, `ruff` clean.
- **Not done:** no real account-level feed; buffer is in-memory only; no real-PHEME run.

---

## Integration of the `Nitin` branch into `main` (2026-11-29)

Merged `main` into `Nitin` (main kept as the base; its Docker, CI gates, lint config, scripts, trained content/virality models and redesigned frontend are untouched) and layered on the pieces main did not have:

- **Browser extension** (`extension/`): Manifest V3 claim checker (context menu, popup, options, closed-shadow-root overlay); 10 Node unit tests + manifest/permission tests (`tests/test_extension.py`); CI's frontend job now also runs `node --test extension/tests/*.test.mjs`.
- **Live analytics:** `api/analytics.py`, `GET /v1/stats/analytics`, `PostgresStore.get_recent`, and a "Live Analytics" block on the monitoring page's System Overview tab (counts, 24 h timeline, language and score distributions, coordination/awaiting-confirmation counts) built from real scored stories.
- **Held-out-source content benchmark:** `ml/eval/content_benchmark.py`, `scripts/fetch_datasets.py`, `scripts/benchmark_content.py`, `models/char_ngram_classifier.py` (dependency-light baseline), `docs/benchmark.md`, `data/processed/content_benchmark.json`. Hindi macro-F1 0.964 (random) -> 0.887 (unseen sources); English 0.960 -> 0.933. The production embedding classifier (0.940 on a random split) has not yet been run under this protocol.
- **Project hygiene:** MIT `LICENSE`, `CONTRIBUTING.md`, PR/issue templates, `Makefile`, `docs/viva-walkthrough.md` (renamed from `demo-script.md` when merging `arpan`, whose evaluation script keeps that name).
- Validation: `pytest tests/` -> 508 passed; `ruff check .` (main's config) clean; bandit, compileall, frontend contract job and Node tests pass.

---
## Old, unrelated evidence on fresh articles (2026-12-03)

- **Report:** the extension marked freshly published articles as false and cited a 2018 fact-check that was not even about the same matter.
- **Cause (read from the code; not yet reproduced on the user's data):** every fact-check the retriever returned was eligible as evidence regardless of age, and `matched_url`/`matched_title` were attached to the verdict whenever the knowledge base returned anything above the low band (0.40 similarity). Without the LLM, a topically similar fake-labelled item was enough for a FAKE verdict. With the LLM, the prompt carried no dates and did not say a related fact-check is not evidence about this claim. The extension showed only the title and link, so a weak 2018 match looked like proof. The importer also stamped "now" on items with a missing date, which would make an old fact-check look fresh.
- **Fixed:** (1) `rag/evidence.py`: a match older than `RAG_STALE_AFTER_DAYS` (default 365) with similarity below `RAG_STALE_MIN_SIM` (default 0.80) is dropped before the verdict is formed, in the scorer, the LLM context and the diagnostics mirror; old near-identical matches (recirculating hoaxes) still count. (2) The LLM prompt now includes each fact-check's publication date and today's date and tells it to answer UNVERIFIED unless a fact-check is about the same specific claim. (3) The API returns `fact_check_similarity`, `fact_check_date`, `fact_check_age_days`, `fact_check_relevance` (`direct` only above 0.92, otherwise `related`). (4) The explanation no longer says "closely matching" for a related match and mentions its age. (5) The extension shows "62% similar · published May 2018 (8 years ago) · about a similar story, not necessarily this one" under the link and highlights it when the match is only related. (6) The importer stores an empty date when unknown instead of "now". (7) `scripts/explain_match.py` lists each match's date and flags those the age rule ignores. Tests: 45 Python, 2 extension.
- **Verification on the user's data (3 flagged articles, local run of 64eb08a):** none is flagged false any more (all UNVERIFIED), but two still cited an old match because the evidence module read only ISO dates and live-feed items store RSS dates (`Sat, 06 Jan 2018 09:40:14 +0000`); the age came back empty and an unknown date was never held against a match. Also found: 810 of the Hindi dataset's 6,487 rows have no date and the first importer stamped them with the import day, and `scripts/explain_match.py` considered 30 nearest points while the scorer sees 5, so its "decided by" line named an entry the real scorer never sees.
- **Second fix:** `rag.evidence` now reads RFC 2822 dates as well as ISO; a bulk-imported point whose date is within two days of its ingestion time, or missing, is treated as undated, and an undated imported point is treated as old (live items always have a date); the live ingester stores ISO dates; `rag_scorer.SEARCH_TOP_K` is shared with `rag.diagnostics`, so `explain_match.py` decides from the same 5 nearest points (rows marked `*`). Re-importing the Hindi dataset (idempotent) would store the 810 missing dates as empty instead of the import day, but is no longer required for correct behaviour.
- **Second verification (local, 831d742):** all three flagged articles now return UNVERIFIED with no fact-check cited (`band=none`: every retrieved fact-check is old and only related). Three fresh articles: none flagged FAKE or REAL; one (a cricket result) cited an unrelated fact-check (Ganesh Visarjan video, similarity 0.49, 209 days old, inside the 365-day window) because nothing stopped weak-but-recent matches from being displayed. 810 of 3,454 Hindi-dataset points still store the import day as their date (FakeCovid: 0); the code ignores that date but the stored value remained.
- **Third fix:** `RAG_CITE_MIN_SIM` (default 0.60): a match is shown as evidence (link, title, Evidence line, API `fact_check_*` fields) only if it is near-exact, or the LLM ruled FAKE/REAL from it, or its similarity is at least 0.60. Presentation only: the RAG verdict, confidence and fusion are computed exactly as before. `scripts/fix_import_dates.py` (dry run by default, `--apply` to write) blanks the 810 import-day dates, payload only. Unexplained: 3,503 Hindi rows are loaded but 3,454 carry the Hindi tag in the KB; the loader yields 3,503 unique ids, so the likely cause is the live ingester re-writing the same BOOM articles (same id, no dataset tag). Not verified.
- **Third verification (local, 3cebc2c):** the cricket result no longer cites an unrelated item; the six earlier articles are unchanged. Two viral claims already rated false by fact-checkers (a "2% fee on online transactions" claim, a fake Army nursing recruitment notice) returned UNVERIFIED. **Root cause disclosed by the user: the live ingester had been off for more than a month**, so recent fact-checks were not in the KB; the imported datasets are 2020-2021. This is a data-freshness problem, not a scoring one. Not yet verified whether the two fact-checks exist in the KB after a refresh.
- **Added:** `scripts/refresh_kb.py` (catch-up from the newest archive pages of every source plus one feed pass, with a before/after freshness report; `--report-only`, `--loop HOURS`); extension wording: UNVERIFIED now reads "No matching fact-check found" with no percentage and a caveat that this is not a finding. PIB Fact Check is not among the 14 ingested feeds. Recall on fresh hoaxes has not been measured (two examples, not blind).
- **Freshness tooling (submission week):** the ingester had been off for over a month and the feed list is only 14 sources, so freshness is not guaranteed. Added `scripts/probe_feeds.py` (read-only: which feeds answer and how old their newest item is), `scripts/import_factcheck_api.py` (Google Fact Check Tools API, free key, report-only unless `--apply`), `scripts/add_factchecks.py` (real published fact-checks you pick by hand, validated, tagged `curated-by-hand`), `rag/provenance.py` (dataset tags; only the two historical datasets are subject to the import-day-stamp rule), and `docs/data-freshness.md` (order of work and a freeze checklist). `refresh_kb.py --loop` was removed so nothing can start during a presentation. None of this was run against real feeds or the real API from the build environment (no network access to those hosts); first runs are on the user's machine.
- **Local probe (5231ffe):** all 14 feeds reachable, each with an item from the last 14 days; the KB's newest live-fed fact-check is 101 days old (68,488 live-fed points, none in the last 90 days). This is the full explanation for the missed hoaxes. Catch-up needed a date cutoff: most sources page 10 items at a time, so 101 days is dozens of pages and a fixed page count either under- or over-fetches. Added `--since-days` to the backfill (stops each source at the first page with nothing inside the gap, and does not embed older items) and made `refresh_kb.py` derive it from the measured gap. Backfilled RSS dates are now normalised to ISO.
- **Catch-up run (local, 4a9676c):** `refresh_kb.py` took 491 s, 1,797 upserts, no 403/429, KB grew 68,488 -> 70,145 live-fed points, newest item 0 days old, 142 in the last 7 days (BOOM EN/BN only 60/2: their pagination does not advance). Recognition test on 5 fresh fact-check headlines: all 5 cited, 3 FAKE, 1 UNVERIFIED, 1 REAL (wrong). The nursing-notice hoax was cited (Factly debunk, similarity 0.853) but not labelled FAKE; the 2% fee hoax was not found (PIB Fact Check is not a feed; only 2022-23 UPI-fee items exist, correctly ignored as old). Not a blind test: the headlines came from items ingested minutes earlier.
- **Bug found and fixed (verdict extraction):** the heuristic that labels feed items with no rating treated any "real", "true", "confirmed" or "सच" in the headline or body as a TRUE rating, so "Video Is Not Real" was stored as `real`, and almost every Hindi "वायरल वीडियो का सच" headline too. Now the headline decides, a negation ("not real", "does not show", "No, ...") means debunk, `real` needs an explicit affirmative phrase in the headline, and bare "सच/सत्य/real/true" in a body no longer counts. `scripts/fix_verdicts.py` (dry run by default) re-checks live-fed points currently marked `real` and changes those the new rules do not support to `fake` or `misleading`. Unknown how many stored points are affected until the dry run; the live-fed KB is about 70k points.
- **Also changed:** (1) a very close match (>= 0.85) to a fact-check published within 120 days is treated as direct: its verdict is used without the LLM, which answered UNVERIFIED for a debunk whose title repeated the claim (`RAG_FRESH_DIRECT_SIM`, `RAG_FRESH_DAYS`); based on one observed case, so tune before relying on it. (2) `RAG_CITE_MIN_SIM` default raised 0.60 -> 0.70 after a 0.634 on-topic but non-ruling pollution article was still cited.
- **Caveat:** the 365-day / 0.80 defaults are judgement calls, not measured. Most imported fact-checks (FakeCovid, Hindi set) are several years old, so only near-identical claims will use them. Items already ingested with a missing date were stamped with the import day and will look fresh until re-imported.
- **Not done:** a labelled set of fresh articles to calibrate the two numbers; the extension still shows a verdict whose other signals (classifier, source, spread) may be weak, which is a separate review.

---

## Embedding collapse in Tamil/Telugu: measured, explained, mitigated (2026-12-03)

- **Local probe (commit b105895, 73,424-point KB):** random pairs of *different* entries: English mean 0.20 / p95 0.45 / 0.3 % >= 0.90; Hindi 0.38 / 0.61 / 0 %; Marathi 0.29 / 0.52 / 0 %; Gujarati 0.40 / 0.64 / 0 %; **Telugu 0.68 / 0.94 / 13.4 %; Tamil 0.79 / 0.95 / 24.1 %**; Malayalam 0.30 / 0.51 / 0 % on only 66 entries; Bengali/Punjabi/Urdu 68/16/16 entries (too few). So a 0.95 match in Tamil/Telugu is close to meaningless, which is why real Tamil/Telugu stories were matched to unrelated Telugu fact-checks at 0.946/0.969.
- **Cause (confirmed from the model's documentation):** `paraphrase-multilingual-MiniLM-L12-v2` was trained on 50+ languages that include gu, hi, mr, ur but **not** bn, ta, te, ml, pa, kn. Four of the project's eight target languages (bn, ta, te, pa) are outside the model's training set. Malayalam/Bengali probably look fine only because imported items carry an English claim as title and the samples are small (hypothesis).
- **Groq inside the app:** 20 "Groq arbitrated" INFO lines (18 from seeding) and 2 rate-limit warnings; for the two checked claims the LLM decided (electoral bonds -> UNVERIFIED 0.65, final label REAL 0.4 after fusion with source credibility; RBI -> FAKE 0.96, final FAKE 0.7). So the earlier "REAL 0.4" for electoral bonds was not the LLM's opinion; Groq itself is unsure.
- **Added:** `RAG_LANGUAGE_MIN_SIM` per-language retrieval floors (`ta=off,te=off`; default empty = unchanged) applied in the scorer before embedding/search, mirrored in `rag/diagnostics.py`; `scripts/probe_similarity.py --suggest` prints the exact `.env` line (only collapses with >= 100 entries); `scripts/probe_model.py` re-embeds a KB sample with a candidate model (e5-small, LaBSE, bge-m3) and compares with the stored vectors, writing nothing; `docs/language-coverage.md`. 25 new tests.
- **Not done:** switching the default floors on for the repo (needs agreement with Arpan); testing candidate models (needs network access to download them); migrating the KB to a model that covers the languages.
- **Candidate model results so far (local, e5-small):** unrelated-pair stats no longer collapse for te/ta, but every mean rises to about 0.8 (a different scale, not worse quality). The first version of `probe_model.py` labelled that "WORSE"/"COLLAPSE RISK" because it used absolute thresholds; that was a defect in our tool, not in e5. `compare()` now judges each language relative to English under the same model. LaBSE result still pending.
- **Added (2026-12-03):** `scripts/eval_retrieval.py`, a scale-free related-vs-unrelated test on real FakeCovid claim/native-headline pairs (recall@1/@5, MRR, AUROC, chance@1 per language, e5 prefixes supported, no Qdrant needed). 18 tests. No migration decision should be taken before it has been run for MiniLM, e5-small and LaBSE.

---

## Local final report on the Groq/gate fixes (2026-12-03)

- **Verified locally (commit 9365f80):** `check_groq.py` -> Groq answered FAKE (0.9) in 0.67 s with `openai/gpt-oss-120b`, `max_tokens=1000`, `reasoning_effort=low`, `finish_reason=stop`; plan limits 1,000 requests and 8,000 tokens per minute (the token limit is what demo seeding trips). With the pause logic, seeding produced 2 "rate limited" warnings (2 s, 4 s) instead of 26 HTTP 429 lines. `RAG_FALLBACK_MIN_SIM=0.65` set in the git-ignored `.env`; the three test claims keep their labels (REAL 0.4, FAKE 0.7, REAL 0.4); doctor 9 ok / 1 warning (port 8000 held by another project's container) / 0 failed; full suite 778 passed; temporary clones deleted.
- **Persistent errors (wrong at every gate):** two real Tamil/Telugu demo stories are called FAKE by close matches (similarity 0.946 and 0.969) to unrelated Telugu fact-checks (Factly, live feed) whose stored verdicts look correct. Reading was done from titles/URL slugs by someone who cannot fully read Telugu, so it is a hypothesis: the embedding scores short low-resource-language text as near-identical.
- **Still unproven:** that Groq decided any of the three claim verdicts inside the app (no success log existed). Added an INFO line `Groq arbitrated: ...`.
- **Added:** `scripts/probe_similarity.py` (read-only, stored vectors only): similarity distribution of random pairs of different entries per language, flags `COLLAPSE RISK` / `inflated`. 6 new tests.
- **Open:** run the probe; if low-resource languages are inflated, propose a per-language similarity floor (a scoring change, to agree with Arpan); set `GROQ_MAX_RPM` from tokens per call (8,000 / total tokens in `check_groq.py`'s `usage`); the default `demo-key-2026` must be replaced before any real deployment.

---

## Local verification of the Groq/gate fixes (2026-12-03)

- **Local run (commit 3092159):** the 16 regression tests pass (they no longer depend on the local KB or `.env`). Live server: electoral bonds REAL 0.40, RBI FAKE 0.70, ISRO REAL 0.40; no "no content"/"parse" warnings, but 26 HTTP 429 during demo seeding (a burst of LLM calls) and no log line proving Groq answered, so "Groq decides these verdicts" is unproven.
- **Sweep (41 labelled stories, LLM off):** at the current gate (0.40) all 16 real stories are called FAKE by the fallback (23/25 fakes caught); gate 0.65: 6/16 real flagged, 22/25 caught, 1 fake without signal; 0.70: 4/16, 18/25, 5 without signal; 0.80+: 2/16 and 5/25 or fewer. The tool's own pick (0.92) is an artifact (no gate meets the 5 % budget) and is not recommended. 2 fakes are called REAL at every gate up to 0.70 and 2 reals are flagged even at 0.92: wrong/related KB entries, not gate problems.
- **Added:** `rag/groq_throttle.py` (pause after a 429 honouring `Retry-After`, shared by scorer and ingester; optional `GROQ_MAX_RPM`), `scripts/check_groq.py` (one-request proof with the app's exact settings), and the sweep now lists stories wrong at every gate with the deciding KB entry. 13 new tests.
- **Open:** choose and set `RAG_FALLBACK_MIN_SIM` locally (recommended 0.65, `.env`); inspect the persistent-error entries; decide with Arpan whether to change the repo default.

---

## Post-import verdict changes: findings and fixes (2026-12-03)

- **Local evidence (real Qdrant + model):** for the four claims checked (electoral bonds, RBI, ISRO, Chennai floods) no imported point appears in the top 8 matches and the RAG verdict is identical with and without them; the top match is a live-feed "misleading" entry at similarity 0.56-0.63 each time. So the import did **not** cause the 2 `test_negation_regression.py` failures; the no-LLM fallback acting on the existing KB did. Not yet confirmed by a no-import baseline run of the tests.
- **Groq:** the 404 was the model name (`llama-3.3-70b-versatile` no longer in the key's list). Switching to the reasoning model `openai/gpt-oss-120b` fixed the 404 but not the verdicts: with `max_tokens=100` it returns HTTP 200 with empty content (`finish_reason=length`), so every call still fell back. 1000 tokens returns valid JSON.
- **Fixes (this change):** `rag/groq_options.py` (reasoning-model budget + `reasoning_effort`, env overrides) used by both the scorer and the ingester; empty Groq replies are diagnosed in the log; `RAG_FALLBACK_MIN_SIM` gate on the no-LLM fallback (default unchanged) + `scripts/sweep_fallback.py` to choose it from data; `hermetic_rag` fixture so the two real-embedding regression modules no longer depend on the local KB or `.env`; `.env.example` and `docs/data-expansion.md` updated. 59 + 9 new tests.
- **Rejected from the review:** the suggested `if top.similarity > 0.25` -> `0.80` patch: that condition is not in the code (it is the arithmetic of `0.5 + (v-0.5)*sim` crossing 0.6), and an unmeasured 0.80 would also drop legitimate cross-language matches. Replaced by the measured gate above.
- **Open:** run `scripts/sweep_fallback.py` and the 16 regression tests locally; decide with Arpan whether to raise the default gate.

---

## Post-import verdict changes: diagnosis tooling (2026-12-03)

- **Reported (local run, real Qdrant + model):** import wrote all 4,936 points (68,488 -> 73,424). `tests/test_negation_regression.py` then failed 2 of its tests (`test_negated_true_story_is_fake_not_inherited_real`, `test_truncated_word_does_not_create_false_negation`): the credible seed story ("Supreme Court upholds electoral bonds judgment", The Hindu) came back UNVERIFIED instead of REAL, before any negation logic runs. The same run showed Groq answering 404.
- **Mechanism (from the code, not yet confirmed on the live KB):** in the ambiguous band (similarity 0.40-0.92) without a working LLM the scorer's fallback `0.5 + (v - 0.5) x sim` exceeds the 0.6 FAKE threshold for any sim > 0.25, so it copies the top match's verdict; a KB that is almost all debunks pulls a credible-but-related claim toward FAKE. Not caused by the importer alone: the live KB already had 68k points and Groq was failing.
- **Tools:** `scripts/explain_match.py` (read-only: nearest entries, band, verdict with vs without imported points), `scripts/ingest_datasets.py --remove-imported [--dry-run]` (deletes only points tagged `dataset`; reversible by re-import), `rag/diagnostics.py` (mirror of the scorer, test-checked against `RAGScorer`), `KBMatch.dataset`. Windows-safe cleanup of the temporary clones in `fetch_datasets.py`. 9 + 48 tests.
- **Open:** run `explain_match.py` on the failing seed text to identify the pulling entry; fix the Groq model name; decide (with Arpan) whether the no-LLM fallback should require a higher similarity.

---

## Data expansion: bulk fact-check import (2026-12-03)

- **New:** `rag/dataset_import.py`, `scripts/ingest_datasets.py`, `fakecovid` in `scripts/fetch_datasets.py`, optional `dataset` provenance field on `FactCheckItem`/Qdrant payload, `docs/data-expansion.md`, `make data`. Imports **4,936 fact-checks** (FakeCovid, CC0: 1,482 India items; Hindi dataset, MIT: 3,503 distinct fact-check articles); 4,073 are in Indian languages, incl. 120 Telugu, 66 Malayalam, 52 Marathi, 51 Tamil, 44 Bengali. Reuses the production ingester path, idempotent ids.
- **Deliberately not imported:** ordinary news (`authentic.xlsx`, IFND "TRUE") as verdict "real" (would let negated claims inherit labels); IFND "Fake" (licence unstated, ~20 % synthetic `augment` source).
- **Correction:** the Hindi dataset repeats articles (15 Vishvas News pages x ~200), so the earlier benchmark was optimistic. Loader now de-duplicates by URL; Hindi random 0.964 -> 0.955, unseen sources 0.887 -> 0.857, worst held-out fold 59 % -> 40 %. `docs/benchmark.md`, README and walkthrough updated; IFND unchanged.
- **Not verified here:** an actual import into Qdrant with the real MiniLM model (model download blocked in the build sandbox). Verified with fakes (48 tests) and dry runs on the real files.

---

## Merge of `arpan` (PR #20) into `main` via `Nitin` (2026-12-03)

Resolved the three conflicts on the `Nitin` branch (Arpan's commit `1edf4e7` is kept with its original author): `api/routes/stats.py` (union of imports; the new `/v1/stats/analytics` route now sits behind the same API-key + rate-limit gate Arpan added to `/v1/stats`; its tests now send a key and gained a 401 test), `docs/demo-script.md` (Arpan's evaluation script keeps the name; the presentation flow moved to `docs/viva-walkthrough.md`), and this file (both sets of entries kept). Validation here: 585 tests pass; the 15 real-embedding tests in `tests/test_consistency_regression.py` and `tests/test_negation_regression.py` could not run in the sandbox (model download blocked) and must be run where the MiniLM model is available.

---

## Live-ingestion demo (2026-12-03) — SHIPPED

- **Trigger:** user: "i just want to be able to live present how the ingestor is working and supposed to work like how slowly drip feeding expand the tgn, neural networks, graphs and the models etc". Seed expansion explicitly skipped: "Skip the seed expansion 50 is enough".
- **Court:** `.court/20261203-124036` ruled the original wish **GUILTY 6–0** (no fixed seed count/budget, no browser input path, heuristic signal presented as TGN, memory-only state). Conditions: bounded seed count (resolved by the user's 50-story decision), a browser-visible drip feed with a real source/tier/credibility input path that survives restarts and labels the heuristic, and one acceptance test + ≥95% sign-off gate.
- **Shipped backend:** `api/routes/ingest.py` — master-key + rate-limited `POST /v1/ingest` (`source_key`, optional `source_name`/`tier`/`credibility`/`label`, `spread_count`), `GET /v1/ingest/timeline`, `GET /v1/ingest/graph`, `GET /v1/ingest/scenario`, `POST /v1/ingest/replay`, `POST /v1/ingest/reset`, `GET /v1/ingest/sources`; router registered in `api/main.py`. Items are constructed exactly like the seeder and run the same `process_item`. Per-source demo hosts prevent two editorial outlets from being flagged as coordinated. Events append to `data/ingestion_demo/events.jsonl` (gitignored).
- **Shipped UI:** `/evaluator` "Drip-Feed Ingestion" presenter — KPI strip (steps/sources/nodes/cascade/CIB/verdict), **8-stage execution trace** (INGEST → LANGUAGE → MINILM EMBED MATCH → CLUSTER STATE → 4 SCORERS → WEIGHTED FUSION → OVERRIDES/GATES → VERDICT) with live values, verdict timeline with gate chips, SVG score-evolution chart, radial cascade graph by depth, graph-feature table, live `0.35*rate + 0.40*cascade + 0.25*depth` arithmetic, coordination/CIB panel with cluster members, cluster-items table, and a permanent honesty label (deterministic heuristic, not the trained TGN; replay, not persisted clusters). STEP/AUTO-PLAY are serialised to prevent a concurrent-ingest race.
- **Scenarios:** `rumor_arc` — 7 steps: tier-3 claim → WhatsApp (6 amplifiers) → Facebook (10) → Twitter thread (20) → second Facebook page (28) → AltNews tier-0 debunk → Newschecker second debunk. `bill_arc` — 20 steps: social claim + amplification (spreads 2/4/6/8) → Thinanthi tier-2 → The Hindu (withheld: single trusted source is not confirmation) → PTI resolves the gate → NDTV → Indian Express → PIB → AltNews/BOOM/Factly confirmations → two negations (FAKE) → The Hindu/ANI/AltNews/PIB/Hindu recovery (REAL).
- **Phase 0 baseline:** the 169 pre-existing uncommitted e2e tests ran first: **128 passed / 41 failed**. All 41 are assertions on unimplemented M4 features (Bearer auth, `is_demo` provenance, URL/lang validation, debunk-negation edge) from another process; not caused by this change, left untouched and out of scope.
- **Verification:** `tests/e2e/test_ingestion_demo.py` **9 passed**; core tracked suite `pytest tests/ --ignore=tests/e2e -q` **492 passed / 11 warnings** (703.87s on the 2026-12-03 audit run); combined **501 passed**. `ruff check` clean, bandit medium+ clean, compileall clean, frontend contract 36 passed, `node --check` OK.
- **Live smoke (real MiniLM, clean-seeded server):** `rumor_arc` — 7 steps: UNVERIFIED×5 with cascade 1 → 8 → 19 → 40 → 69 (tgnn 0.352 → 0.428 → 0.451 → 0.492 → 0.550; CIB off → on; actor cluster grows to 28), then AltNews T0 and Newschecker T0 **FAKE 0.70** with cascade 70/71 and `TIER0_FLOOR` + `TIER0_VERDICT`. `bill_arc` — 20 steps: **UNVERIFIED×6** (social + Thinanthi + a single The Hindu report withheld by the source gate), **REAL×7** (PTI resolves and label propagation carries the trusted story through NDTV, Indian Express, PIB, then AltNews/BOOM/Factly with `TIER0_CEILING`), **FAKE×2** (both negations, cosine 0.812/0.967 vs nearest cluster, `CONTRADICTION_GUARD`), **REAL×5** (recovery: affirmative duplicates leave the negation clusters and rejoin the verified story). Cascade 3→38, actors 8, tgnn 0.488 at the end.
- **Restart survival:** killed and restarted the server, then replayed both scenarios — identical labels and numbers reproduced (`rumor_arc` UNVERIFIED×5→FAKE×2 with cascade 1/8/19/40/69/70/71 and tgnn 0.352/0.428/0.451/0.492/0.550/0.552/0.554; `bill_arc` UNVERIFIED×6→REAL×7→FAKE×2→REAL×5 with cascade 3/8/15/24/25/26/27/28/29/30/31/32/33/1/1/34/35/36/37/38).
- **Bug found by the expanded scenario:** two events from the same source with the same title collided on item id, and a non-matching event could overwrite the earlier cluster. Fixed by hashing the content into the item id (deterministic replay preserved). A UI race (rapid STEP clicks) was also found and fixed with a request guard.
- **Open:** court retrial on the measured artifact; 41 foreign e2e failures disclosed; Codecov upload still needs a workflow-scoped token.

## Consistency-fix round (2026-11-30) — live matrix failure modes

- **Trigger:** user asked "fix these" after a clean-seeded 9-base × 7-variant `/v1/check` matrix showed only 39/63 (61.9%) consistent. Six failure modes were measured: (1) ALL-CAPS + `!!!` collapsed cosine below the 0.70 match threshold (S1 0.896→0.684, S2 0.867→0.609); (2) negation variants landed at 0.62–0.69 so the guard never fired; (3) a negation-created cluster contaminated later affirmative variants (`stored_reference` inherited unconditionally); (4) negating a verified tier-0 debunk inherited the fake floor; (5) a tier-3 fake seed scored ~0.255 → REAL; (6) unmatched novel claims defaulted to REAL.
- **Fixes shipped (all verified by tests, no hallucinated APIs):** `nlp/text_utils.py` normalizes NFKC + casefold + punctuation collapse before embedding (measured S1 caps 0.684→0.975, S2 caps 0.609→0.951, Hindi negation 0.713→0.929). `pipeline.py`: lexical-coverage fallback match (cosine ≥0.50 with ≥60% claim coverage); de-contamination (inherited flip only when the new claim actually contradicts the stored reference, otherwise re-search); polarity-aware contradiction (negating a trusted debunk → REAL); coverage-guarded known-story label propagation; trusted labelled-cluster preference over unlabelled user clusters (fixes a negation-created tier-3 cluster stealing later near-duplicates); and a 60% claim-coverage requirement on every cluster match so two different Hindi stories at cosine 0.709 cannot merge (measured coverage 0.476 and rejected, vs 1.00 for genuine near-duplicates). `models/detector.py`: `KNOWN_STORY_FAKE_FLOOR=0.65` / `KNOWN_STORY_REAL_CEILING=0.30`, polarity-specific guard override, and an UNVERIFIED no-evidence gate for all-tier-3 clusters with no fact-check/RAG verdict.
- **Regression tests:** `tests/test_consistency_regression.py` now has 11 real-embedding tests (shouting, de-contamination, Hindi negation, debunk polarity, fake seed, novel claim, typo/permutation, near-duplicate label, repeated novel claim, unrelated-similar-seed isolation, labelled fake near-duplicates + negation). Combined targeted run: **18 passed / 1 warning in 258.94s**. Full suite: **492 passed / 0 failed / 11 warnings in 642.32s**. Clean-seeded live matrix: **63/63 (100%)** — exact 9/9, negation 9/9, lowercase 9/9, ALLCAPS+`!!!` 9/9, permutation 9/9, paraphrase 9/9, typo 9/9; every base S1–S9 7/7; no failures.

## Reliability / grade-recovery pass (2026-11-30) — CLOSED (one fix shipped, further changes convicted 6–0)

- **Trigger:** user reported that a one-word deviation from an already-seeded story can change the verdict; a 2-day evaluation is ~50% of the semester grade. Instructions: detailed todos, stay on `arpan`, no change unless >=95% sure, no hallucination, court/grill/doubt for decisions, keep docs and README current.
- **Plan and risk:** `docs/grade-recovery-plan.md` (exit: >=0.95 consistency, zero P0 flips, negation tests green, full suite green, live smoke, demo script, current docs) and `docs/grade-risk-matrix.md` (R1 verdict flip 5x5=25 CRITICAL; R3 truncation 16; R5 RAG edge 16; R2 negation 10 HIGH; R4 multilingual 12; R6 Groq 12; R7 repeat drift 9; six full failure-mode analyses, 13 named missing tests, 16 explicit UNKNOWNs).
- **Harness oracle corrected:** the first version compared perturbed submissions to the editorial seed label, which is invalid because an exact user submission is an untrusted tier-3 claim and may legitimately differ from a trusted seed. Corrected oracle = verdict of the EXACT user submission of the same story.
- **Cold-start baseline (`docs/consistency-baseline.md`):** 236 labelled cases, 214 consistent, **22 flipped / 9.32%**. Exact 0/50 (0%), synonym 1/4 (25%), typo 8/32 (25%), deletion 4/50 (8%), reorder 2/50 (4%), number_date 7/50 (14%). Transitions FAKE->UNVERIFIED 9, UNVERIFIED->FAKE 6, REAL->UNVERIFIED 5, UNVERIFIED->REAL 2; flips cluster near score cutoffs 0.35/0.60. Qdrant unavailable -> RAG signal absent in this run.
- **Scenario mismatch found:** the cold-start harness clears clusters before every case. A focused probe with the seed present (story 1, electoral bonds) stayed REAL for exact, typo and one-word changes (0.3086/0.3090/0.3094), all in the seed cluster. `scripts/eval_consistency_seeded.py` now measures all 50 seeded stories in the seeded scenario; first half running, second half pending.
- **Seeded-mode aggregate (pre-fix):** 186 rows; 18/186 (9.7%) flipped vs the SEEDED verdict, but that oracle is wrong for the same reason as cold start — an exact user submission is untrusted tier-3 and legitimately differs from a trusted seed. With oracle = exact user submission, only **3/186 (1.6%)** wording flips: `07-deletion`, `30-typo`, `31-reorder`; the other 15 are source-tier asymmetry. Same-cluster: 167 consistent, 13 flipped; 5 flipped with a different cluster.
- **Real defect fixed (test-first):** `pipeline.py` passed `f"{item.title} {item.content}"` into `detect_contradiction`; `item.title` is a 200-char slice and cut "nominal" to standalone "no", which `_ENGLISH_NEGATIONS` matched, forcing story 7 (ISRO Chandrayaan-4, seed REAL) to FAKE 0.85 for exact/synonym/typo/reorder submissions. New async regression test `test_truncated_word_does_not_create_false_negation` went RED (1 failed / 4 deselected) with a manual revert and GREEN with the fix (whole negation file 5 passed / 73.88 s). `git stash push -- pipeline.py` proved unreliable for revert-to-verify; a controlled manual edit was used instead. Fix: pass full `item.content` to the guard. Post-fix seeded harness halves re-running.
- **Court case:** `.court/grade-recovery-case.md` contains user quotes, constraints, code-path map, risk summary, corrected evidence, ranked hypotheses, options A-E and the decision rule. No verdict yet; branch `arpan` throughout.

- **Fix shipped:** `pipeline.py` now passes full `item.content` to the guard instead of truncated `title + content`; new `tests/test_negation_regression.py` case `test_truncated_word_does_not_create_false_negation` verified RED -> GREEN -> manual-revert-RED (git stash was unreliable for revert; a controlled edit was used). No other application source changed.
- **Post-fix verification:** full suite **481 passed / 0 failed / 11 warnings in 487.22 s** (480 baseline + 1 new test; 477 original + 3 concurrent security edits + 1 new test). Live smoke on `run.py --seed-demo`: `/v1/health` 200; negation `POST /v1/check` -> FAKE 0.7 with fresh cluster; exact non-negated ISRO story -> REAL 0.333 in the seeded cluster. The returned headline is still truncated to 200 chars, but verdict scoring no longer uses it for the guard.
- **Court decision:** quick trial `.court/20261130-155938` (6 jurors, seed 236217) ruled **GUILTY 6–0** on any further pipeline change. The verified truncation fix is kept; no additional change made. Full verdict: `.court/20261130-155938/VERDICT.md`.

## Phase 6 court gate — conditions 1 and 2 satisfied (2026-11-29), training still blocked

- Second court trial `.court/20261129-183459` (12 jurors) ruled the in-house trained-layer plan **GUILTY 12–0**: the old ">=95% better" gate had no metric, no measured baseline and no independent held-out set; data licences/provenance were unverified. Verdict: **do not train yet** — define the gate, clear the data, run an independent test first.
- **Condition 1 (gate defined):** `docs/phase6-gate.md` now separates the user's ">=95% sure" confidence rule from a measurable model gate: precision >= 0.95 with Wilson lower bound >= 0.90, control FPR <= 0.05, no accuracy regression vs the shipped guard, plus separate agent confidence >= 95%. Telugu is explicitly out of scope; no fabricated translations.
- **Condition 2 (data cleared):** verified from primary sources — VitaminC CC BY-SA 3.0 (splits 370,653/63,054/55,197; labels SUPPORTS/REFUTES/NOT ENOUGH INFO); X-Fact MIT (25 langs, fine-grained veracity labels); **XNLI rejected (licence UNKNOWN)**; substitutes SNLI CC BY-SA 4.0 and MIT Hindi NLI datasets.
- **Independent test built and reviewed:** `scripts/build_phase6_holdout.py` (one-off, requires `pyarrow` installed in `.venv311`) generated `data/heldout/phase6_contradiction.jsonl` — 414 rows (207 contradiction pairs, 207 controls) from the project demo stories and the **VitaminC test split only**; no training data used. The earlier 464-row version is superseded: it negated REFUTES claims (making them true) and called them contradictions, while omitting negated SUPPORTS claims (the real positives). The corrected construction: SUPPORTS -> negated claim is CONTRADICTION and unnegated claim is a control; REFUTES -> negated claim is a control (negating a refuted claim makes it true); NOT ENOUGH INFO excluded.
- **Label review delegated and aggregated:** four independent reviewer subagents reviewed all 414 rows (`phase6_review_chunk_1..4.csv` -> `phase6_reviewed_chunk_1..4.csv`): 15 label corrections, 5 discards. Frozen ground truth: `data/heldout/phase6_contradiction_reviewed.jsonl` (409 rows: 207 contradictions, 202 controls); per-chunk tally in `docs/phase6-review-summary.md`. Duplicate IDs were suffixed to keep rows distinct.
- **Measured guard baseline (frozen reviewed set):** `docs/phase6-baseline.md` — precision **0.9136** (TP 74, FP 7), recall **0.3575** (FN 133), control FPR **0.0347**. A trained layer must beat this while meeting the gate's precision >= 0.95 / Wilson LB >= 0.90 / FPR <= 0.05 limits with suite green.
- **Still blocked:** final human spot-check of the 15 reviewer changes and 5 discards (court required human review; the user delegated the bulk pass to subagents). No model downloaded or retrained; no application code changed. Branch `arpan` throughout.

## Continued-development decision (2026-11-29) — court GUILTY 6–0, no code change

- **Trigger:** user said "then continue development" with the usual constraints (no changes unless >=95% sure, no hallucination, use court/grill/doubt for decisions, stay on `arpan`).
- **Evidence gathered:** the shipped guard's 7 remaining FPs on the frozen 408-row set are all negated-true references whose asserted number/date differs from the reference (e.g. "born October 18" vs "born October 19"). A narrow numeric/date-mismatch pre-flip rule was proposed but **not applied**.
- **Independent validation probe (read-only):** on a fresh VitaminC **validation** split (300 SUPPORTS-NEG positives, 300 REFUTES-NEG controls), the current guard scored precision 0.6376 / recall 0.4633 / FPR 0.2633; the proposed hardened rule scored precision 0.6881 / recall 0.2500 / FPR 0.1133 — it reduces false positives but halves recall and still misses every gate limit. Validation parquet and probe scripts are in `data/heldout/_vitaminc_validation.parquet` and `.court/val_*_probe.py`.
- **Court trial:** `.court/20261129-223307` (quick, 6 jurors, seed 727057) put four options on trial: (A) harden guard with numeric/date rule, (B) principled threshold retry of the trained layer, (C) stop, (D) tackle truncation/Groq. Jury voted **GUILTY 6–0**; charges that stuck: the >=95% gate has no measurable method; the rule was derived from and graded on the same 7 rows (circular, n=7); the numeric false-negative risk is unquantified with no regression tests.
- **Sentence respected:** change nothing in the verified guard on this record. Keep the shipped guard and showcase. Reopen only with a measurable >=95% method, numeric-contradiction regression tests that prove genuine number/date contradictions still fire, and independent pre-existing validation showing no new false negatives.
- **Verification:** no application source changed; no test run needed because no code changed. Branch `arpan` throughout.

## Negation-bug fix (2026-11-29) — complete

- **Trigger:** user reported that negating a seeded true story (Supreme Court / electoral bonds) still returned TRUE.
- **Reproduced in-process (no files changed during investigation):** seed "Supreme Court upholds electoral bonds judgment" (`run.py:42-51`, The Hindu, credibility 0.92, label `real`), then submit "Supreme Court did NOT uphold electoral bonds judgment" through the same `pipeline.process_item()` path `/v1/check` uses.
- **Root cause (verified):** real MiniLM cosine between the two texts = **0.8444** > `CHECK_MATCH_SIMILARITY_THRESHOLD=0.70`; `_find_matching_cluster()` (`pipeline.py:58-78`) reuses the original cluster, `StoryCluster.representative` stays the higher-credibility seed, all scorers read the original text, and the Tier-0 override (`models/detector.py:414-433`) applies the seed's `label="real"` verbatim. Result: original REAL (0.1022), negation REAL (0.1088), same cluster. Symmetric leak confirmed for negated Tier-0 FAKE seeds.
- **Contributing:** no query-time NLI/contradiction logic exists anywhere; frozen MiniLM classifier and RAG stored-label inheritance are both negation-blind; Groq adjudication is skipped in band 1 and when no key is configured; 200-char truncation.
- **Test-first:** `tests/test_negation_regression.py` added BEFORE the fix and confirmed **RED** on real cached MiniLM embeddings (precondition test measures cosine >= 0.70; bug test saw both results share cluster id `a9c48c5cbdd95cbe`). Baseline suite re-measured independently: **473 passed / 0 failed / 11 warnings in 447 s**.
- **Decision:** `court` trial `.court/20261129-172559` returned **GUILTY 12–0**; its conditions forced a single committed fix, a real-embedding red→green→revert-red run, and reproduction through the real `/v1/check` + serializer. Chosen: narrow deterministic contradiction guard only. A custom in-house trained negation/veracity layer is **deferred** — no contradiction-labeled training data exists, and `approach.md` B-1 notes the existing trained logistic forecasts virality, not veracity.
- **Fix:** new `nlp/contradiction.py` (English + Indic negation cues, asymmetric claim-token coverage >= 0.60, and NO negation cue in the reference); `pipeline.py` declines cluster reuse when the trusted tier-1 `real` representative is contradicted and stamps `contradiction_reference` so repeat submissions stay FAKE; `models/detector.py` gained optional `contradiction_flip`/`contradiction_reference` params and applies the FAKE override AFTER `apply_source_gate` so the high-risk source gate cannot downgrade it — with `fact_checker_verdict=None`, `floor_applied=False` and a `contradiction_flip=True` marker so no fact-check provenance is fabricated. No new model downloaded.
- **Reviewer pass (all findings addressed):** two HIGH false-positive modes — a verified-true NEGATIVE headline plus a faithful negation (was wrongly forced FAKE) and Indic substring cues `ना`/`না` inside the word `नाम` ("name") — fixed by reference-polarity checking and removing the ambiguous cues. Also fixed repeat-submission drift, fabricated fact-checker metadata in debug/Postgres, and fragile `rep` binding.
- **Verification:** regression tests **4 passed**; revert-to-verify (`git stash` of `pipeline.py` + `models/detector.py`) → **2 failed / 2 passed**, restore → green; real `POST /v1/check` via `TestClient` now **HTTP 200, `label=FAKE`, confidence 0.7**, fresh cluster, explanation naming the verified story; final full suite **477 passed / 0 failed / 12 warnings in 478.38 s** (473 baseline + 4 new tests). No coverage run locally (documented Windows teardown flake).
- **Known limitation:** the guard is intentionally scoped to trusted `real` references; negated `fake`/debunk-framed seeds remain unchanged because their label semantics are ambiguous. Truncation (200 chars) and Groq-skipped paths are documented contributing factors, not addressed here. No automated verdict on a real court ruling should ship without human review and licensing clearance (court sentence).

## Live verification round (2026-11-28) — complete

- **Bring-up:** `python run.py --host 127.0.0.1 --port 8000 --seed-demo`; ready in ~120 s (seeds 50 stories, then loads MiniLM). Runs **degraded** (no Postgres/Redis/Qdrant).
- **Public surface:** `/`, `/evaluator`, `/monitoring`, `/soon`, `/v1/health`, `/v1/stats` → **200**.
- **Seed data:** **50 demo stories** (25 fake / 15 real / 10 uncertain); languages en 18, hi 10, bn 4, ta 4, te 4, mr 4, gu 3, pa 3.
- **Authed API:** with the demo key → `GET /v1/stories/top?n=3` **200**, `POST /v1/check` **200**.
- **H-7 reproduced live (verified):** the server's `.env` `API_MASTER_KEY=demo_self@2026` did not match the shipped client constant `demo-key-2026`, so every authed call from the dashboard returned **401** (`/v1/stories/top`, `/v1/check`). Resolved for the demo by launching with `API_MASTER_KEY=demo-key-2026` (shell env overrides `.env`; the file is untouched). Confirms the audit finding is real and unmitigated in a default local run.
- **Benign console noise (no action):** Tailwind Play-CDN production warning (by design), `favicon.ico` 404 (no favicon shipped), Chrome DevTools `well-known` 404.
- **Deferred observation:** user submitted an electoral-bonds / Supreme Court claim and flagged the verdict as unexpected; per user direction this was left unchanged (not investigated). Recorded as an open item.
- **No application code changed.**

## QA round (2026-11-28) — complete

- **Scope:** full QA pass on `arpan` @ `be2e0a9` using the global qa-skills library (`qa-project-context`, `api-testing`, `release-readiness`, `coverage-analysis`). No application code changed. Report: `docs/qa-report-2026-11-28.md`; context file: `.agents/qa-project-context.md`.
- **Static (CI-parity):** ruff clean; `compileall` clean over APP_SOURCES; bandit no issues (7,438 LOC, Low 2 / Med 0 / High 0); `docker compose config` valid; frontend `node --check` clean.
- **Full suite:** `pytest tests/ -q --strict-markers` → **473 passed, 0 failed, 0 skipped** (410 s). Smoke **31 passed**; frontend contract **36 passed**.
- **Coverage:** CI-equivalent run → **473 passed**, **63.08 %** (2,564/4,065 statements), gate 60 % reached; ≈ **71.6 %** excluding the 486 parked-connector statements (`twitter_stream`, `telegram_monitor`, `general_ingester`).
- **Live smoke:** app boots degraded in ~4 s; public pages + `/v1/stats` 200; `/v1/stories/top` + `/v1/check` fail closed (no/bad key → 401) and pass with a key (200); degenerate `"aaaaa"` → 422. Cold first `/v1/check` ~70 s (MiniLM download), warm ~3 s.
- **Verdict:** **GO (conditional)**. Carried-forward non-blocking gaps: cold-start model download latency; local Windows coverage teardown flake (CI/Linux unaffected).

## Doc-refresh round (2026-11-28) — complete

- **Trigger:** post-migration verification re-ran the suite and found the tracked docs still cited the pre-`f6f44d1` count (README/GUIDE said 463; several docs said 400). The P0-fix commit `f6f44d1` added tests, so the real suite is now **473**.
- **Re-measured:** `.venv311` on Python 3.11.18 → `python -m pytest tests/ -q` = **473 passed, 0 failed** (682.54s). CI-equivalent coverage run = **473 passed**, **63%** (2564/4065 statements); `--cov-fail-under=60` satisfied. (Local coverage exits non-zero on Windows per the documented `0xC0000409` teardown flake; the printed summary is valid.)
- **Docs updated (counts/coverage only):** `README.MD`, `GUIDE.md`, `docs/PLAN.md`, `docs/TEAMMATES.md`, `docs/report_deepseek.md`, `docs/demo-state.md`, `docs/progress.md`, `docs/todos.md`.
- **Dated historical round records intentionally preserved** (per M-4 convention). No code changed; suite green.

## N round — pre-merge verification + live site bring-up (2026-10-17) — complete

- **N-1/N-2:** recon (`arpan` @ `a641a63`, clean tree, `.venv311` = Python 3.11.9) + repo-wide `uvx ruff@0.17.0 check .` → `All checks passed!`.
- **N-3:** split-half suite with `--cov-append` (dodges the Windows `0xC0000409` native flake that kills single-process full runs): 222 + 178 = **400 passed**, coverage **64.88%** (gate 60% reached).
- **N-4 (user-approved):** `.dockerignore` excluded `models/trained`, so a container ran the heuristic content scorer and `/v1/virality` returned 503 even though the code shipped. It now whitelists `content_classifier.joblib` (2 517 B) + `virality_logistic.joblib` (9 276 B); the 254 MB `pheme_cache.pkl` stays excluded. Separately, the ingester inherited the image's `/v1/health` healthcheck but runs no web server, so it always reported `(unhealthy)` — now `healthcheck.disable: true`.
- **N-5:** rebuilt (image 2.87 GB, 12:07) and brought up with `API_MASTER_KEY=demo-key-2026` so the static frontend's built-in localhost demo key matches (shell env overrides `.env`; the file itself is untouched). All 5 services Up. Cold start is ~275 s: 50 demo stories are seeded, then MiniLM is fetched from HF — compose defines no shared HF-cache volume, so every recreate re-downloads.
- **N-6/N-7 evidence:** `/v1/health` ok / postgres up / redis up; `/v1/check` 401 without a key, `label=UNVERIFIED conf=0.078` with one; `/v1/virality/benchmark` 200 with a non-null `model`; `POST /v1/virality` → `high`, P=0.989, 14 features; `/v1/stats` 22 978 KB entries; every page 200. In a real browser: the claim checker rendered `UNVERIFIED`, the evaluator's cascade probe rendered `SPREAD_FORECAST: LOW (class 0)` / `P: low 0.734 · medium 0.246 · high 0.020` with its disclaimer, and the monitoring dashboard loaded with `/v1/stats` + `/v1/stories/top?n=85` 200.
- **N-8:** handed to the user at http://localhost:8001 (key `demo-key-2026`) for manual testing; merge still deferred per standing instruction.
- **Files touched:** `.dockerignore`, `docker-compose.yml`, `tests/test_docker_delivery.py`, `docs/todos.md`, `docs/progress.md`.

## J round — baseline strength, requirements, supervisor (2026-10-17) — complete

- **J-1 Headline:** logistic regression on the *same* handcrafted baseline features beats the nearest-centroid reference: overall mean macro-F1 **0.3935 → 0.6900** (+75%); GB 0.6659. Logistic wins every LOEO window (count=25 0.302→0.769, time=30 0.489→0.627, time=120 0.445→0.690; best fold ferguson count=50 **0.925**). Artifact `data/processed/baseline_stronger_metrics.json`, script `scripts/baseline_stronger.py`. Advances **approach.md Phase 1B** (virality-class forecasting) — does **not** change the production detector (honest heuristic per decision B-1). Predicts virality, not veracity.
- **J-2 Requirements:** added `psutil>=5.9` (Tooling) for the supervisor; sentencepiece/sacremoses/scipy deliberately not declared (no direct import in the tree).
- **J-3 `scripts/run_supervised.py`:** rebuilt the team-plan supervisor — unbuffered child, wall-clock-timestamped flushed log lines, 15s psutil tree-RSS peak tracking, `logs/<job>_status.json` tombstone on every exit path. `logs/` gitignored.
- Path-consistency fix: `ml/temporal/baseline.py` now uses repo-absolute `DEFAULT_*` (matching `tgn.py`); the entrypoint test asserts both resolve to `config/ml_default.yaml`.
- TGN closure: pure-graph gate 0.17–0.19; hybrid head 0.287/0.181/0.325/0.245 → graph is auxiliary, not a replacement.

## K round — virality model shipped to a live surface (2026-10-17)

- **K-1/K-2:** `ml/temporal/virality.py` live predictor reuses `build_baseline_examples` for zero train/serve drift; `scripts/train_virality_model.py` writes the shipped per-window logistic artifact `models/trained/virality_logistic.joblib` + `data/processed/virality_benchmark.json` (overall mean macro-F1 logistic **0.6900** vs centroid 0.3935 — reproduces J-1 exactly). Run under `scripts/run_supervised.py`: exit 0, 75.1 s, peak 1.76 GB; tombstone `logs/virality_train_status.json`.
- **K-3/K-4:** `POST /v1/virality` (cascade → forecast) + `GET /v1/virality/benchmark`, both API-key gated, registered in `api/main.py`; `tests/test_virality.py` 10/10 green. The forecast response deliberately carries **no veracity `label`** — virality is a separate surface, labels are **event-relative tertiles**, and the disclaimer states both.
- **K-5:** `/evaluator` gained a 'Virality Research' panel (LOEO benchmark table + live cascade probe); `node --check` clean. Artifact + benchmark whitelisted in `.gitignore`.
- Honesty: production veracity detector unchanged (B-1); graph/TGN remains auxiliary.

## STATUS reconcile + floors + RAG enable (2026-10-15) — complete

- Verified root `STATUS.md` is untracked and 4 claims were false in this checkout: `docker-compose.yml:51` still `false`, no `floor_applied` in `models/detector.py`, `Dockerfile` 23 lines with no bake RUN, `requirements.txt` 51 lines range-pins only.
- `models/detector.py`: added `floor_applied: bool = False` to `DetectionResult`, set when Tier-0/RAG floors actually move the score, floor-aware confidence `max(raw * mult, 0.70)` when floored, floor note in `debug_explanation`.
- `docker-compose.yml:51` flipped `false` -> `true`; `tests/test_docker_delivery.py:24` assertion updated to `"true"`.
- `STATUS.md` reconciled to this checkout (Dockerfile/bake, requirements pins, RAG flag, confidence sections only).
- Verified: `v1/health` ok; `tests/test_docker_delivery.py` 2 passed; `TestFakeNewsDetector + TestSourceGate + serializers` 23 passed; earlier `test_pipeline + docker_delivery` 33 passed.

## Repository-wide audit (2026-10-15) — complete

Plan / todo:
- [x] Compare `arpan`, `main`, and `Nitin` ancestry, commits, and changed paths: `arpan` is the current tip (9 ahead / 6 behind `main`; 9 ahead / 5 behind `Nitin`).
- [x] Inventory project guidance, CI, test layout, data/model artifacts, and ML evidence against `docs/approach.md` and `docs/PLAN.md`; identified doc drift, research performance limits, and non-portable model artifacts.
- [x] Run full tests, lint, coverage, frontend syntax, compile, CLI help, and Compose validation: smoke 31/31; full/CI coverage suite 384 passed (superseded — current: 473), 22 warnings, 64.26% (threshold 60%); Ruff clean; JS syntax/compile pass; Compose configuration valid. Isolated coverage retry passed.
- [x] Summarize verified project status, branch divergence, blockers, and recommended next steps.

Verified during this audit: tests pass under Python 3.11.9; Python 3.12 from the CI matrix is not installed locally. Docker Compose configuration parses, but `docker info` cannot reach the Docker Desktop Linux daemon, so this session did not start/build containers. Local `models/trained/content_classifier.joblib` and `data/datasets/combined_train.csv` are ignored by Git; the classifier loads locally (sanity scores: fake 0.859, real 0.047) but `.dockerignore` excludes `models/trained`. Loading the local classifier emitted a scikit-learn 1.9.1→1.9.0 compatibility warning.

## Mentor demo readiness assessment (2026-10-15) — complete

- [x] Verified the UI form with the browser skill and the API with `TestClient`: `/`, `/evaluator`, `/monitoring`, `/v1/health`, and two `/v1/check` requests returned 200; claim text is not limited to the seed list.
- [x] Distinguished the fifty `DEMO_STORIES` from individual submissions, the 40,383-row local classifier-training set, and the RAG index. A new claim can receive a label without a direct fact-check match.
- [x] Mapped original scope: Phase 0 and Phase 1A have evidence; Phase 1B, 2, 3, and 4 are partial or awaiting evaluation. No defensible 100% completion claim.
- [x] Added the mentor run checklist to `docs/todos.md` and a current-scope note to `docs/approach.md` / `docs/PLAN.md`.
- [x] Recorded runtime caveats: this session used in-process API checks, not a live browser-to-server run. Postgres auth failed and Redis was unavailable, so the test app degraded to in-memory persistence and fail-open rate limiting; `docker info` cannot reach the Docker daemon.
- [x] Validated the scoped doc edits: `tests/ml/test_project_docs.py` passed (1 test) and `git diff --check` reported no whitespace errors.

Observed RAG-disabled requests: a normal-sounding benign test claim returned `REAL` (confidence 0.389) and a fictional free-coffee claim also returned `REAL` (confidence 0.312); neither had a direct fact-check title or URL. This is the strongest demo caveat: do not frame arbitrary novel-headline results as verified truth.

## Commit checkpoint (2026-09-28)

- [x] Committed ~5 weeks of uncommitted work (Phases B-3 → D-5) as `d88b408` — 66 files changed, +3280/−818. Includes the content-classifier serving/training path, RAG verdict-extraction rules + TLS hardening, explicit ML config, opt-in weighted Louvain clustering, bounded temporal benchmark, Dockerfile + Compose demo, canonical vanilla web assets, browser screenshots, and the repo-repair fixes (heavy-import isolation, honest PyG skip guards, heap-snapshot ignore rule).
- [x] Added `!data/processed/temporal_benchmark.json` to `.gitignore` so the C-3 benchmark evidence is actually tracked (it was previously gitignored despite being cited as committed).
- [x] Tagged `phase-d-complete`.
- [x] Verified: `git status` clean; `python -m pytest tests -q` → **337 passed, 0 failed**.

## Content-classifier dataset download (2026-09-29)

- [x] Downloaded and normalized `GonzaloA/fake_news` (HuggingFace, English) into `data/datasets/combined_train.csv` — **40,383 rows** (real 21,724 / fake 18,659) with the `text,label,language,source_dataset` schema from `TEAMMATES.md` Task 1. Label mapping confirmed against the dataset card: `0 = fake`, `1 = real`.
- [x] Verified the CSV loads cleanly through the `train_classifier.py` loader logic (correct header, both labels present, no empty rows).
- [x] Installed `pyarrow` into `.venv311` to read HF parquet-format datasets.
- [!] **Hindi still blocked.** `BharatFakeNewsKosh` (the Hindi source in Task 1) is Kaggle-only and requires Kaggle API credentials, which are not present. No usable Hindi fake-news dataset exists on HuggingFace (the `fake_news_english` dataset is URL-only with no article text). The classifier can train English-only now, or Hindi can be added once Kaggle credentials are supplied.

## Content-classifier training (2026-09-29)

- [x] Trained the content classifier on `data/datasets/combined_train.csv` (English, 40,383 rows) via `models/train_classifier.py` → `models/trained/content_classifier.joblib` (LogisticRegression on `paraphrase-multilingual-MiniLM-L12-v2` embeddings).
- [x] Verified `ContentClassifier.available` is true and sanity scores are correct: English fake `0.97` / real `0.07`. Cross-lingual transfer confirmed — a Hindi fake claim scores `0.99` and a Hindi real claim `0.01` — so the multilingual embedder carries English training to other scripts; full multilingual accuracy still awaits Hindi training data.
- [x] Confirmed `ContentScorer.score()` precedence (RAG → Tier-0 → classifier → heuristic) now exercises the real classifier; the artifact's presence caused no regressions — full suite **337 passed, 0 failed**.
- [!] Remaining: Hindi training data (`BharatFakeNewsKosh`, Kaggle-only) to raise non-English accuracy from "transferred" to "trained".

## Multilingual data investigation (2026-09-29) — reverted to English-only

- [x] Downloaded `BharatFakeNewsKosh` from its GitHub mirror (`DeepakThakur10/Fake-News-Detection`, 26,232 rows, 9 languages) and merged it, then trained a candidate multilingual classifier.
- [x] **Finding: the data is unsuitable for claim classification.** The `Statement` field is the *fact-check title* (e.g. "Fact Check: is X true?"), not the raw claim — and both labels contain verdict words at the same ~55% rate. Diagnostic: the multilingual model scored BharatFakeNewsKosh English `FALSE` mean 0.392 vs `TRUE` mean 0.453 (≈ random), while still classifying clean English articles correctly (0.87 / 0.14).
- [x] **Decision: revert to the English-only classifier** (`GonzaloA/fake_news`, 40,383 rows), which scores clean text correctly and transfers cross-lingually via the multilingual embedder (verified Hindi fake 0.99 / real 0.01). The 25K fact-check-title rows added noise, not signal. Full multilingual *training* awaits a clean claim→label corpus, not fact-check titles.

## Classifier evaluation (2026-09-29)

- [x] Added held-out evaluation to `models/train_classifier.py` — stratified 80/20 split, `classification_report`, and a metrics artifact at `data/processed/content_classifier_metrics.json` (tracked via a `.gitignore` exception).
- [x] Evaluated the English classifier on held-out data: **accuracy 0.940, macro-F1 0.940** (fake F1 0.935 / real F1 0.945).
- [x] Added `tests/test_classifier_training.py` (3 tests) covering dataset loading, label mapping, and validation. Full suite now **340 passed, 0 failed** (was 337).

## CI upgrade (2026-09-29)

- [x] Rewrote `.github/workflows/ci.yml` into three jobs — **lint** (`ruff check`), **test** (Python 3.11 + 3.12 matrix, CPU-only torch to skip the ~2.5 GB CUDA wheel, smoke tests fail-fast, scoped coverage with `--cov-fail-under=60` and Codecov upload), and **docker** (`docker compose config --quiet`). Added `concurrency: cancel-in-progress` and `permissions: contents: read`; removed the stale `Nitin` branch.
- [x] Added a pinned `[tool.ruff]` config (`E4`/`E7`/`E9`/`F`, `E402` ignored for intentional lazy heavy imports) and linted the whole repo clean — fixed 2 string-annotation forward-refs, 1 ambiguous variable, 1 unused variable, 1 stray f-string, and auto-removed 40 unused imports.
- [x] Added `tests/test_ci_workflow.py` (9 structural tests) that pin the CI properties so they cannot silently regress.
- [x] Measured coverage baseline: **59%** over the app packages (3668 statements). Full suite now **349 passed, 0 failed**.

## Test coverage improvement (2026-09-29)

- [x] Added `tests/ml/test_baseline_model.py` (15 tests) covering the baseline's centroid classifier, predictor, mean regressor, window resolution, config/cache loading, and result summarization.
- [x] Added `tests/unit/test_fetcher.py` (9 tests) covering the RSS fetcher's item id, date parsing (RFC 2822 / ISO 8601 / fallback), and `NewsItem` construction (language normalization, content fallback/capping).
- [x] Coverage raised **59% → 62%** (3668 statements, 1386 missing). `sources/twitter_stream.py` and `telegram_monitor.py` remain 0% by design (parked/blocked, not shipped). Full suite now **373 passed, 0 failed**.
- [x] Added `tests/rag/test_backfill.py` (11 tests) covering `strip_html`, `verdict_from_wp_categories`, checkpoint load/save, the WP page fetcher (mock session), and `backfill_source` orchestration (skip-completed, WP upsert+checkpoint, RSS 3-empty-stop). `rag/backfill.py` **23% → 57%**; total coverage **62% → 64%**. Full suite now **384 passed, 0 failed**.

## Repository repair and environment rebuild (2026-09-26)

Started from a repository whose documented state could not be reproduced. Findings and actions:

### Git repository was corrupt

- [x] `git` rejected the repo outright (`fatal: not a git repository`). Cause: `.git/refs/` was **missing entirely**, and `.git/packed-refs` still pointed at `refs/heads/main` and `refs/remotes/origin/main` whose objects no longer existed. The loose object store had also been truncated — only shards `00`–`19` survived (7,519 objects, 8.8 MB), so the reflog commit tips (`d3…`, `85…`, `ce…`) were all unrecoverable locally.
- [x] Repaired non-destructively: recreated `.git/refs/{heads,remotes/origin}`, backed up `packed-refs` to `%TEMP%\packed-refs.bak`, cleared its two stale entries, then `git fetch origin` to repopulate the object store.
- [x] Restored the working branch: `arpan` → `d34ea2f1f63877cc8b46ad0443fc3ccf7667a711`. The reflog's final entry independently named the same SHA, and `origin/arpan` matches it, so **no history was lost**.
- [x] Noted for the team: `origin/main` is `563c4e8f`, ahead of the stale local `main` (`850cd0a7`). `Nitin` is also present on the remote.
- [!] **Uncommitted work confirmed.** `git status` shows 47 modified, 4 deleted, and 20 untracked paths. Everything done since the last commit `d34ea2f` ("frontend redesign done") — Phase B-3, B-4, C-1, C-2, C-3, D-1…D-5, including `Dockerfile`, `docker-compose.yml`, `models/content_classifier.py`, `scripts/benchmark_temporal.py`, and three new test modules — exists only in the working tree. It is one `git checkout` away from being lost.

### Environment could not run the suite

- [x] `.venv311` was missing `fastapi`, `sqlalchemy`, `PyYAML`, `sentence-transformers`, and `qdrant-client`, so `pytest --collect-only` reported **205 tests collected, 10 collection errors** — the documented "332 passed" was not reproducible.
- [x] Installed the CPU-only `torch==2.5.1` from the PyTorch CPU index (mirroring the `Dockerfile` two-step install) plus `fastapi`, `sqlalchemy[asyncio]`, `PyYAML`, `qdrant-client`, `httpx`, `uvicorn[standard]`, `slowapi`, `redis`, `python-dotenv`, `pydantic`, `pytest-cov`, `sentence-transformers`, `scikit-learn`, `alembic` into `.venv311`.

### Heavy-import defect in `rag/` (fixed)

- [x] `rag/ingester.py` and `rag/backfill.py` imported `sentence_transformers` and `qdrant_client` at **module scope**. Both modules also host pure verdict/topic helpers, so those helpers were unimportable without a multi-gigabyte torch install — this alone broke collection of `tests/rag/test_ingestion.py` and `tests/unit/test_source_transport_security.py`, and contradicted PLAN.md §3 rule 4 (*fallback-first*).
- [x] Moved the heavy imports behind a `TYPE_CHECKING` guard plus function-local imports, matching the convention already used in `nlp/multilingual_embedder.py`, `rag/knowledge_base.py`, and `models/content_classifier.py`.
- [x] Retargeted the one test that patched the removed module attribute: `tests/rag/test_ingestion.py` now patches `qdrant_client.http.models.UpdateStatus`.
- [x] Added `tests/unit/test_heavy_import_isolation.py` (3 tests). The guard is AST-based on purpose, so it still holds on a machine where the heavy packages *are* installed. Verified `rag.backfill` / `rag.ingester` import cleanly with both packages absent, and that the EN/HI verdict helpers still return `fake`.
- [x] Validation: `tests/rag` + `tests/unit/test_heavy_import_isolation.py` → **12 passed**; `python -m compileall` over all top-level packages passed.

### Dishonest optional-dependency skip guards (fixed)

- [x] `tests/ml/test_temporal_adapter.py` and `tests/ml/test_tgn_model.py` gated on `HAS_PYG` / `HAS_TORCH`, but each guard only imported the *module* — and `ml/data/temporal_adapter.py` defers its heavy import into `_require_pyg()` at call time. So the guard evaluated `True` with `torch_geometric` absent, and both tests failed with `ImportError: torch and torch_geometric are required for TemporalData` instead of skipping.
- [x] Added an explicit `import torch_geometric.data` to both guards so the skip decision reflects what `build_temporal_data` actually needs.
- [x] Installed `torch-geometric` (already a declared dependency in `requirements.txt`), so the TGN path is now genuinely exercised rather than skipped. Both tests pass in 10.25s.

### Verified suite result

- [x] `python -m pytest tests -q` → **337 passed, 0 failed, 12 warnings** in 70.26s.
- [x] The previously documented "332 passed" figure was stale and has been corrected in `README.MD`, `docs/todos.md`, and `docs/PLAN.md`. For the record, the pre-repair baseline in this environment was **205 collected with 10 collection errors**, so no earlier claim was verifiable here.

### D-3 unblocked: live Compose demo now runs

- [x] The Docker daemon is reachable (`docker version` → server `29.7.2`) and `docker compose config --quiet` passes. The previously recorded "Docker Desktop Linux daemon is not running" blocker was stale.
- [x] `docker compose build` produced `netsentry-demo-app:latest`; `docker compose up -d` brought up all four services, and `docker compose ps` reports every one of them **running and healthy** (the app reached `healthy`, so the 300s first-run budget was sufficient in practice).
- [x] Live HTTP smoke against `http://127.0.0.1:8001`:
  - Static surfaces all `200`: `/`, `/evaluator`, `/monitoring`, `/soon`.
  - All assets `200`: `/assets/js/main.js`, `/assets/js/tailwind-config.js`, `/assets/css/style.css`, `/assets/images/logo-mark.svg`.
  - `GET /v1/health` → `{"status":"ok","api_version":"v1","postgres":"up","redis":"up"}`.
  - `GET /v1/stats` → live figures (35 registered sources, 32 RSS feeds, 14 fact-checker feeds across 6 orgs).
  - `GET /v1/stories/top?n=2` → `200` with seeded demo stories.
  - `POST /v1/check` → `200` for English, English, and Hindi input; `tgnn_score`, `virality_score`, and `cib_detected` are all populated in the live payload.
  - The authed routes require `X-API-Key`; the Compose demo key is `demo-key-2026` (as documented in `docker-compose.yml`).
- [x] Honest demo-quality note: the **seeded** demo path scores well — the three seeded stories (RBI demonetisation, 5G microchip, and the Hindi EVM video) all return `FAKE` at 70% because they have real fact-check matches in the store. What scores poorly is an *arbitrary* single-sentence submission with no source: `"BREAKING: Actor confirmed dead … share now!!!"` returns `UNVERIFIED` at 0.055, and a real Hindi election-rigging claim returns `REAL` at 0.349. That is the expected consequence of the documented B-3 dataset blocker plus `RAG_ENABLED=false`, not a scoring regression. (Historical note: this paragraph records the earlier disabled-RAG state; the Compose demo now sets `RAG_ENABLED=true`.) Demo implication: lead with a claim that exists in the fact-check store, not an invented one, because the most obviously fake *ad-hoc* input is not the one that scores highest.
- [x] **D-3 complete.** Browser screenshots captured with `agent-browser` (0.36.0, headless Chrome 153) and saved to `docs/screenshots/`:
  - `01-public-site.png` — public claim-check page, `SYS_OK`, three seeded `FAKE` stories including the Hindi EVM item, verification-protocol section.
  - `02-evaluator.png` — system diagnostics with **live** figures from `/v1/stats` (6 trust orgs, 35 live sources, 32 feeds ingested), the fusion-weight table (Content 35% / Source Rep 30% / Temporal Dec 20% / Cross-Ref 15%), and `RECENT_EXECUTIONS`.
  - `03-monitoring-dashboard.png` — monitoring dashboard with 8,402 claims scanned in 24h, the three tabs, the `INGEST_VOL` slider, and the `STRICT MODE` toggle.
  - Screenshots confirm the frontend JavaScript is genuinely wired, not just serving static HTML. They also visibly confirm the B-1b honesty contract: the temporal signal is labelled **"Temporal Dec"** with a `WARN` status rather than being presented as a trained TGN output.
- [x] Added `*.heapsnapshot` and the local tool-state directories to `.gitignore` after finding `server.heapsnapshot` (147 MB) and `tui.heapsnapshot` (94 MB) sitting untracked in the repo root — a `git add -A` would have committed 241 MB of Node heap dumps.


## Repository-wide analysis (2026-09-15) — complete

**Progress:** ██████████ 100%

- [x] Read project instructions, current approach, and existing progress records.
- [x] Established review scope: runtime, API, persistence, data/ML, RAG, sources, frontend, tests, dependencies, and documentation.
- [x] Inspected implementation boundaries and production integration paths.
- [x] Ran validation: `python -m compileall -q api actors config core db graph ml models nlp rag scripts sources pipeline.py run.py` passed. `python -m pytest --collect-only -q` collected 311 tests.
- [x] Isolated the full-suite failure: `python -m pytest tests/ -x -q` stopped at 109 passed, 1 failed; `python -m pytest tests/quality/ -q` confirmed 60 passed, 3 failed. The frontend-required assets are absent: `web/assets/js/main.js`, `web/assets/js/tailwind-config.js`, and `web/assets/css/style.css`. All four HTML screens reference these files, and `api/main.py` consequently does not mount `/assets`.
- [x] Recorded material review findings: three research scripts still import deleted `netsentry.*` modules; ML configuration silently falls back because `configs/default.yaml` is absent; documentation still instructs users to run the deleted Streamlit dashboard; live temporal fields are heuristic rather than trained-TGN outputs; no trained content classifier exists; and Docker/reproducible deployment assets are absent. (superseded — current: scripts bootstrap via `scripts/_bootstrap.py`, `config/ml_default.yaml` exists, the content classifier and Docker packaging are shipped.)
- [x] Analysis outcome published to the user. No application code was changed in this review.

## External-ingestion delivery preflight (2026-09-15) — decision pending

- Research completed with `agent-reach` (v1.5.0; current) using official X/Meta material where available.
- **X:** current official pricing is credit-based pay-per-use; endpoint rates, budget, and read caps must be confirmed in the project’s X Developer Console before enabling ingestion. A third-party September 2026 summary reports roughly US$0.005 per public-post read, but this must not be treated as a contractual rate. X is suitable only for configured keyword/account monitoring, subject to a strict application-level budget, quotas, retention policy, and API terms.
- **WhatsApp:** Meta Cloud API is a business-messaging channel, not a public-content monitoring API. It can ingest messages that users voluntarily send to NetSentry’s business number and deliver verdict replies; it cannot lawfully read arbitrary chats, groups, or forwards. Cloud API access requires a Meta developer app, WhatsApp Business Account, registered business number, webhook, and a permanent system-user token with approved permissions. Meta pricing is per delivered business message and varies by template category, recipient country, and volume; incoming messages are free. Current official rate cards must be checked for the target country before launch.
- **Architecture implication:** treat WhatsApp as an opt-in claim-submission/notification channel and X as an optional, budget-capped source connector. Do not promise WhatsApp-wide monitoring or ingest private user data without explicit consent, retention, and deletion policies.
- Confirmed delivery decisions: local Docker Compose is the first demo target; X is a read-only, budget-capped source pilot with a US$50 total ceiling (initial application stop at US$35 pending Console rate verification); WhatsApp is deferred to a future opt-in Business claim-submission channel; AWS deployment is a showcase-only Mumbai deployment for about 10 days with a US$20–30 budget.
- Remaining delivery work: repair stale research CLIs/docs and establish the local Compose demo. External credentials and deployment ownership remain required only when those optional integrations are enabled.

## RSS transport-security hardening (2026-09-15) — complete

- [x] Removed the global `ssl=False` bypass from `sources/fetcher.py`; aiohttp now verifies source TLS certificates by default while retaining the existing per-source error handling.
- [x] Added `tests/unit/test_source_transport_security.py` to prevent insecure connector configuration from returning.
- [x] Validation: focused transport test passed; full suite passed (**321 passed, 13 non-failing external-service compatibility/deprecation warnings**) in 77.28 seconds.

## Local Compose delivery configuration (2026-09-15) — compatible-CPU rebuild in progress

- [x] Added `Dockerfile`, `docker-compose.yml`, and `.dockerignore` for a single-host seeded demo with health-gated Qdrant, PostgreSQL, Redis, and FastAPI services.
- [x] Added `tests/test_docker_delivery.py` and validated `docker compose config --quiet` plus the deployment structural tests (**2 passed**).
- [x] Updated `docs/deployment.md` with the Compose-first runbook, browser routes, secret guidance, and teardown command.
- [!] Container startup/smoke validation is blocked because Docker Compose is installed but Docker Desktop's Linux daemon is not running in this environment. Do not treat this as a proven live container demo until `docker compose up --build` completes and the documented routes are manually smoke-tested.

## Research CLI and runbook repair (2026-09-15) — complete

- [x] Replaced deleted `netsentry.*` imports in `scripts/build_cache.py`, `scripts/run_coordination.py`, and `scripts/train_tgn.py` with their unified `ml.*`/`actors.*` paths.
- [x] Added `config/ml_default.yaml` and pointed baseline/TGN defaults plus `scripts/train_baseline.py` at it, making the early-window experiment configuration explicit.
- [x] Replaced obsolete Streamlit instructions in `run.py`, `docs/deployment.md`, and `docs/TEAMMATES.md` with the API-served `/monitoring` route.
- [x] Added `tests/test_script_entrypoints.py` to prevent legacy-namespace imports, missing ML config, and removed Streamlit run commands from returning.
- [x] Validation: research entrypoint tests passed (**6 passed**); `build_cache.py --help`, the coordination CLI, and compile checks passed; full suite passed (**318 passed, 13 non-failing external-service compatibility/deprecation warnings**) in 141.05 seconds.

## Phase B-3: Content-classifier path (2026-09-23) — code complete, data blocker

- [x] Added `models/content_classifier.py` with lazy artifact loading, probability extraction, and safe failure handling.
- [x] Added `models/train_classifier.py` for CSV → multilingual embeddings → logistic regression → joblib artifact.
- [x] Wired `ContentScorer` precedence as RAG → Tier-0 → classifier → heuristic without changing public contracts.
- [x] Validation: `tests/test_rag.py` → **23 passed**; classifier CLI help and Python compilation passed.
- [!] No `data/datasets/combined_train.csv` or `models/trained/content_classifier.joblib` exists, so no trained model is claimed.

## Phase D: Delivery validation (2026-09-23) — configuration complete, live daemon blocked

- [x] `docker compose config --quiet` passes; app health startup budget is 300s with 5 retries for first-run embedding-model download.
- [x] `tests/test_docker_delivery.py` and `tests/test_pages.py` pass (**6 passed**).
- [x] Canonical `web/` assets and API-served routes are documented as the supported frontend.
- [!] `docker info` cannot connect to the Docker Desktop Linux daemon; no live Compose or screenshot claim is made.
- [x] Local HTTP smoke passed for `/`, `/evaluator`, `/monitoring`, static assets, `/v1/health`, `/v1/stats`, EN/HI `/v1/check`, and `/v1/stories/top`.
- [x] Full verification: `python -m pytest tests/ -q` → **332 passed, 13 warnings**.
- [~] Browser screenshot capture remains unavailable in this environment; continue stale-document cleanup.

## Phase C-3: Bounded temporal benchmark (2026-09-23) — complete

- [x] Fixed TGN autograd failure by replacing the in-place memory assignment with a gradient-safe `index_copy` update.
- [x] Added `scripts/benchmark_temporal.py` with deterministic LOEO, 30-minute, 20-example-per-split, one-epoch CPU settings.
- [x] Generated `data/processed/temporal_benchmark.json` across all 5 LOEO splits.
- [x] Evidence: bounded TGN Macro-F1 `0.180` vs baseline `0.489`; keep the TGN research-only and retain the production heuristic until a full validated run wins.
- [x] Validation: TGN backward regression and script entrypoint tests pass.
- [!] Optional C-4 MuRIL and C-5 weighted SourceScorer are deferred by default; the supported MiniLM path and frozen scoring behavior remain unchanged.

## Phase B-4: Verdict extraction and transport hardening (2026-09-23) — complete

- [x] Added normalized English/Hindi verdict rules, negation handling, ambiguous-item handling, and optional Groq fallback.
- [x] Removed global `ssl=False` bypasses from fact-check ingestion and historical backfill connectors.
- [x] Validation: `tests/rag/test_ingestion.py` → **9 passed**; transport-security tests → **2 passed**.

## Phase C-2: Weighted Louvain coordination clustering (2026-09-23) — complete

- [x] Added `method="louvain"` to `actors/cluster.py`; it builds a weighted NetworkX graph and uses greedy modularity communities.
- [x] Preserved connected components as the default method and retained the existing cluster output contract.
- [x] Added tests for weighted Louvain partitioning and invalid method validation.
- [x] Validation: `tests/ml` → **31 passed, 2 skipped**; actor + coordination tests → **14 passed**; `python -m compileall` passed. Full-suite collection remains blocked by missing unrelated packages in the local `.venv311` (`fastapi`, `sqlalchemy`, `sentence-transformers`, and `PyYAML`).

---

## Frontend asset reconstruction (2026-09-15) — complete

- [x] Recreated the missing canonical asset bundle from the existing HTML/API contracts: `web/assets/js/main.js`, `web/assets/js/tailwind-config.js`, `web/assets/css/style.css`, and `web/assets/images/logo-mark.svg`.
- [x] Replaced broken legacy PNG references on all four pages with the internal SVG mark. The shared JavaScript progressively wires health status, mobile navigation, claim checking, evaluator overrides, monitoring tabs, live stories, stats, error states, and keyboard submission without embedding an API key outside localhost demo mode.
- [x] Added `tests/test_pages.py::TestStaticPages::test_frontend_assets_are_served`; it failed before implementation with a 404 and now validates all four static resources.
- [x] Validation: `node --check web/assets/js/main.js && node --check web/assets/js/tailwind-config.js` passed; page/structure tests passed (**67 passed**); full suite passed (**312 passed, 13 external-service compatibility/deprecation warnings**) in 155.50 seconds.

---

## Extensive Testing & Project Cleanup (2026-08-18)

- **Comprehensive Testing Suite:** Analyzed the entire project and wrote extensive tests covering all components. 
  - Added smoke tests for API endpoints, static pages, and core module imports.
  - Added unit tests for `config`, `nlp`, `deduplicator`, `graph`, `actors`, `db`, and `serializers`.
  - Added quality tests to enforce package structure, imports, and essential file presence.
  - Added blackbox tests for auth enforcement, error format, and CORS.
  - Validation: `python -m pytest tests/ -q` → **311 passed, 0 failed** (up from 133).
- **Project Structure Cleanup:**
  - Removed redundant root files and directories (`configs/`, `deploy/`, `.coverage`, `coverage.xml`).
  - Consolidated documentation: Moved `TEAMMATES.md`, `project.md`, `report_deepseek.md`, and `run.md` into `docs/`.
  - Merged `deploy/schedule.md` into `docs/deployment.md`.
  - Moved HTML exports to `docs/design/` and deleted the empty `design/` folder.
  - Removed duplicate entries and properly grouped `.gitignore`.
- **Updated README:** Rewrote `README.MD` to reflect the new unified repository tree, updated test counts (311 tests), fixed documentation paths, and removed references to legacy React and Streamlit frontends since the app now uses the vanilla HTML/JS frontend served by the API.

---

## Latest: Backend evaluation overrides + final control wiring (2026-08-18)

- Added evaluator what-if overrides to `POST /v1/check` (`api/routes/check.py`):
  - `heuristic=DEFAULT_FUSION|STRICT_SOURCE|TEMPORAL_ONLY` — re-fuse final score from sub-scores (source-dominant or temporal-only views). Honored only when `debug=true`.
  - `threshold=<0..1>` — override `FAKE_THRESHOLD` for label assignment. Honored only when `debug=true`.
  - `strict=true` — request-level mode lowering the FAKE threshold to 0.45 (stricter flagging). Works **with or without** debug so the live monitoring toggle functions.
  - Production path (`debug=false` without strict) is unchanged; overrides never leak into the public payload (only `score_breakdown`, which is debug-gated, shows the override note).
- Wired the last three previously-unwired controls in `web/assets/js/main.js`:
  - Evaluator injection form now sends `heuristic` + `threshold` query params (was passing them but dropping them).
  - Monitoring "Strict Mode" toggle now sends `strict=true` on Deep Scan (was visual-only).
  - Monitoring "Ingest_Vol" slider now drives the `n` param of `/v1/stories/top` for the FLAGGED tab (live reload on change).
- Added `tests/test_api.py::TestCheckDebugOverrides` (8 tests): temporal-only, strict-source fusion, threshold flip, strict lowering, default-fusion passthrough, debug-gating, strict-without-debug, override note in breakdown.
- Validation: `node --check` on `main.js` passes; `python -m pytest tests/ -q` → **133 passed, 0 failed** (was 125).

## Analysis verification + wiring bug fixes (2026-08-18)

- Verified an updated third-party analysis of the repo claim-by-claim against the live tree:
  - **Accurate:** frontend consolidation (`frontend/`+`dashboard/` deleted, unified static `web/`), "Weaverine" design spec (`design.md`), fusion weights 35/20/30/15 (`models/detector.py:7-10`), Tier-0 overrides + source gate (`detector.py:12-17`), weak-language `coverage_warning` (`api/serializers.py`), TGN not wired + "Temporal Dec" UI label (`evaluator.html:265`), missing content classifier (`models/detector.py:95`).
  - **Stale:** claims that main.js was still mockups (wiring already done), that `.coverage` was tracked (already gitignored/untracked), and root `package.json` exists (does not).
  - **Bottom line for the roadmap:** Phase 1 (housekeeping) and Phase 2 (frontend wiring) from that analysis are already satisfied — the remaining real work is Phase 3 (ML/scoring alignment).
- Fixed two latent bugs found during verification:
  - Duplicate `#mobile-nav` block in `web/index.html` (two elements shared the id; only the first was toggled) — removed the redundant block.
  - Duplicate `@app.get("/soon")` route in `api/main.py` (dead code; FastAPI matched the first) — removed the second definition.
- Re-validated after fixes: `tests/test_pages.py` + blackbox → 7 passed; live uvicorn smoke test → `/soon` returns HTTP 200; full suite **125 passed, 0 failed**.

## Deep-analysis report (2026-08-18)

- Produced `report_deepseek.md` — a full deep analysis of the merged codebase with component-by-component breakdown, strengths, issues/risks, and a phased next-steps roadmap.
- Key finding: live `tgnn_score`/`virality_score` come from deterministic heuristics (`ml/temporal/inference.py`), **not** the trained TGN. Decide: wire in the TGN or rename the public field before the viva.
- Key finding: no trained content classifier exists yet — `ContentScorer` still falls back to the caps/exclamation heuristic (Task 2 in TEAMMATES.md).
- Housekeeping flagged: duplicate nested `frontend/frontend/` + `web/web/`, stray root `node_modules/` + `package*.json`, tracked `.coverage`/`coverage.xml`, uncommitted 24-file change-set.

## Frontend button-wiring pass (2026-08-18)

The redesigned `web/` frontend (Static `index.html`/`evaluator.html`/`monitoring.html` served from FastAPI) had ~25 dead buttons/links. Executed a full wiring pass:

- Added placeholder page `web/soon.html` + `GET /soon` route — exact centered copy: "Way too eager for our product ? You will have to wait as it is in active developement !!" — used by buttons with no real backend/page (ARCHIVE, DATA_POLICIES, FEEDBACK, COLLECTIONS, SYSTEM_LOGS).
- Wired real flows: nav links across all 3 pages, mobile nav toggle + FAB focus (index), `LIVE_STATUS`→`/v1/health` + stat cards→`/v1/stats` + `EXECUTE_INJECTION`→`/v1/check?debug=true` + live execution logs (evaluator), sidebar + 3 tabs (FLAGGED→`/v1/stories/top`, OVERVIEW→`/v1/stats`) + `Initiate Deep Scan`→`/v1/check` + Strict-Mode toggle (monitoring).
- Added `tests/test_pages.py` (page routing + placeholder copy) + blackbox `/soon` test.
- Validation: `python -m pytest tests/ -q` → **125 passed, 0 failed** (was 121). `node --check` on `main.js` passes; no `href="#"` remains; HTML balanced.
- **Note:** the whole redesign change-set (deleted `frontend/` + `dashboard/`, new `web/` structure, `api/main.py` FRONTEND_DIST→`web`) is still uncommitted in the working tree — commit before continuing.

---

## 1. Executive summary

The unification of the research ML pipeline (`src/netsentry`) into the production platform is **complete**. All 8 phases of [PLAN.md](PLAN.md) have been executed and validated:

- The live production app path is working in demo mode.
- The API is responding at runtime with ML-scored fields populated.
- The dashboard is rendering successfully.
- The full test suite passes: **119 tests, 0 failures** (superseded — current: 473).
- Legacy code (`src/netsentry/`, root `tests/`, root `configs/`) has been removed.
- All research docs are archived under `docs/`.
- The `post-merge` tag has been applied.

---

## 2. Evidence from validation sessions

The following checks were run and succeeded in the live local environment:

1. **API health check**
   - `GET /v1/health` → returned `status: ok`

2. **Stories endpoint**
   - `GET /v1/stories/top?n=5` → returned scored stories payload

3. **Dashboard smoke check**
   - `streamlit run dashboard/streamlit_app.py` → rendered on `127.0.0.1:8501`

4. **Dependency validation**
   - `plotly`, `streamlit`, `torch`, `fastapi` all import successfully

5. **Full test suite**
   - `python -m pytest tests/ -q` → **119 passed, 12 warnings, 0 failures**

6. **API field verification**
   - `tgnn_score` present and non-None
   - `virality_score` present and non-None
   - `cib_detected` present and non-None

7. **Baseline training**
   - `python scripts/train_baseline.py` → completed and wrote `data/processed/baseline_metrics.json`

---

## 3. Status by plan phase

### Phase 0: Pre-Flight Checks — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P0.1 | Git commit all current work | ✅ |
| P0.2 | Run root tests | ✅ |
| P0.3 | Run capstone tests | ✅ |
| P0.4 | Verify `baseline_metrics.json` exists and is valid JSON | ✅ |
| P0.5 | Verify `pheme_cache.pkl` exists | ✅ |
| P0.6 | Create a `pre-merge` git tag | ✅ |

---

### Phase 1: Dependency Unification — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P1.1 | Audit root `pyproject.toml` deps | ✅ |
| P1.2 | Audit capstone deps | ✅ |
| P1.3 | Create unified requirements | ✅ |
| P1.4 | Install unified deps | ✅ |
| P1.5 | Smoke-test imports | ✅ |
| P1.6 | Re-run tests with new deps | ✅ |

---

### Phase 2: Code Relocation — ✅ Complete

All files relocated from `src/netsentry/` into the unified package structure. All `netsentry.*` imports rewritten. Zero stale references confirmed via grep.

---

### Phase 3: Test Consolidation — ✅ Complete

All root tests ported into the unified `tests/` suite. No `sys.path` hacks remain. Combined pass count: 119.

---

### Phase 4: Scoring Pipeline Integration — ✅ Complete

`TemporalScorer` wired with lazy-load ML model and fallback heuristic. `DetectionResult` fields populated.

---

### Phase 5: Coordination Detection Wiring — ✅ Complete

Coordination pipeline wired into detection flow. `cib_detected` and `actor_cluster_id` fields populated.

---

### Phase 6: Graph Infrastructure Bridge — ✅ Complete

`graph/` package populated with builder and adapters. Graph dict ↔ Node/Edge conversion functional.

---

### Phase 7: Dashboard & UI Updates — ✅ Complete

TGNN score, virality badge, coordination alert, and cluster details are exposed in the Streamlit dashboard. API serializer includes all new fields.

---

### Phase 8: End-to-End Validation — ✅ Complete

| ID | Task | Status |
|-----|------|--------|
| P8.1 | Run all tests | ✅ 119 passed |
| P8.2 | Start server with `--seed-demo` | ✅ |
| P8.3 | `GET /v1/health` | ✅ |
| P8.4 | `GET /v1/stories/top` | ✅ |
| P8.5 | Dashboard renders | ✅ |
| P8.6 | Detection fields non-None | ✅ |
| P8.7 | Baseline training runs | ✅ |
| P8.8a | Docs moved to `docs/` | ✅ |
| P8.8b | `src/netsentry/` deleted | ✅ |
| P8.8c | Root `tests/` deleted | ✅ |
| P8.8d | Root `configs/` deleted | ✅ |
| P8.8e | Root docs kept | ✅ |
| P8.9 | Documentation updated | ✅ |
| P8.10 | Final commit and `post-merge` tag | ✅ |

### Final Cleanup
- [x] Merged nested `.git` histories into a single repository
- [x] Relaxed `.gitignore` to preserve environments and documentation
- [x] Verified full backup of the source code on GitHub (capstone_priv)

---

## 4. Summary

All phases in [PLAN.md](PLAN.md) are complete. The project migration is a success.

### Key metrics
| Metric | Value |
|--------|-------|
| Tests passing | 119/119 |
| API payload fields verified | 3/3 (`tgnn_score`, `virality_score`, `cib_detected`) |
| Baseline training entrypoint | ✅ |
| Legacy code removed | ✅ (`src/netsentry/`, root `tests/`, root `configs/`) |
| Post-merge tag | ✅ Applied |

### Non-blocking follow-ups
- Minor dependency cleanup after the app is live
- Cosmetic UI refinements if not required by the plan

---

## 5. Master Merge Plan: Nitin → Root
The Nitin feature merge (Phase 2) is **complete**:
- **Frontend Migration**: `nitin/frontend/` and `nitin/web/` successfully copied to root and built using Vite.
- **Backend Enhancements**: 22 modified backend files successfully copied, including new stats API (`api/routes/stats.py`) and RAG/Pipeline enhancements.
- **Fact Crescendo Integration**: New Fact Crescendo sources added into `config/sources.py`.
- **Validation**: Full unified test suite passed (120 tests, 0 failures; superseded — current: 473). `/v1/stats` endpoint is live and returning correct metrics.
- **Cleanup**: The legacy `nitin/` directory has been removed to maintain a unified repository structure.

---

## 6. Improvement & Viva-Readiness Plan (PLAN v2) — 2026-08-18

> Source of truth: `docs/PLAN.md` (v2). Task tracker: `docs/todos.md`. Deep analysis: `report_deepseek.md`.

### Overview
The platform is merged and green (120 tests at Phase A; 125 after the frontend wiring pass; superseded — current: 473). PLAN v2 fixes the gaps identified in the deep analysis — heuristic temporal scores, missing content classifier, repo housekeeping — in a disciplined, test-first order.

### Phase progress bar

```
Phase A (Housekeeping)   ██████████  100%
Phase B (Honesty)        ███░░░░░░░  33%   (B-1, B-2 done; B-3 in progress)
Phase C (ML Hardening)   ░░░░░░░░░░  0%
Phase D (Delivery)       ░░░░░░░░░░  0%
```

### Log

- **2026-08-18 (frontend wiring pass)** — Executed the full button-wiring pass on the redesigned `web/` frontend (see "Frontend button-wiring pass" above): every button/link now works or routes to the `/soon` placeholder; all real flows hit `/v1/*` APIs. Added `tests/test_pages.py` + a blackbox `/soon` test. **Suite: 125 passed.** Later fixed two latent bugs (duplicate `#mobile-nav` id, duplicate `/soon` route) found while verifying a third-party analysis. **Still uncommitted** — the whole redesign change-set (`frontend/`+`dashboard/` deletions, new `web/`, `api/main.py` FRONTEND_DIST→`web`, docs) awaits a commit.
- **2026-08-18** — Produced `report_deepseek.md` (full deep analysis) and authored `docs/PLAN.md` v2 (4-phase roadmap, ~22 tasks), rewrote `docs/todos.md` as the active tracker, and created this section.
- **2026-08-18 (Phase A committed)** — Executed and committed Phase A. Findings & actions:
  - A-1 ✅ Deleted duplicate nested dirs `frontend/frontend/` and `web/web/` via `git rm -r` (byte-identity verified vs parents; only `frontend/frontend/package-lock.json` differed, regeneratable).
  - A-2 ✅ Removed root `node_modules/` (animejs only, unused — no references anywhere), root `package.json`, `package-lock.json` via `git rm -r`; added `node_modules/` to root `.gitignore`.
  - A-3 ✅ Already satisfied — `.coverage`/`.coverage.*`/`coverage.xml` already gitignored (lines 23-27, 76-77) and untracked.
  - A-4 ✅ Already satisfied — the Nitin merge change-set is already committed (`merge done`, `Resolve merge conflicts`, CI fixes in `git log`). No action needed.
  - A-5 ✅ Already satisfied — single canonical `TEAMMATES.md` at root, tracked; no `docs/TEAMMATES.md` references remain.
  - A-6 ✅ Already satisfied — README line 195 references `.github/copilot-instructions.md` (file exists).
  - Validation: `python -m pytest tests/ -q` → **120 passed, 0 failed** after deletions.
  - **Commit:** Phase A committed as `cleanup: remove duplicate frontends and stray npm files` (`0be4f10`), including the deletions, `.gitignore` change, `docs/PLAN.md`/`docs/progress.md`/`docs/todos.md` updates, and `design.md`. Working tree clean after commit.
  - **Next:** Phase B-1 (TGN decision gate) — done below.
- **2026-08-18 (design.md)** — Created `design.md` (418 lines, 14 sections) as the single source of truth for a Stitch MCP / reference-image redesign of all frontend surfaces. Contents: product/brand overview, design read + dials, full page/route inventory (public `/`, evaluator `/evaluator`, Streamlit dashboard, REST API), complete screen-by-screen specs for all three surfaces, shared component specs (verdict badge/card, story card, DebugBlock, buttons, tables), the full API data contract (every field of `/v1/health`, `/v1/stats`, `/v1/check`, `/v1/stories/*`, PublicVerdict, score_breakdown), verdict-label semantics, loading/empty/error/analyzing states, a recommended premium design-token system, layout/responsive/motion rules, banned anti-patterns, and a reference-image application protocol. Committed with Phase A (`0be4f10`).
- **2026-08-18 (Phase B-1 + B-2)** — **B-1 decision: B-1b (rename label).** Rationale: no trained TGN exists (`models/trained/` absent, no `data/processed/tgn_metrics.json`); wiring the model would risk an unvalidated training run near the viva. Renaming is low-risk and honest. Executed B-2:
  - `dashboard/streamlit_app.py` — "TGNN Score"/"TGNN" metric labels → "Temporal Risk" (2 places: Tab 1 result row, Tab 2 story row).
  - `api/serializers.py` — docstring now documents the B-1b honesty contract (fields are deterministic heuristic signals, consumers should label "Temporal Risk").
  - `README.MD` — Known Limitations updated: dashboard labels the signal "Temporal Risk".
  - `design.md` — data-contract + dashboard specs updated to "Temporal Risk".
  - `tests/ml/test_phase_signals.py` — added `test_temporal_inference_is_deterministic_heuristic` (determinism + `temporal_score == tgnn_score` alias).
  - **Validation:** full suite now **125 passed, 0 failed** (validated during the later frontend wiring pass).
  - **Next:** Phase B-3 (content classifier).

### Phase A status
| ID | Task | Status |
|----|------|--------|
| A-1 | Remove duplicate nested dirs | ✅ done |
| A-2 | Remove stray root npm artifacts | ✅ done |
| A-3 | Gitignore coverage artifacts | ✅ already satisfied |
| A-4 | Commit the Nitin merge change-set | ✅ already committed |
| A-5 | Reconcile TEAMMATES.md | ✅ already satisfied |
| A-6 | README copilot-instructions reference | ✅ already satisfied |

### Phase B status
| ID | Task | Status |
|----|------|--------|
| B-1 | TGN decision gate — chose B-1b (rename label) | ✅ done |
| B-2 | Implement chosen temporal-score path (labels + docs + test) | ✅ done |
| B-3 | Content classifier + wiring | ⬜ |
| B-4 | RAG verdict extraction improvement | ⬜ |

### Phase C status
| ID | Task | Status |
|----|------|--------|
| C-1 | Explicit ML config | ⬜ |
| C-2 | Louvain clustering option | ⬜ |
| C-3 | Temporal benchmark script + evidence | ⬜ |
| C-4 | (optional) MuRIL embedding path | ⬜ |
| C-5 | (optional, approval needed) weighted SourceScorer | ⬜ |

### Phase D status
| ID | Task | Status |
|----|------|--------|
| D-1 | Dockerize stack | ⬜ |
| D-2 | Verify canonical vanilla web assets | ✅ |
| D-3 | Full demo smoke test + screenshots | ⬜ |
| D-4 | Update deployment + demo docs | ⬜ |
| D-5 | Final doc consistency sweep | ⬜ |

### Known blockers
- None yet. B-3 depends on a labelled dataset (`data/datasets/combined_train.csv`) per `TEAMMATES.md` Task 1 — start collection early to avoid a Phase B stall.

## 2026-10-15 showcase-prep rebuild (arpan)
- Graphify rebuild: 148 files, merged graph 1159 nodes / 2355 edges / 59 communities in graphify-out/.
- Drift sweep: ~20 doc-vs-code mismatches fixed across PLAN/todos/GUIDE/run/report/progress/deployment/.env.example.
- Hardening: streamlit+plotly removed, CORS dropped :8501, ruff pinned 0.17.0, coverage gate value asserted (60), pytest.ini addopts mirrors CI. Newschecker Tier-0/ingester alignment verified 2026-10-16 (14=14 keys both directions).
- Suite: 384 passed, coverage 64.46 pct (gate 60). Stack recreated RAG_ENABLED=true, /v1/health healthy. /v1/check live smoke PASSED 2026-10-15 ~14:38 UTC after compose down/up picked up current API_MASTER_KEY: HTTP 200, well-formed verdict (label UNVERIFIED, conf 0.081 on generic claim — no Tier-0 hit, correct fallback).
- CI hardened: docker job builds real image, lint gates test+docker, coverage term-missing, 2 new workflow self-tests.
- NOTE (Windows flake): full-suite single-process run intermittently dies native 0xC0000409 post-test_api region, no Python traceback; halves pass standalone 321+65=386/386. Cross-test native-state issue (torch/tokenizers), pre-existing. Gate enforced in CI (Linux); pytest.ini addopts intentionally absent.
- CI red 2026-10-15 16:00 UTC (3.11+3.12): unpinned transformers floated to 5.18+, which calls torch.accelerator at import — absent in torch 2.5.1. Fixed 8f05691 (transformers==5.17.0, st==6.1.0, tokenizers==0.23.2, hub==1.33.0 + pin regression test); CI green 16:05 UTC.
- Committed as `eade950` on `arpan` (27 paths; graphify-out/cache/ gitignored).
- Scale-up 2026-10-15: seeds 8→50 (25 fake/15 real/10 unlabeled, 9 langs), Newschecker en/hi → Tier-0 (12→14). PHEME weak-supervision retrain (46,185 rows) reached macro-F1 0.8941 vs 0.940 baseline → REJECTED, 0.940 model restored from backup; PHEME CSVs kept for future work. PLAN exit boxes ticked for verified items.

## §O Defect fixes + app/UX hardening (2026-10-17, arpan)
- Two field-reported defects root-caused and fixed, with tests written first (red loop 6 failed / 66 passed → green 72 passed).
  - **Marathi misdetected as Hindi.** `nlp/language_detector.py` returned `"hi"` for ANY Devanagari text and did so *before* the `lang` hint was consulted, so an explicit `lang="mr"` was discarded and hint-less Marathi was mislabelled. Fix: Devanagari is now resolved as Marathi-only evidence → explicit `hi`/`mr` hint → Hindi default. Marathi evidence is matched as WHOLE DEVANAGARI TOKENS (`_DEVANAGARI_TOKEN_RE`) rather than substrings, because Hindi-only `की` legitimately occurs inside the Marathi word `चुकीची`; `ळ` (U+0933) is decisive, one sole Marathi marker needs <2 competing Hindi-only tokens, `कर`/`हो` were dropped from the Hindi set (valid in both languages).
  - **Missing Tamil coverage warning.** `_COVERAGE_WARNINGS` only had `weak`/`none`, so `partial` languages (ta/te/bn/gu) surfaced no honesty note. Added a `partial` message; no confidence change (partial keeps its 0.90 multiplier). ta/gu/bn/te were NOT reclassified.
  - **Follow-on `ta` mislabelling (found by the unseen set).** Telugu/Bengali/Punjabi submissions were returned as `language="ta"`. Local `annotate_language` was correct; the leak was downstream — `StoryCluster.representative` picks the highest-credibility *anchor*, possibly a different language, whose `language` then beat the submitted one in the serializer. `to_public`/`to_public_dict` now take explicit `language`/`coverage` (submitted values win) and `api/routes/stories.py` no longer passes its Redis cache-key `lang` through as a display language.
- Frontend correctness + accessibility + consistency pass across `web/` (13 files, +280/−103), scoped to keep the existing visual identity. Highlights: fusion-weight key map corrected (`source_credibility`/`cross_source_disagreement`); dead static stats (`#claims-scanned=50`, `14/33/30`, fabricated recent-story cards, `LIVE FEED ACTIVE`) replaced with real wiring or `—`; `fmtNum` guard kills `NaN`/fake `0.00`; `Intl.DateTimeFormat` timestamps; tabs got `role=tablist`/`aria-selected` + hash deep-linking; `:focus-visible` outline restored (removed `focus:outline-none`); labels/`aria-label`s/`aria-live` added; preconnects + `theme-color`.
  - **Theme-premise correction.** The audit assumed index/evaluator/soon were "dark"; `assets/js/tailwind-config.js` in fact defines a single light palette with no `darkMode` and zero `dark:` utilities, so the `class` attribute was inert. All four pages now carry `class="light"` and the added `html.dark { color-scheme: dark; }` rule was deleted (it would have made native controls dark on a light page). Appearance is unchanged; markup is consistent. A genuine dark theme is separate design work, not done here.
- Verification (no merge):
  - Second **unseen** 28-check set (`ns_testset2.py`, never used before) live against the rebuilt container → **28/28 passed**; both defects confirmed gone (hint-less Marathi → `mr`; te/bn/pa → their own language). `probe_lang.py` local-vs-API now agrees on all 7 samples (mr/ta/te/gu/bn/pa/hi). Three harness bugs (not app bugs) found and fixed during triage: `_req` always attached a key so "keyless" could never 401; a raised threshold makes FAKE *harder*, so U15 needed a low threshold; the virality payload needed an ISO-8601 **string** `timestamp` + `user_id`. Bug found: `fact_check_source` resolves to `Factly` for ta/te/bn/gu/pa/mr (only hi gets `Newschecker Hindi`) — the KB is thin outside en/hi; noted, out of scope.
  - Split-half suite (three-way to dodge the Windows full-suite native crash): 239 + 156 + 20 = **415 passed, 0 failed**; combined coverage **65.04%** (gate 60). `uvx ruff@0.17.0 check .` → `All checks passed!`.
  - Live stack: `docker cp` of the 4 changed Python files + `web/.` into `netsentry-demo-app-1`, restart, healthy in ~40 s (no bind mounts → code is baked into the image).
- Blocked (external, unchanged): paid X bearer token, X/AWS budget, Meta WABA approval (1–3 wks), a clean Indic corpus (weeks), user-side Groq key rotation. ~~`arpan` remains a strict superset of `origin/main` (merge-base `d34ea2f`, fast-forward, zero conflicts)~~ **Corrected 2026-10-17 (§Q):** that claim was wrong — `origin/main` had moved on (`563c4e8`), the branches had diverged, and a fast-forward was impossible. A real merge was required and has since been performed; see §Q below.

## §P Pre-merge analysis + CI/CD hardening (2026-10-17, arpan)
- **Analysis first, as instructed.** The §O delta (`3bed91a...HEAD`, 16 files, +411/−112) was reviewed on two independent axes by two parallel sub-agents (`code-review`): Standards (repo docs + the Fowler smell baseline) and Spec (§O as the spec). They deliberately do not rerank each other.
  - **Standards found one real bug that §O-3 had left behind.** `_DEVANAGARI_TOKEN_RE = [\u0900-\u097F]+` also matched U+0964 `।` and U+0965 `॥`, which live *inside* the Devanagari block, so a sentence-final `आहे।` became the single token `आहे।`, matched no Marathi marker, and fell back to `hi` — the original defect, alive again for any text using a real danda. Reproduced both ways (ASCII `.` → `mr`, danda → `hi`); fixed by excluding U+0964/U+0965 from the class; regression test added (`test_marathi_single_marker_with_real_danda_still_detected`).
  - **Standards also falsified a suspected bug:** `updateHealthStatus` cannot overwrite `/soon`'s `IN_DEV` placeholder because `soon.html` never loads `main.js`. No code change; the invariant is now enforced by a test instead.
  - **Spec found 11 items**, of which four were real and are fixed: the `#mon-lang` option `value="es"` (Spanish has no entry in `LANG_COVERAGE_MAP`, so the UI implied support while silently applying the `none` coverage penalty — the list is now the eight graded languages), `focus:ring-0` on `#mon-lang` and `focus:outline-none` on `#mon-input` (both survived §O-7, contradicting its "focus rings restored" claim — deleted, so the global `:focus-visible` outline applies), and the `STORIES_TRACKED` caption (the number is the current `/v1/stories/top?n=` view size, not a lifetime total → `STORIES_IN_VIEW`). One was falsified (`#claims-scanned` *is* populated on load, via `void loadFlaggedStories()`). The rest were documentation/traceability gaps about the §O-1b/§O-4 wording, recorded here rather than "fixed" in code.
- **App-specific frontend contract tests.** New `tests/test_frontend_static.py` (36 tests) — no server, no JS engine: asset references must resolve on disk, ids unique per page, every `label[for]` has a target, icon-only buttons carry `aria-label`, all 37 ids `main.js` queries exist, pages opt into the light palette with no `dark:` utilities while `tailwind-config.js` defines no `darkMode`, no page suppresses the focus ring, every `#mon-lang` option is a graded language, `/soon` stays a standalone placeholder. It would have caught all three UI fixes above.
- **The unseen QA harnesses are now in the repo** (`scripts/qa/ns_testset2.py`, `scripts/qa/probe_lang.py`) so the §O "28/28" claim is reproducible rather than living in `%TEMP%`; both are documented as needing a live stack and are deliberately outside CI. `probe_lang.py` no longer hardcodes an absolute path.
- **Lint gate widened.** Ruff select is now `E4/E7/E9/F/W/B/C4/RET/SIM/S/RUF100` (was `E4/E7/E9/F`), with a documented ignore list. 57 findings were autofixed (13 `B905` — `strict=False` kept everywhere except `ml/eval/metrics.py`, where all 7 became `strict=True` because a length mismatch there is unambiguously a bug) and 30 were hand-fixed (9 `B904` exception chaining across `check.py`/`stories.py`/`virality.py`/`run_supervised.py`; `S110`/`SIM105` silent `except: pass` replaced with `contextlib.suppress` or an explicit `logger.debug`; `SIM115` bare `open()` wrapped in `mt_batch.py`/`mt_probe.py`). `uvx ruff@0.17.0 check .` → `All checks passed!`.
- **CI rebuilt, before committing, as six gated jobs** in `.github/workflows/ci.yml` — all gating on `lint`, cheapest-first: `lint` (ruff) → `syntax` (`compileall` over a single `APP_SOURCES` list) · `security` (bandit 1.8.6 on a 3.11 interpreter, medium severity and above, with the three reviewed-benign rules skipped *and* commented) · `frontend` (`node --check` on both browser scripts + the new contract tests, installing only pytest) · `test` (3.11/3.12, smoke then the full suite with the 60% coverage gate, `--cov-report=xml`, codecov, and now `--strict-markers`) · `docker` (build, `compose config`, then the image must `compileall` its own baked source and prove all seven frontend assets exist). `tests/test_ci_workflow.py` grew 9 tests locking the new jobs in, including one that fails if an `APP_SOURCES` entry stops existing — so a renamed module cannot silently escape the syntax, security and docker gates.
  - Bandit baseline for the record: 11 findings before the sweep, all reviewed benign (`B301`/`B403` = pickle on model artefacts this repo trains itself; `B104` = the container's required `0.0.0.0` bind). After the sweep only two Low `B101` asserts remain, which is why the gate is pinned at medium severity.
- **Doc precision:** `README.MD` "weak-language honesty" now names Tamil, Telugu, Bengali, Marathi, Gujarati and Punjabi (it previously named only four), and the §O-2 count of "8 regression tests" is corrected to 15.
- Verification: `uvx ruff@0.17.0 check .` clean; three-way split suite **461 passed, 0 failed** (276 + 165 + 20), combined coverage **65.16%** (3892 stmts / 1356 missed) against the 60% gate; focused `tests/test_ci_workflow.py tests/test_frontend_static.py tests/quality` → 120 passed.
- **Parked by explicit user instruction:** dark mode. `tailwind-config.js` still defines one light palette and no `darkMode`; a genuine dark theme is separate design work.


## §Q Branch integration: merging `origin/main` into `arpan` (2026-10-17, arpan)
- **The premise had to be corrected first.** Every earlier round recorded `arpan` as a superset of `origin/main` with a fast-forward merge waiting for an owner decision. That was stale: `origin/main` had advanced to `563c4e8`, `git merge-base --is-ancestor` failed in *both* directions, and the branches had actually diverged — 30 commits on `arpan` (the whole NetSentry build-out) against 6 on `main` (PRs #1–#3 from Nitin, a Nitin→main sync, and two commits from a second author). A real merge was required, so the round started with recon instead of a merge.
- **Method.** Best-fit skills were selected for the job rather than the GSD suite (this repo's doc convention, `docs/AGENTS.md`, is `todos.md`/`progress.md`/`PLAN.md`, not `.planning/`): `git-advanced-workflows` for the merge discipline (backup branch before risky operations, never rebase pushed/shared history, only ever add to `arpan`) and `graphify`, which the user named — a knowledge graph of this repo already sits in `graphify-out/graph.json`.
- **Conflict pre-flight, before anything was written.** `git merge-tree --write-tree --name-only origin/arpan origin/main` returned exit 0, so git could merge the trees without a textual conflict. That is not the same as a correct merge, so the three files that *both* sides touched were reviewed line by line rather than trusted: `config/sources.py` (main annotated dead feeds and fixed one RSS URL; arpan dropped an unused import and added the two Newschecker sources — disjoint, both kept), `rag/backfill.py` (main raised `max_rss_pages` 50 → 2000 and added seen-ID pagination guards; arpan moved the heavy `sentence_transformers`/`qdrant_client` imports behind `TYPE_CHECKING` — both kept), and `docs/deployment.md` (one row from main, a demo rewrite from arpan — both kept). Main's whole delta is four files and +298/−13; arpan's is 131 files and +48516/−1287.
- **The merge, and how completeness was proven.** `backup/arpan-pre-merge` was created at `962f7df` before the merge; the merge itself is `805d71c` (ort strategy). Two diffs prove neither side lost anything: `origin/arpan..HEAD` equals exactly main's four-file delta, and `origin/main..HEAD` equals exactly arpan's 131-file footprint.
  - A subtlety worth recording: main's four `logo-*-dark/light.png` assets appear as "files only on main", but they are *deletions* on arpan — the redesign replaced them with `assets/images/logo-mark.svg`. The merge correctly honours arpan's deletion, and every merged page references only the surviving asset, so no dangling image reference was introduced.
- **Two adaptations the merge demanded, and both were found by the gates rather than by luck.**
  - Main's new `rag/general_ingester.py` had never been linted against the widened ruff select added in §P, so it arrived with three findings (`F401` unused `typing.Optional`, `B905` `zip()` without `strict=`, `RET505` else-after-return). Fixed with the §P posture — `strict=False` — so production truncation semantics are unchanged.
  - More interesting: the existing `tests/rag/test_backfill.py` fed main's brand-new pagination guard a bare `object()`, while production `fetch_wp_page` always returns a `FactCheckItem`, so `all(it.id in seen_ids …)` raised `AttributeError`. That is a stale test double, not a production bug. The double was made realistic **and a new test now locks the guard itself** (a page composed entirely of already-seen ids must stop the WP walk) — main shipped that guard untested, and it is tested on `arpan` from now on.
- Verification on the merge result: `uvx ruff@0.17.0 check .` → `All checks passed!`; `pytest tests/rag -q` → 21 passed (20 before, +1 from the new guard test); the documented three-way split with the CI coverage flags → **463 passed, 0 failed** (276 + 166 + 21) at **62.84%** combined coverage (4029 stmts / 1497 missed) against the 60% gate.
- Committed as `805d71c` (the merge) and `ba1c420` (the two adaptations) and pushed `962f7df..ba1c420`. Landing this on `main` follows the repo's own precedent — a pull request, not a direct push.
- **Landed.** PR #4 (`arpan` → `main`) run 39021222500 was green on all seven jobs and was merged at 2026-10-17T09:29:44Z as `5cedb79`. Run 39021338376 on `main` is green on the same seven jobs, so the integrated trunk is verified. Local `arpan` was fast-forwarded to the merge, so `arpan` and `main` now agree; `backup/arpan-pre-merge` (`962f7df`) is retained as the pre-merge safety ref.
- With that, the earlier recorded claim that `arpan` was waiting on a fast-forward is fully retired: both branches are integrated and identical.

## §R Independent adversarial compliance audit (2026-10-17, arpan)

- **The task, and the posture taken.** The stack was audited as a harsh external reviewer hunting defects, not as a QA pass looking for confirmations: the deliverable had to be a single evidence file the compliance team could verify line by line. Everything below was reproduced against the live rebuilt artifact at `http://localhost:8001`, and the complete record — provenance, the 232-case ledger with verbatim inputs, per-layer results, raw request/response bodies, the findings register, a documentation-drift register and a sign-off checklist — is `output_merged.md` in the repo root, with `om_repro.py` as a one-command reproduction of the headline findings.
- **Provenance came first, and it immediately paid off.** The running container was *not* the code under audit: it had been built before the merge, `rag/general_ingester.py` was absent from the image entirely, and `nlp/language_detector.py` hashed `b6d90a60be934a43` against HEAD's `4a8a3ec28b8b837b` — yet `GET /v1/health` still answered `{"status":"ok","postgres":"up","redis":"up"}`. The artifact was rebuilt from `7208904` (`docker compose build app` — pip layer cached, only the `COPY . ./` layer invalidated, 25.3 s — then `docker compose up -d app`, container image `sha256:0bbc2821...`, healthy after 241 s) and provenance was then proved by hashing seven in-container files against the working tree: **7/7 matched HEAD**. This is recorded as finding H-8, because a system that says `healthy` while serving pre-merge code cannot be trusted to self-report its revision.
- **The test set was authored fresh, and deliberately was not the repo's demo data.** 8 languages (en, hi, mr, ta, te, bn, gu, pa) x 8 contemporary Indian misinformation archetypes x 2 transport variants (natural, and correct-hint-plus-url) = 128 corpus cases, plus 10 language-hint-precedence cases, 41 adversarial inputs (SQL injection, XSS, prompt injection, NUL byte, control characters, zero-width, RTL override, emoji-only, a 5000-character token, homoglyphs, `javascript:`/`data:`/`file:` URLs), 40 contract/auth/header cases and 14 consistency/state cases — **232 cases**, seed `20261017`. The harness, digester and three targeted analysis scripts (`audit_run.py`, `analyze.py`, `detail.py`, `detail2.py`, `detail3.py`, `inject_test.py`) are retained and re-runnable.
- **The headline defect is that the verdict layer does not require understanding the input.** `"a"` repeated 5,000 times, a twelve-emoji string, a 300-fold repetition of the Hindi particle `है`, and a NUL-byte-laced string were each labelled **FAKE at confidence exactly 0.7**, each citing the *same unrelated Telugu fact-check* and telling the reader that a "closely matching fact-check" had been published. 64 of the 128 corpus claims were labelled FAKE — ta 16, te 16, pa 16, bn 14, gu 2, and **none** in en/hi/mr — all at the same constant 0.7, while the ingestion path emits FAKE at 0.85 for the same verdict class. Confidence is therefore neither calibrated nor internally consistent, and the citation shown to the user can be for a claim that is not theirs (Gujarati claims answered with Hindi titles, Bengali claims with a Telugu title, and the same "2000 rupee note" article cited for a 500-rupee-note claim).
- **The caller controls the metadata that the honesty story depends on.** Because `check.py` always supplies a `lang` hint, `lang=qq` is echoed back verbatim as the verdict language, English text sent with `lang=ta` is reported as Tamil with a Tamil low-coverage disclaimer, and a wrong `lang=mr` overrides correct Devanagari-Hindi detection. Separately, ordinary English sentences containing the words *the*, *to* and *main* are silently classified `hi-Latn`, because the Hinglish marker set contains those very English words — so the most common input for an English-speaking Indian user is misattributed to Hindi without any warning.
- **Content injection onto the public dashboard was proven end to end, not merely suspected.** A claim containing `AUDIT-FEED-INJECTION-MARKER` was accepted and is then served by `GET /v1/stories/top?n=100` (95 rows). It surfaced only in the long tail because the feed "ranked by fake score" (`api/routes/stories.py:35`) — which is precisely why this is rated HIGH rather than MEDIUM: any ta/te/pa text scores FAKE 0.7, so an attacker can trivially craft a submission that lands on the *first* page of a public government dashboard. The top five items served during the audit were uniformly `FAKE / 0.7` across four languages. Only client-side HTML escaping in `main.js` stands between that text and script execution.
- **Several boundary and abuse controls are simply absent.** Rate limiting never engaged — 45 rapid sequential submissions and 24 concurrent requests all returned HTTP 200 with zero 429s — even though each request can invoke the LLM adjudicator. `GET /v1/stats` answers with no credential at all and publishes `thresholds {fake: 0.6, real: 0.35}`, all four fusion weights and the raw internal config keys `factcrescendo`/`newschecker` (the display-name map only covers four of six organisations), handing an anonymous caller the exact decision boundary. `/docs` and `/openapi.json` are public. The application shell carries no CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy or HSTS. All four pages lack a viewport meta tag and load the Tailwind Play CDN, which Tailwind documents as not for production.
- **Two operational defects sit under the product defects.** A NUL-byte submission returned HTTP 200 to the client while the Postgres write failed (`(sqlalchemy.dialects.postgresql.asyncpg.Error) invalid byte sequence for encoding "UTF8": 0x00 ... in-memory only`, four occurrences) — the user is told the record was stored when it was not. And `GET /v1/virality/benchmark` returns the developer's own filesystem path, `C:\Users\arpan.ARPAN\Desktop\projects\netsentry\data\processed\pheme_cache.pkl`, to any authenticated caller.
- **What held up, stated plainly, because an audit that reports only faults is not an audit.** Language detection was **128/128 correct** across the eight languages, and the coverage-honesty warning was correct in every single case — that is a genuine, non-trivial strength. Validation bounds are exact (text 10-5000 with 9 rejected and 10 accepted, url <= 2000, lang <= 8, n 1-100, threshold 0-1, heuristic enum); unknown body fields are ignored, so there is no mass assignment; auth fails *closed* when the store is down; CORS is not wildcarded (a preflight from `https://evil.example` is rejected with 400); path traversal is blocked; and across all 232 cases there were **zero unhandled 5xx responses and zero stack traces**, with no crash on NUL, control, zero-width, RTL, bidi, emoji or homoglyph input. Prompt injection did not fool the adjudicator, and every one of the 27 observed evidence URLs was `https://`.
- **The deliverable and the numbers behind it.** `output_merged.md` records **31 findings — CRITICAL 1, HIGH 8, MEDIUM 14, LOW 8** — each with evidence, a reproduction, impact and a recommendation, plus a prioritised remediation plan (P0 before any further demonstration, P1 before any hosted deployment, P2 hardening), a documentation-drift register of 11 items (including the README/GUIDE "400 passed" against the actual **463**, the missing `unit/` and `quality/` test directories, the omitted `/v1/virality`, `/soon` and shipped files, the unused cu121/torch-scatter advice, and the live knowledge-base count of **22,978** against the documented 22,962), and a 20-point sign-off checklist. Two findings dominate the remediation plan: nothing in the verdict path forces the system to understand its input, and nothing keeps the client's hardcoded `demo-key-2026` in step with the server's `API_MASTER_KEY` (here `demo_self@2026`, with `api_keys` holding 0 rows), which is why the shipped dashboard cannot authenticate out of the box.
- **A limitation declared rather than papered over.** No browser-based (pixel/DOM) verification took place, and the report says so in section 2.4 instead of implying otherwise. `agent-browser open` hangs on this Windows host even for `about:blank` — after a successful 197 MB Chrome install — so the fault is in the host's browser launch/CDP layer, not in NetSentry. The user journeys were therefore verified through the 232-case API harness (the dashboard is a thin client over `/v1/check`, `/v1/stories/top`, `/v1/stats` and `/v1/virality*`), a line-level reading of `main.js`, and static inspection of all four HTML pages; findings that would normally be browser-verified are marked `[not browser-verified]`, and checklist item 20 tracks an independent UI pass as still outstanding.
- **One environmental blocker, reported rather than worked around.** Reading the repository `.env` was **BLOCKED** by the CC Safety Net rule `secret.basename.env`, so the audit proceeded from the container's effective `API_MASTER_KEY` and the key-mismatch finding was derived from the container environment, the empty `api_keys` table and the application's own 401 log lines. No attempt was made to circumvent the block. (For the record, `.env` is not tracked by git; only `.env.example` is.)
- **Still open.** Task 1 — applying the README/GUIDE documentation corrections to the six original drifts — is reported but not yet applied, pending the user's go-ahead; the drift register in section 7 of `output_merged.md` (D-1 through D-11) supersedes that earlier list, and the four items that must *not* be "corrected" (the 9-language list, the temporal-heuristic note, the content-classifier note, and the weak-language `coverage_warning` bullet) were re-verified as still accurate.
- **Closed (resolved in §S below).** Task 1 was applied as commit `f514e9c` (README/GUIDE drift corrections D-1..D-11), and the P0 defects raised by the later dev-team peer review are addressed in §S.

## §S Peer-review response: P0 fixes (NEW-1/C-1/NEW-2/M-5) (2026-10-17, arpan)

- **Context.** An independent dev-team audit brief re-reviewed `output_merged.md`, re-rated several findings and raised new ones. This iteration addresses the brief's **P0** set, with the user's explicit go-ahead; the remaining P1/P2 items stay tracked as backlog (`§S-6` in `docs/todos.md`). Scope was deliberately limited to P0 so each change could be proven rather than asserted.
- **NEW-1 (CRITICAL) — confirmed, root-caused, fixed.** `/v1/check` was returning another caller's record. `pipeline._find_matching_cluster` reuses an already-scored cluster when a submission's embedding falls within `CHECK_MATCH_SIMILARITY_THRESHOLD = 0.70`; `process_item` then adopts that cluster's `cluster_id` and prepends its stored items; and `StoryCluster.representative` is the *highest-credibility* item, so with every user submission at credibility 0.30 the `max` returns the stored anchor. `to_public` finally serialised `id=result.cluster_id` / `headline=result.headline`. Proven live: `sha256("check:" + "A"*20 + "\x00" + "B"*20)[:16]` reproduced the exact id (`f7a51e2628bcf8c7`) that five *other* submissions received, and a natural Hindi sentence came back carrying the preceding English caller's id and headline while `language` read `hi`. Fix: `/v1/check` now returns the caller's own id (`sha256("check:" + text)[:16]`) and own headline, and exposes the reused cluster separately as `cluster_id`; the editorial feed keeps cluster identity by design.
- **C-1 / M-5 (CRITICAL) — input-validity gate.** `api/routes/check.py` now rejects unverifiable input at the edge with `HTTP 422 {"detail": "INSUFFICIENT_INPUT: ..."}` — non-whitespace control characters, fewer than three distinct letters, or ≥5 tokens with a unique-token ratio below 0.2. One change removes the FAKE verdicts on degenerate input, their unrelated fact-check citations, and the silent NUL-byte persistence failure.
- **NEW-2 (HIGH) — source contamination removed.** `models/detector.py` gained `_unique_source_items()`, applied in both `SourceScorer.score` and `CrossSourceScorer.score`, and `api/serializers.py` now de-duplicates `sources` by `(name, tier)` and caps the list at 10 entries. Re-submitting the same claim is now idempotent (the observed 0.092 → 0.093 drift is gone) while a single submission scores exactly as before.
- **H-3 — re-tested and dismissed.** The original "rate limiting never engaged" finding was an invalid test: it authenticated with the exempt 10,000/min master key. With a temporary `rate_limit_per_minute = 5` key, 12 rapid requests returned `{200: 5, 429: 7}` in 0.9 s with `Retry-After: 60`; the temporary `api_keys` row was deleted afterwards. `GUIDE.md` was corrected, replacing the "no 429 is reachable" sentence with the verified behaviour.
- **Evidence.** Four new test classes: NEW-1 submitted identity (`tests/test_api.py` + `tests/unit/test_serializers.py`), the parametrised degenerate-input rejection (`tests/test_api.py`), and NEW-2 source de-duplication (`tests/test_pipeline.py`). `tests/test_pipeline.py tests/unit/test_serializers.py tests/test_api.py` → **88 passed, 13 warnings** (the warnings are external-service/deprecation notices, not failures).
- **Not addressed (tracked as §S-6 in `docs/todos.md`).** H-1 / H-2 / H-5, NEW-3 / M-14, NEW-4, M-1 / M-2, H-4 / H-7 / H-8, the §5 header/hardening batch and the §6 low-severity items.


