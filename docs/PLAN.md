# NetSentry — Improvement & Viva-Readiness Plan (PLAN v2)

> **Last updated**: 2026-09-26
> **Status**: ACTIVE — supersedes the historical unification plan (PLAN v1, completed 2026-08-17, preserved in git history)
> **Goal**: Fix all identified issues, close the gap between claims and reality, and make the platform **viva-ready** (report + presentation + live demo + Q&A)
> **Source of truth**: this file; live status in `docs/progress.md`; task tracking in `docs/todos.md`

---

## Table of Contents

1. [Executive Summary & Goal](#1-executive-summary--goal)
2. [Verified Current State](#2-verified-current-state)
3. [Guiding Principles & Operating Rules](#3-guiding-principles--operating-rules)
4. [Roadmap Overview](#4-roadmap-overview)
5. [Phase A — Housekeeping](#5-phase-a--housekeeping)
6. [Phase B — Honesty & Accuracy](#6-phase-b--honesty--accuracy)
7. [Phase C — ML Hardening](#7-phase-c--ml-hardening)
8. [Phase D — Delivery Polish](#8-phase-d--delivery-polish)
9. [Phase E — External Source Connectors](#9-phase-e--external-source-connectors)
10. [Cross-Cutting: Documentation Maintenance Protocol](#10-cross-cutting-documentation-maintenance-protocol)
11. [CI & Verification Strategy](#11-ci--verification-strategy)
12. [Risk Register](#12-risk-register)
13. [Rollback & Failure Handling](#13-rollback--failure-handling)
14. [Skills & MCP Utilization Map](#14-skills--mcp-utilization-map)
15. [Final Success Criteria](#15-final-success-criteria)

---

## 1. Executive Summary & Goal

**NetSentry** is a capstone prototype: a FastAPI claim-checking API and vanilla HTML/JS surfaces alongside a PHEME research pipeline for temporal risk and coordination experiments. At the 2026-10-15 audit, the suite passed 384 tests and the CI-scoped coverage was 64.26% (current tracked suite: **501 passed** including 9 ingestion-demo acceptance tests; the 169 uncommitted e2e tier tests are excluded and 41 are known failing); those checks establish code-path stability, not factual accuracy or production readiness.

Current gaps to keep visible:

- Live `tgnn_score`/`virality_score` remain **heuristic**, not trained-TGN outputs.
- The English content classifier is trained; the `content_classifier.joblib` artifact is now tracked (2026-12-03), while its training data remains external. The Docker build still needs the artifact copied explicitly if container parity is required.
- RAG verdict extraction still uses rules; the Compose demo sets `RAG_ENABLED=true` and the knowledge base is populated (≈22,962 vectors, verified 2026-10-16).
- Coordination clustering has code, but known-campaign validation and several planned research evaluations are incomplete.

**The goal of this plan** is to keep the project honest and reproducible for the mentor/viva demo while tracking remaining evidence needed for the original research scope.

### Current mentor-demo status (2026-10-15)

The immediate deliverable is a mentor demo, not completion of the original research roadmap. The home/evaluator claim form submits arbitrary single text to `POST /v1/check` (10–5,000 characters) and displays a verdict, confidence, and any direct fact-check match. A successful response is not proof that an unseen claim was verified: a local smoke request for a fictional claim returned `REAL` with no fact-check match when RAG was disabled.

The seeded story list is separate from user submissions. `--seed-demo` adds fifty sample stories; it does not restrict `/v1/check` to those stories. The current Compose setup enables RAG (`RAG_ENABLED=true`) but `.dockerignore` excludes the locally trained classifier, so a clean container run falls back to the heuristic content scorer — do not present a clean container run as classifier-backed verification. The original `approach.md` phases 0 and 1A have evidence; phases 1B, 2, 3, and 4 are partial or awaiting validation. By a strict whole-phase count, 2 of 6 phases are complete (~33%); this is not a weighted completion metric because several remaining phases have code prototypes. See `progress.md` and `todos.md` for the mentor run checklist and caveats.

### What "done" looks like

- 100% of housekeeping issues resolved; clean, committed working tree.
- The temporal score field is either genuinely ML-backed or honestly labelled.
- A trained content classifier improves real-world scoring (with metrics).
- The full stack runs from a single command (Docker or documented steps).
- All docs (`README`, `PLAN.md`, `progress.md`, `todos.md`, `deployment.md`, `skills.md`) are consistent with the codebase.

---

## 2. Historical Verified State (2026-08-18)

All findings below were verified directly in the repo (2026-08-18). See `report_deepseek.md` for the full deep analysis.

### 2.1 Working tree (uncommitted)

- **24 modified files** — merge work not yet committed (API, config, pipeline, RAG, tests, docs).
- **7 deleted files** under `docs/` (archived/relocated, appears intentional).
- **12+ untracked** — `frontend/`, `web/`, `api/routes/stats.py`, `docs/{deployment,merge,todos}.md`, root `TEAMMATES.md`, `run.md`, `node_modules/`, `package*.json`, `.continue/`.

### 2.2 Issues (severity-ranked)

| ID | Issue | Evidence |
|----|-------|----------|
| I-1 🔴 | Live temporal score is heuristic, labelled "TGNN Score" in UI | `ml/temporal/inference.py` (deterministic features); dashboard label |
| I-2 🔴 | No trained content classifier; caps/exclamation fallback | `models/detector.py` ContentScorer; `TEAMMATES.md` Task 2 not done |
| I-3 🟠 | RAG verdict extraction is keyword heuristics | `rag/ingester.py` `extract_verdict()` |
| I-4 🟠 | `configs/` deleted but referenced | `ml/temporal/*.py` + `scripts/train_baseline.py` fall back silently |
| I-5 🟠 | Duplicate nested dirs + stray npm artifacts | `frontend/frontend/`, `web/web/`, root `node_modules/`, root `package*.json` |
| I-6 🟠 | Synchronous `requests` in dashboard (historical — `dashboard/` removed; surface is `web/` + `/monitoring`) | `dashboard/streamlit_app.py` |
| I-7 🟡 | `.coverage`, `coverage.xml` tracked | repo root |
| I-8 🟡 | Topic tags keyword-based; MuRIL "Phase 6" never done | `models/detector.py`, `rag/ingester.py` |
| I-9 🟡 | Social data blind spots (Twitter/Telegram/WhatsApp) documented | `sources/`, `docs/deployment.md` |
| I-10 🟡 | `SourceScorer` averages credibility unweighted | `models/detector.py` |
| I-11 🟡 | CIB detection uses connected components, not Louvain | `actors/cluster.py` |
| I-12 🟡 | CI may fail: runner has no Postgres/Qdrant | `.github/workflows/ci.yml` |
| I-13 🟡 | Frontend serves from pre-built `dist/`; rebuild process undocumented (historical — no `dist/`; API serves `web/*.html` directly) | `frontend/`, `README` |

---

## 3. Guiding Principles & Operating Rules

Every iteration on this repo MUST follow these rules (re-stated from `docs/AGENTS.md` and `skills.md`):

1. **Plan first.** Read `docs/AGENTS.md`, `.github/copilot-instructions.md`, `docs/approach.md`, `docs/progress.md`, and this file before starting any task.
2. **Test-first.** Write/update tests in `tests/` that capture the expected behavior BEFORE implementing. Confirm they fail, then implement, then confirm they pass.
3. **95% rule.** Do not change a file unless you are ≥95% sure. Otherwise stop and ask.
4. **Fallback-first.** Any ML/service integration MUST degrade to the existing heuristic without crashing (the platform's founding mandate).
5. **Frozen contracts.** Do not change score weights (0.35/0.20/0.30/0.15), `DetectionResult` fields, or the public serializer schema without explicit approval.
6. **Docs stay current.** Update `docs/progress.md` after every completed task and `docs/todos.md` after every completed phase. Never finish a session with a stale doc.
7. **One phase at a time.** Complete a phase's exit criteria before starting the next. Phases B, C, D may partially overlap only with explicit sign-off.
8. **Evidence over assertion.** Every change that affects scoring must be backed by a test or a metrics file in `data/processed/`.

---

## 4. Roadmap Overview

```
Phase A (Housekeeping) ──► Phase B (Honesty & Accuracy) ──► Phase C (ML Hardening) ──► Phase D (Delivery Polish)
   low risk / fast             medium risk / high value        medium risk                delivery / demo
```

Dependency rule: **A must complete before B** (clean baseline to commit against). **C and D depend on B** (no ML work on a dishonest base). Each phase below lists: Goal, Why, Prerequisites, Task table (ID / Task / How to do it / Success criteria / If it fails), and Exit criteria.

---

## 5. Phase A — Housekeeping

**Goal:** A clean, committed, unambiguous working tree. **Why:** every later change must be reviewable against a known baseline, and the viva reviewer should not see duplicate dirs or stray npm files.

**Prerequisites:** none.

| ID | Task | How to do it (step-by-step) | Success criteria | If it fails |
|----|------|------------------------------|------------------|-------------|
| A-1 | Inspect nested duplicate dirs | Run `Get-ChildItem frontend/frontend, web/web -Recurse` and diff against the parent copies (`Compare-Object` on file lists). Confirm the nested copies are byte-identical or stale before deleting. | Diff result documented; nested dirs removed via `git rm -r frontend/frontend web/web` | If the nested copies differ meaningfully, stop and ask the team which copy is canonical before deleting |
| A-2 | Remove stray root npm artifacts | Verify root `package.json`/`package-lock.json`/`node_modules/` are not referenced by any build script (`npm run build` belongs to `frontend/`). Then `git rm` the tracked ones and delete `node_modules/` (untracked). | Root `git status` no longer lists them; `frontend/` build still works | If a script references root package files, restore them and instead fix the reference |
| A-3 | Gitignore coverage artifacts | Add `.coverage`, `coverage.xml` to `.gitignore`; `git rm --cached` them (keep local copies). | `git status` clean of coverage files; `.gitignore` updated | If someone wants coverage history, keep committed instead and skip this task |
| A-4 | Review & commit the uncommitted change-set | 1. `git diff --stat` to list all 24 modified + deletions. 2. Read each diff to confirm it matches the merge intent (API, RAG, config, tests). 3. If satisfied, `git add -A` and commit with a message like `feat: complete Nitin merge (stats API, Fact Crescendo, React frontend, docs)`. 4. Optionally create tag `nitin-merge`. | Clean `git status`; single coherent commit; tests still pass | If any diff is unexpected, split into separate commits or revert the suspicious file with `git checkout -- <file>` before committing |
| A-5 | Reconcile `TEAMMATES.md` | Canonical location is `docs/TEAMMATES.md` (root copy absent in this checkout). Keep exactly one copy; update `README.MD` repo-layout block to match reality. | Exactly one `TEAMMATES.md`; README layout matches `git ls-files` | If team prefers root, move the `docs/` copy there and update references |
| A-6 | Restore `.github/copilot-instructions.md` reference in README | Confirm the file exists (it does — verified). Re-add it to the README "Agent Workflow" section if missing. | README lists all 4 instruction files; link resolves | If the file is later removed, update README again |

**Exit criteria (all must hold):**
- [x] `git status` clean (no untracked/modified/deleted without intent)
- [x] No `frontend/frontend/` or `web/web/` directories
- [x] No root `node_modules/` or root `package*.json`
- [x] `.coverage` / `coverage.xml` gitignored
- [x] `python -m pytest tests/ -q` → 400 passed, 0 failed
- [x] `docs/progress.md` updated with Phase A results

---

## 6. Phase B — Honesty & Accuracy

**Goal:** Ensure the platform never overclaims. **Why:** at the viva, the dashboard's "TGNN Score" and the lack of a trained classifier are the two most likely attack points.

### B-1 Decision gate (must be resolved first)

| Option | Description | Effort | Recommended |
|--------|-------------|--------|-------------|
| B-1a | Wire the trained TGN into `ml/temporal/inference.py` so `tgnn_score`/`virality_score` come from the model | Medium–High (training + serving + tests) | Yes, if ≥4 sessions remain before viva |
| B-1b | Rename the public field/UI label to "Temporal Risk Score" and document the heuristic honestly | Low | Fallback — do this if time is short |

**Decision criteria:** If `data/processed/tgn_metrics.json` does not exist yet and training cannot be completed and validated in the remaining time, choose **B-1b**. If metrics exist and the TGN shows Macro-F1 above the baseline (0.489 avg), choose **B-1a**. Record the decision in `docs/progress.md` with reasoning.

### B-2 Tasks (applicable to whichever option is chosen)

| ID | Task | How to do it (step-by-step) | Success criteria | If it fails |
|----|------|------------------------------|------------------|-------------|
| B-2 | Produce honest temporal score | **B-1a path:** 1. Run `python scripts/train_tgn.py` → write `data/processed/tgn_metrics.json`. 2. Add a `model_path` loader to `ml/temporal/inference.py` that loads trained weights when present. 3. Add tests: `test_inference_uses_model_when_available` + `test_inference_falls_back`. **B-1b path:** 1. Rename `tgnn_score` label in `web/monitoring.html` and the evaluator surfaces to "Temporal Risk". 2. Update serializer docstring + README + `docs/deployment.md`. 3. Add a test asserting the API field name/semantics. | Temporal score demonstrably ML-backed (B-1a) or honestly labelled (B-1b); tests pass; UI reflects reality | If TGN training underperforms or crashes, fall back to B-1b (rename) — do not ship an overclaim |
| B-3 | Train content classifier | 1. Collect data per `TEAMMATES.md` Task 1 into `data/datasets/combined_train.csv` (text,label,language,source_dataset; labels `fake`/`real`). 2. Create `models/train_classifier.py`: load `paraphrase-multilingual-MiniLM-L12-v2`, embed, train `sklearn.linear_model.LogisticRegression`, save to `models/trained/content_classifier.joblib`. 3. Wire into `models/detector.py` `ContentScorer.score()` — use classifier probability of fake when RAG returns no signal and a model exists. 4. Keep the heuristic as last-resort. 5. Add tests: `test_classifier_path`, `test_classifier_missing_model_falls_back`. | `content_classifier.joblib` exists; classifier used when available; all fallbacks intact; tests pass | If no dataset is ready, implement the code path with a `None`-model guard (falls back to heuristic) and mark the data task as a blocker in `progress.md` |
| B-4 | Improve RAG verdict extraction | Replace `extract_verdict()` keyword matching in `rag/ingester.py` with a small rules+LLM hybrid: keep keyword signals for speed, add a Groq fallback for ambiguous titles when `GROQ_API_KEY` is set. Add tests for EN/HI and ambiguous cases. | Verdict accuracy improved (spot-check 20 recent items); existing ingest tests still pass | If Groq is unavailable, keep keyword path — do not let ingestion fail |

**Execution status (2026-09-23):** B-3 code path and training entrypoint are complete; the labelled dataset and serialized model artifact remain blockers. B-4 rules and optional Groq fallback are complete; ingestion tests pass.

**Exit criteria (all must hold):**
- [x] Temporal score is either ML-backed or honestly named (decision recorded)
- [x] Content classifier path implemented with graceful fallback (trained model preferred, else heuristic)
- [x] RAG verdict extraction improved without breaking ingestion
- [x] All new tests pass; existing suite still passes (400 collected)
- [x] `docs/progress.md`, `README.MD` updated to reflect the decision

---

## 7. Phase C — ML Hardening

**Goal:** Strengthen the ML layer with evidence and standard techniques. **Why:** the capstone's novelty claim rests on the research ML; it should be defensible in Q&A.

**Prerequisites:** Phase B complete (decisions locked).

| ID | Task | How to do it (step-by-step) | Success criteria | If it fails |
|----|------|------------------------------|------------------|-------------|
| C-1 | Restore explicit ML config | Re-create `config/ml_default.yaml` (time/count windows, virality quantiles, model dims) and have `ml/temporal/*.py` load it with defaults as fallback. Update `scripts/train_baseline.py` and `scripts/train_tgn.py` to reference it. | Config file exists; scripts load it; no silent default-dropping; tests pass | If YAML load is brittle, hard-code defaults in settings.py and keep the file as documentation |
| C-2 | Louvain clustering upgrade | In `actors/cluster.py`, add a `method="louvain"` path using `networkx` (already a dependency) to replace connected components. Keep `method="components"` as default. Add tests comparing both on a small fixture. | Louvain path works; default behavior unchanged; tests pass | If Louvain degrades on sparse PHEME traces, keep connected components and document the trade-off |
| C-3 | Benchmark heuristic vs TGN | Write `scripts/benchmark_temporal.py`: run both `TemporalInference` (heuristic) and the trained TGN on a held-out PHEME subset; write Macro-F1/MAE comparison to `data/processed/temporal_benchmark.json`. | Benchmark JSON produced; comparison table presentable in the report | If TGN path unusable, benchmark the heuristic against baseline metrics and document the ceiling |
| C-4 | (Optional) MuRIL embedding path | Add a config flag + loader for `google/muril-base-cased` embeddings for Hindi/code-mixed, behind a feature flag so the default path is unchanged. | Flag works; Hindi scoring optional path; tests pass | If model too heavy (16GB RAM), keep MiniLM default and note the constraint |
| C-5 | (Optional) Weighted SourceScorer | Change `SourceScorer.score()` to weight by per-source count and log the before/after on demo data. **Requires explicit approval** (touches frozen weights behaviour). | Behavior change validated; tests updated | If not approved, skip and note in progress.md |

**Execution status (2026-09-23):** C-1 is complete with `config/ml_default.yaml`; C-2 is complete with an opt-in weighted Louvain path while connected components remain the default. C-3 is complete as a bounded benchmark; its TGN smoke run underperforms the baseline and is not wired into production. Optional C-4/C-5 work is deferred: MiniLM remains supported, and frozen SourceScorer behavior is unchanged.

**Exit criteria (all must hold):**
- [x] ML config explicit; no silent fallbacks
- [x] Louvain available as an option (or documented decision to skip)
- [x] Temporal benchmark evidence produced
- [x] Any optional tasks either done or explicitly deferred in `progress.md`

---

## 8. Phase D — Delivery Polish

**Goal:** A one-command, reproducible demo and consistent documentation for the viva. **Why:** "works on my machine" is not acceptable in front of evaluators.

**Prerequisites:** Phases A–C complete (or C optionally deferred with sign-off).

| ID | Task | How to do it (step-by-step) | Success criteria | If it fails |
|----|------|------------------------------|------------------|-------------|
| D-1 | Dockerize the stack | Create `docker-compose.yml` with `qdrant`, `postgres`, `redis`, and `app` (FastAPI + optional polling pipeline, built from a `Dockerfile`). Add `.dockerignore`; the app serves the canonical vanilla `web/` frontend directly. | `docker compose up` starts seeded demo data; `/v1/health` is healthy; `/`, `/evaluator`, and `/monitoring` load with their assets. | If Docker is unavailable, document the manual startup path in `docs/deployment.md` and provide a `scripts/demo.bat`/`.sh`. |
| D-2 | Restore and verify canonical web assets | Restore or deliberately recreate `web/assets/js/main.js`, `web/assets/js/tailwind-config.js`, and `web/assets/css/style.css`; run the page, quality, and API-flow tests. | `/assets/*` is mounted, all four pages load their assets, and all documented controls call the API. | If original assets cannot be recovered, obtain approval before rebuilding replacements from the current HTML and API contracts. |
| D-3 | Smoke the full demo | Fresh environment: `docker compose up`, POST EN fake/real and HI claims to `/v1/check`, GET `/v1/stories/top`, and open all three vanilla web routes. Capture screenshots for the report. | All flows succeed; screenshots saved under `docs/screenshots/`. | Log each failure with repro steps; fix or document the known-broken item. |
| D-4 | Update deployment + demo docs | Update `docs/deployment.md` with the Docker path and a "clean machine → live demo" runbook. Update README commands. | Runbook tested end-to-end by a fresh clone; README consistent | If runbook step fails, fix the step, not the doc |
| D-5 | Final doc consistency sweep | Grep all docs for stale numbers (test count, field names, dir paths). Run `git grep` for removed references (`configs/default.yaml` usage, `docs/TEAMMATES.md`, `.github` mentions). | No stale references; all counts match `pytest --co` and `git ls-files` | Fix each mismatch individually; re-run sweep until clean |

**Execution status (2026-09-26):** D-1 through D-5 are complete. The previously recorded Docker-daemon blocker was **stale** — the daemon is reachable, and `docker compose up -d` brings up all four services healthy. Live smoke passed for `/`, `/evaluator`, `/monitoring`, `/soon`, all four static assets, `/v1/health`, `/v1/stats`, `/v1/stories/top`, and EN/HI `/v1/check`, with the ML fields populated. Browser screenshots are captured under `docs/screenshots/` (`01-public-site.png`, `02-evaluator.png`, `03-monitoring-dashboard.png`). The full suite is **400 passed**, 0 failed.

**Exit criteria (all must hold):**
- [x] Single-command demo works (Docker or documented script) — `docker compose up -d`, 4/4 services healthy
- [x] Canonical vanilla frontend assets restored and served
- [x] Demo smoke test passes; screenshots captured in `docs/screenshots/`
- [x] Docs consistent (no stale counts/refs)

---

## 9. Phase E — External Source Connectors

**Goal:** expand timely public-signal coverage without misrepresenting platform access, exceeding the US$50 X-data budget, or collecting private messages without consent.

| ID | Task | How to do it | Success criteria | Guardrail |
|----|------|--------------|------------------|-----------|
| E-1 | Implement X monitoring connector | Add a disabled-by-default, read-only X client for allowlisted recent-search rules and accounts. Normalize matching posts into `NewsItem`, deduplicate through the existing pipeline, and mock all external calls in tests. | The connector is independently testable and cannot start without a bearer token plus explicit enablement. | No stream/firehose, archive, or uncontrolled account crawling. |
| E-2 | Enforce X budget controls | Require `X_MONTHLY_BUDGET_USD`, `X_MONTHLY_READ_LIMIT`, and persisted usage counters. Start with US$35 and 7,000 reads/month until Console rates are verified; hard-stop before the US$50 total cap. | Requests stop before the configured limit and show an actionable status. | Developer Console pricing is the source of truth; no unverified endpoint rate is embedded as fact. |
| E-3 | Establish WhatsApp scope | Design only an opt-in Cloud API claim-submission webhook: a user messages NetSentry’s business number and receives a result. | No code or copy claims that private chats, groups, or forwards are monitored. | Production implementation requires Meta app/WABA/number/webhook/token, consent text, retention policy, and credential ownership. |
| E-4 | AWS showcase deployment plan | After the local Compose demo passes, deploy the same image for up to 10 days to a 4 GB Lightsail instance in Mumbai, using an environment file and an explicit teardown date. | Health and smoke checks pass remotely; resources are deleted after the showcase. | Lightsail's US$24/month 4 GB bundle is about US$8 for ten days before transfer/storage. Set AWS Budget alerts at US$15 and US$25. |

---

## 10. Cross-Cutting: Documentation Maintenance Protocol

**Rule: no task is "done" until its doc updates are done.** Follow this protocol every iteration.

1. **Before starting any task**, open:
   - `docs/AGENTS.md` and `.github/copilot-instructions.md` (instructions)
   - `docs/approach.md` (scope/decisions)
   - `docs/progress.md` (current status)
   - `docs/todos.md` (active checklist)
   - This file (`docs/PLAN.md`) — the authoritative roadmap
2. **After completing any task**:
   - `docs/progress.md` — add a dated line under the current phase: what was done, evidence (test output, file paths), and what's next.
   - `docs/todos.md` — mark the task `[x]` and move to the next open task. Keep the "currently working on" section at the top updated.
   - If a decision changed (e.g., B-1b over B-1a), record it in `docs/PLAN.md` and `docs/progress.md` with the reasoning.
3. **At every phase boundary**:
   - Update the phase status table in `docs/progress.md`.
   - Update the roadmap status markers in this file.
   - Re-run `python -m pytest tests/ -q` and record the pass count.
4. **At the end of every session** (even if interrupted):
   - `git status` must be reviewed; any uncommitted change must have a corresponding progress note so the next session can resume (`gsd-resume-work` pattern).
   - Never leave a stale `todos.md` (a task listed as open that is actually complete).

---

## 11. CI & Verification Strategy

`.github/workflows/ci.yml` (upgraded 2026-09-29) runs three jobs on push to `main`/`arpan`, on PRs to `main`, and on `workflow_dispatch`:

- **lint** — `ruff check` over the whole repo against the pinned `[tool.ruff]` rule set (`E4`/`E7`/`E9`/`F`, `E402` ignored because lazy heavy imports are intentional).
- **test** — matrix over Python 3.11 and 3.12 (`fail-fast: false`): installs CPU-only torch (skips the ~2.5 GB CUDA wheel), runs smoke tests fail-fast, then the full suite with scoped coverage and a `--cov-fail-under=60` gate (measured 64%), uploading `coverage.xml` to Codecov (non-blocking).
- **docker** — `docker compose config --quiet` validates the delivery path.
- `concurrency: cancel-in-progress` prevents stacked redundant runs; `permissions: contents: read` is minimal.

The workflow's properties are pinned by `tests/test_ci_workflow.py` (9 structural tests), so a regression that drops the CPU-torch step, coverage gate, matrix, or lint job fails the suite.

Tests remain self-contained (`conftest.py` mocks Postgres/Qdrant/Groq) so the runner needs no live services. The stale `Nitin` branch was removed from the push triggers.

**Verification loop for every task in this plan:**
1. Write/adjust tests → 2. confirm they fail → 3. implement → 4. run `python -m pytest tests/ -q` → 5. run `ruff check .` → 6. record result in `progress.md`.

---

## 12. Risk Register

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| TGN training underperforms baseline | HIGH (B-1a invalid) | MEDIUM | Pre-commit to B-1b fallback; benchmark before wiring in |
| No dataset ready for classifier (Task 1) | HIGH (B-3 blocked) | MEDIUM | Implement code with `None`-model guard; mark blocker |
| Docker not available on the machine | MEDIUM (D-1) | MEDIUM | Provide a scripted manual startup path; keep API and vanilla-web commands current in deployment docs. |
| CI breaks due to new deps (torch/PyG) | MEDIUM | LOW | Keep tests torch-independent via `@pytest.mark.skipif` on `HAS_TORCH` |
| A task exceeds the 95% confidence rule | LOW | MEDIUM | Stop and ask; do not guess |
| Scope creep (C-4/C-5 optional tasks) | MEDIUM | HIGH | Optional tasks are strictly time-boxed; defer with sign-off |

---

## 13. Rollback & Failure Handling

### 12.1 Per-task failure handling
Every task in this plan has an explicit **"If it fails"** action (see each table). The general rule: **never leave the tree more broken than you found it** — revert the file(s) with `git checkout -- <file>` (or `git restore`), keep the progress note, and try the fallback path.

### 12.2 Baseline safety
1. Before Phase A commits, tag the current state: `git tag pre-improvements`.
2. After Phase A commit, the tree is clean and recoverable from `git reset --hard pre-improvements` if a later phase goes badly.
3. Phases B–D each end with a commit and (optional) tag: `phase-b`, `phase-c`, `phase-d`.

### 12.3 If the whole plan stalls
- Re-read `docs/progress.md`; the last completed task defines the resume point.
- Use the GSD workflow skills (`gsd-resume-work`, `gsd-progress`) to restore context.
- Escalate any decision that changes frozen contracts (weights, serializer schema, `DetectionResult`) to the user/team — do NOT change them unilaterally.

---

## 14. Skills & MCP Utilization Map

Mapped from `skills.md` to this plan's phases:

| Plan element | Skill / MCP | Usage |
|--------------|-------------|-------|
| Phase A (git/cleanup) | `gsd-fast`, Serena MCP | Quick inline operations; precise cross-file symbol deletion |
| Phase B-1a (wire TGN) | Serena MCP, Context7 (PyG/torch) | Cross-file edits; exact API lookups for `TGNEncoder`, `MultiTaskHead`, loading weights |
| Phase B-3 (classifier) | Context7 (sentence-transformers, scikit-learn) | Correct `SentenceTransformer.encode` / `LogisticRegression` usage |
| Phase B-4 / C-1 (RAG, config) | Context7 (feedparser, yaml) | Feed-parsing + config-loading API correctness |
| Phase C-2 (Louvain) | Context7 (networkx) | `community_louvain` / `greedy_modularity_communities` API |
| Phase D-1 (Docker) | deployment-pipeline-design, Context7 (docker-compose) | Compose architecture, health gates, and reproducible image build |
| Phase D-3 (demo) | `gsd-code-review`, `gsd-progress` | Pre-demo audit and status check |
| Phase E (X/WhatsApp research) | agent-reach | Current platform-access and pricing research; no credential exposure |
| Vanilla-web polish | frontend-design, impeccable | UI critique and implementation after the missing asset bundle is restored |
| Full-stack implementation | DeepSeek V4 Flash (generation) + reasoning model (refactors) | Cost-effective split for high-volume work vs hard refactors |

---

## 15. Final Success Criteria

Checklist to validate before the viva:

- [x] **Repo clean**: `git status` clean; no duplicates; no stray artifacts; `.gitignore` correct. **Met 2026-09-29** — committed (`d88b408`, tagged `phase-d-complete`) and pushed to `origin/arpan`.
- [x] **Tests**: `python -m pytest tests/ -q` → **400 passed, 0 failed** (verified 2026-09-29).
- [x] **Honesty**: every public field/UI label reflects what actually runs; decision B-1 recorded. (Verified 2026-10-15: temporal rename + floor explanations in UI copy.)
- [x] **Classifier**: `models/trained/content_classifier.joblib` trained (English, 40,383 rows) and wired into `ContentScorer`; multilingual training deferred pending a clean claim→label corpus.
- [x] **Evidence**: `data/processed/temporal_benchmark.json` and `data/processed/baseline_metrics.json` exist and are citable.
- [x] **Reproducible demo**: a single Compose command starts API, dependencies, and the vanilla frontend; smoke test passes; screenshots captured in `docs/screenshots/`.
- [x] **Docs consistent**: README, PLAN.md, progress.md, todos.md, deployment.md all match the codebase; no stale references. (Verified 2026-10-15: full drift sweep, ~25 fixes.)
- [x] **Report ready**: `report_deepseek.md` findings either fixed or explicitly accepted as known limitations. (2026-10-15: Newschecker resolved; Windows coverage flake + PHEME rejection recorded as accepted.)

---

> **TOTAL TASKS: ~26 across 5 phases** (A–D plus E; optional items marked).
> **Estimated effort: 8–12 focused sessions**, excluding external account approval and dataset collection.
> **First action:** restore or approve reconstruction of the missing asset bundle; then repair stale CLIs/docs and prove the local Compose demo before enabling any external connector.
