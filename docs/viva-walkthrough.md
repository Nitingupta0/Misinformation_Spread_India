# Viva walkthrough (≈ 8 minutes)

> A narrative presentation flow. For the step-by-step technical verification script (setup, expected HTTP responses, consistency evidence) see [`demo-script.md`](demo-script.md).

**Before you start** (do this once, 5 minutes ahead)

```bash
python run.py --seed-demo        # or: docker compose up --build
```

Open <http://localhost:8000>.
Load the browser extension unpacked (`extension/README.md`). Keep a second tab on `/monitoring`.

## 1. The problem (30 s)
"Fact-checking in India is multilingual and mostly closed — WhatsApp forwards,
regional media. Tools are English-first and don't tell you how sure they are."

## 2. Live claim check (90 s) — `/`
1. Paste: `BREAKING!!! Free laptops for ALL students, share before they delete this!!!` → **Likely false**, with a plain-language reason.
2. Paste a Hindi claim (e.g. `सरकार ने सभी छात्रों को मुफ्त लैपटॉप देने की घोषणा की है, तुरंत शेयर करें`) → language auto-detected.
3. Paste a **Tamil** claim → point at the **coverage warning**: "we refuse to sound confident where fact-checker coverage is thin."

## 3. Why you can trust it (90 s) — `/evaluator`
Show the score breakdown (content / temporal / source / cross-source) and the
fusion weights 0.35 / 0.20 / 0.30 / 0.15. Flip the **heuristic** override to
`STRICT_SOURCE` to show the what-if view. Mention Tier-0 overrides and the
high-risk source gate (UNVERIFIED instead of guessing).

## 4. Monitoring (60 s) — `/monitoring`
*System overview → Live analytics*: stories scored, flagged fakes, coordinated
clusters, tier mentions, 24 h timeline. "Everything here is computed from real
scored stories — nothing hard-coded." Run one **Deep Scan** and watch the counters change.

## 5. In the wild (45 s) — browser extension
On any news page select a sentence → right-click → **Check with NetSentry** → overlay verdict.

## 6. The honest evaluation (2 min) — `docs/benchmark.md`
"Public datasets label *where text was published*, so models can learn the
site's style. With a simple baseline we tested on **unseen sources**: Hindi macro-F1
drops from 0.964 (random split) to 0.887; English 0.960 → 0.933; the worst Hindi
fold is 59 %. Our production classifier's 0.940 is a random-split number, so we
present it as an upper bound — and it is a style/source model, not a fact-checker.
Running it under the held-out-source protocol is our next experiment."

## 7. Limits and next steps (45 s)
Temporal score is heuristic, not the trained TGN; classifier covers Hindi/English
only; WhatsApp/X/Telegram not live. Next: claim-level labels, weak-language data,
wiring the temporal model.

## Likely questions
- **Why not just fine-tune a big multilingual model?** No labelled claim-level Indian data at scale; we measured what cheap models actually learn first (the benchmark), and kept the system useful with graceful fallbacks.
- **Is the temporal "TGNN score" real?** No — it is a deterministic graph heuristic and is labelled "Temporal Risk" in the UI. The TGN is research code.
- **What if Qdrant/Postgres/the model is down?** Every dependency degrades to a safe path; there are tests for it.
- **Can it be gamed?** Source tiers + cross-source disagreement + coordination detection raise the cost; it is an early-warning aid, not a final arbiter.
