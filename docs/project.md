# Design System: Sach Check / NetSentry — India Fake News Detection Platform

> **Historical design brief (2026-08-18):** The current supported UI is the API-served vanilla `web/` implementation. React and Streamlit references below describe the earlier design target and are not runtime requirements.

> **Purpose**: Single source of truth for redesigning every screen of the platform. Feed this file (plus the reference image) to the design agent/Stitch so it understands the full product surface — every page, route, section, header, bar, card, state, and data field — and can produce a coherent, premium, on-brand redesign.
>
> **Audience of the product**: Indian general public who receive WhatsApp forwards / viral headlines; plus the capstone evaluators and technical reviewers who open the Evaluator view and the monitoring dashboard.
>
> **Generated**: 2026-08-18 · Based on a full repository analysis (React frontend, FastAPI serializers, Streamlit dashboard, config, pipeline).

---

## Table of Contents

1. [Product Overview & Brand](#1-product-overview--brand)
2. [Design Read (Atmosphere & Dials)](#2-design-read-atmosphere--dials)
3. [All Pages, Routes & Surfaces](#3-all-pages-routes--surfaces)
4. [Public Site (React `/`) — Full Screen Specs](#4-public-site-react---full-screen-specs)
5. [Evaluator View (React `/evaluator`) — Full Screen Specs](#5-evaluator-view-react-evaluator---full-screen-specs)
6. [Monitoring Dashboard (Streamlit, port 8501) — Full Screen Specs](#6-monitoring-dashboard-streamlit-port-8501---full-screen-specs)
7. [Shared Component Specs](#7-shared-component-specs)
8. [Data Contracts (Every API Field)](#8-data-contracts-every-api-field)
9. [States: Loading / Empty / Error / Analyzing](#9-states-loading--empty--error--analyzing)
10. [Design System: Color, Typography, Shape, Space](#10-design-system-color-typography-shape-space)
11. [Layout & Responsive Rules](#11-layout--responsive-rules)
12. [Motion & Interaction](#12-motion--interaction)
13. [Anti-Patterns (Banned)](#13-anti-patterns-banned)
14. [How to Apply a Reference Image](#14-how-to-apply-a-reference-image)

---

## 1. Product Overview & Brand

**Product name (consumer-facing):** Sach Check
**Product name (technical/project):** NetSentry — India Fake News Detection Platform
**One-liner:** A unified early-warning system for misinformation cascades in India — checks any claim, headline, or WhatsApp forward against verified Indian fact-checkers and explains the answer in plain language.

**What it does (user-facing):** Paste a claim → the platform reads it, searches a knowledge base of ~22,962 fact-check vectors (verified 2026-10-16), weighs source credibility (4-tier system), analyzes how the claim is spreading (temporal/virality), detects coordinated amplification (CIB), and returns a verdict: **Likely False / Likely True / Not Enough Evidence**, with an explanation and a link to the underlying fact-check.

**Brand voice:**
- Calm, trustworthy, "public-service" tone — never alarmist, never flippant.
- Explicitly honest about limitations (weak fact-checker coverage in some Indian languages is surfaced as a `coverage_warning`, never hidden).
- Formal but warm. Uses plain language, short sentences.
- The wordmark/mission is anti-misinformation in India: multilingual (9 languages), IT Rules 2021 compliant (audit logging), cautious (high-risk stories held as UNVERIFIED until a Tier-1 outlet confirms).

**Audiences and their needs:**
| Audience | Surface | Needs |
|----------|---------|-------|
| General public (English, Hindi, and 7 more Indian languages) | Public site `/` | Paste a claim, get a clear verdict + evidence link fast; trust the answer; understand limits |
| Capstone evaluators / technical reviewers | `/evaluator` and Streamlit dashboard | See the scoring model, fusion weights, source tiers, live stats, score breakdowns, architecture |
| Demo audience at viva | All surfaces | Everything works from a single command; demo data present; looks professional |

**Current platform (all currently dark-themed):** FastAPI backend (`:8000`) serves the React build at `/` and `/evaluator`; a separate Streamlit dashboard runs on `:8501`; a legacy static page exists under `web/` (kept for reference only, not a design target).

---

## 2. Design Read (Atmosphere & Dials)

**Design read:** "A trust-first civic-tech product with a premium, confident, modern-dark aesthetic — closer to Linear/Arc-style polished dashboards than to a generic template, and definitely NOT a stocky corporate site. The checker hero must feel like the centerpiece: calm, deliberate, and reassuring."

**Dials:**
- **DESIGN_VARIANCE: 5–6** — Offset, asymmetric but not chaotic. Civic-tech trust: restrained asymmetry, generous whitespace.
- **MOTION_INTENSITY: 5** — Fluid CSS + spring physics, staged reveals, one or two signature micro-interactions. Restrained; this is a trust product, not a game.
- **VISUAL_DENSITY: 5** — "Daily App" balanced density. Cards for hierarchy, comfortable spacing. The Evaluator/dashboard may rise to 6–7 (data-dense) but never cockpit-dense.

**Emotional target:** The user pastes a scary viral claim and, within seconds, sees a confident, calm, well-reasoned answer. The interface must feel like a professional verification lab — precise, evidence-backed, and honest. Color-coded verdict states (FAKE/REAL/UNVERIFIED) are the single most important visual language element; they must be instantly readable at a glance.

---

## 3. All Pages, Routes & Surfaces

| # | Route / Surface | Where served | Purpose | Current status |
|---|-----------------|--------------|---------|----------------|
| 1 | `/` — Public site (React SPA) | FastAPI `:8000` | Consumer claim checker + live feed + explainer | Live |
| 2 | `/evaluator` — Debug/technical view (React SPA) | FastAPI `:8000` | Full score breakdown, scoring model, source tiers, stats | Live |
| 3 | `/v1/health`, `/v1/check`, `/v1/stories/*`, `/v1/stats` | FastAPI `:8000` | REST API consumed by #1, #2, #4 | Live |
| 4 | Streamlit monitoring dashboard | `:8501` | Researcher/monitor: 3 tabs (Claim Checker, Flagged Stories, System Overview) | Live |
| 5 | `web/` legacy static page | (reference only) | Older vanilla version of #1 | Not a design target |

**No other pages exist.** There is no login, no history page, no settings, no admin, no article detail page beyond the story list. Do not invent new routes unless explicitly requested.

---

## 4. Public Site (React `/`) — Full Screen Specs

Single-column page, scrolls vertically. Sections in order: **Header → Hero (checker) → Recently checked → How this works → Footer**.

### 4.1 Header (sticky)
- **Sticky top**, blur backdrop, thin bottom border. Height ≈ 64–72px.
- **Left:** brand mark (32px rounded square, accent gradient) + wordmark **"Sach Check"** (extrabold).
- **Center/right nav:** anchor links **"Recently checked"** → `#recent`, **"How it works"** → `#how`.
- **Right:** status pill showing API liveness: green dot + "Live" when online; red dot + "Offline" when down; neutral "…" while checking. Pill = subtle tinted background, 999px radius, tiny (11–12px) bold.
- Mobile (<768px): condense — keep brand + status pill; either wrap nav into a compact menu or drop nav links (page anchors only).

### 4.2 Hero — the claim checker (the centerpiece)
- **Eyebrow pill** (optional, used once on the whole page): small uppercase-ish label **"Claim verification"** with a subtle icon.
- **Headline (2 lines max, huge):** "Not sure if something you read is **true**?" — with the word "true" emphasized via accent gradient or accent color (current: `.gradient-text`).
- **Subhead (≤20 words):** "Paste a headline, a forwarded message, or a claim you saw online. We'll check it against India's fact-checkers and tell you what we find."
- **Checker form (the interaction core):**
  - Large **textarea** (4 rows), placeholder: "Paste a claim, headline, or WhatsApp forward here…", `maxLength` 5000, min 10 chars to submit.
  - **Language select** below it: default "Detect language automatically" + 9 language options (English, Hindi, Hinglish, Bengali, Tamil, Telugu, Marathi, Gujarati, Punjabi).
  - **Primary submit button** "Check this claim" (→ "Checking…" while analyzing), full-width-ish under the select.
  - **Example chips** (when idle): "Try:" + 3 tappable example claims:
    1. "PM announces free laptops for all students"
    2. "चुनाव में EVM हैक होने का वीडियो वायरल" (Hindi)
    3. "Vaccine causes 5G microchip implant"
    Clicking a chip fills the textarea.
  - **Error line** (red, below form) when <10 chars: "Please enter at least 10 characters." or server error detail.
- **Analyzing state (must feel like real work — this is the interactive centerpiece):**
  - Panel with 3 bouncing dots + a **stage narration** that cycles every ~900ms:
    1. "Reading the claim…"
    2. "Searching {kb_count.toLocaleString()} verified fact-checks…" (kb_count shown when known, else "Searching verified fact-checks…")
    3. "Weighing sources and how it's spreading…"
    4. "Putting together a plain-language answer…"
  - A thin **progress bar** that fills in 4 steps under the stage text.
  - The panel stays visible ≥1.6s so the staged narration reads as genuine analysis.
- **Result state (done):** the page scrolls the **Verdict Card** into view (see §7.2).

### 4.3 Recently checked (`#recent`)
- **H2:** "Recently checked"
- **Sub (up to ~3 lines):** "This system continuously scans Indian news and fact-checkers in the background — not just when someone types a claim. Here's a live look at what it's found, so you can see it working even before you use it."
- **Controls row:** language `<select>` (All languages + 9) on the left; a compact summary on the right: "**N checked** · ✕ X false · ? Y unclear · ✓ Z true".
- **Story list (vertical stack of cards):** each story card (§7.3) shows verdict badge, language + timestamp, headline, explanation, and optional "Read the full fact-check →" link.
- Loading state: "Loading…". Empty state: "Nothing checked yet in this language."

### 4.4 How this works (`#how`)
- **H2:** "How this works"
- **Three cards (equal row acceptable here — 3 real distinct points; or asymmetric 2+1):**
  1. **"We check against real fact-checks"** — "Every claim is compared against a knowledge base built from India's leading fact-checking organisations — AltNews, BOOM Live, Factly, and Vishvas News — plus credible news reporting."
  2. **"We're honest about our limits"** — "Fact-checking coverage is strong in English and Hindi but thinner in Bengali, Tamil, Marathi, Gujarati, and Punjabi. When coverage is limited, we say so and lower our confidence — we never claim certainty we don't have."
  3. **"We don't jump to conclusions"** — "A single suspicious signal isn't enough to call something false. High-risk claims without independent confirmation are held as 'not enough evidence' rather than labelled false too early."
- **Full-width link row (bottom, dashed top border):** "Want the technical breakdown — scoring model, source tiers, live stats? **See the evaluator view** →" linking to `/evaluator` (opens new tab).

### 4.5 Footer
- Centered disclaimer (small, muted, ≤480px wide): "Sach Check is a research prototype. Verdicts are automated signals, not legal or journalistic fact rulings — always check the linked source yourself."

---

## 5. Evaluator View (React `/evaluator`) — Full Screen Specs

Technical/debug view. Same design language as the public site but denser and more "console/precision" feeling. Page layout: **Header → Live system stats → Scoring model → Check a claim (debug) → Recently checked (debug)**. Max-width container ≈960px.

### 5.1 Header
- Left: **"Sach Check"** wordmark + small cyan "**Evaluator**" pill tag.
- Right: **"← Back to public site"** link → `/` (new tab or same tab).

### 5.2 Live system stats
- **H2:** "Live system stats"
- **Stat boxes (grid of 4):**
  1. **Indexed fact-checks** — `kb_fact_check_count` (e.g. "1,684")
  2. **Fact-checker orgs (Tier 0)** — `fact_checker_orgs.length` (6)
  3. **Total registered sources** — `total_registered_sources`
  4. **RSS feeds polled** — `total_rss_feeds`
- Big bold number, small muted label under each. Below: muted line "Tier 0 sources: AltNews, BOOM Live, Factly, Vishvas News, Newschecker, Fact Crescendo".
- Unavailable state: "Stats unavailable — API unreachable."

### 5.3 Scoring model
- **H2:** "Scoring model"
- **Four weight boxes** (percent): Content 35% · Temporal 20% · Source 30% · Cross-source 15% (rendered live from `fusion_weights`).
- **Formula line (monospace, muted):** "fake_score = 0.35×content + 0.20×temporal + 0.30×source + 0.15×cross-source — weights are frozen by design. Thresholds: FAKE ≥ 0.60, REAL ≤ 0.35."
- **Source tier table** (columns: Tier | Meaning | Example):
  - **0** | Fact-checkers — hard-overrides the score | AltNews, BOOM, Factly, Vishvas
  - **1** | High-credibility news | The Hindu, NDTV, Indian Express
  - **1.5** | Government fact-check — signal only, never an override | PIB Fact Check
  - **2** | Moderate / regional-language press | Anandabazar, Thinanthi, Eenadu
  - **3** | Low credibility / social | WhatsApp forwards, unverified social

### 5.4 Check a claim (debug mode)
- Same checker form as public hero, but button labeled **"Check with full breakdown"**.
- On result: verdict badge + "confidence {value}" + headline + explanation + optional fact-check link, plus the **DebugBlock** (§7.6).

### 5.5 Recently checked (debug)
- Language `<select>` (All + 9).
- List of story cards each with badge, language · timestamp, headline, source chips (`Name T{tier}`), and a DebugBlock with score breakdown.

---

## 6. Monitoring Dashboard (Streamlit, port 8501) — Full Screen Specs

**Layout:** Wide page (`layout="wide"`), dark theme matching the React site. **Sidebar + 3 tabs**. Title header: "🛡️ India Fake News Detection Platform" (keep the shield identity, but the emoji usage should be replaced with an icon/logo if the redesign modernizes — see §13 for the emoji rule).

### 6.1 Sidebar ("Controls")
- **Slider:** "Stories to show" — 5 to 50, default 20.
- **Selectbox:** "Language" — All + 9 languages (English, Hindi, Hinglish, Bengali, Tamil, Telugu, Marathi, Gujarati, Punjabi).
- **Toggle:** "Evaluator mode" — shows internal score breakdowns on each verdict.
- **Divider.**
- **"Signals used:"** caption list:
  1. RAG fact-checker knowledge base
  2. Source credibility (4-tier)
  3. Temporal spread analysis
  4. Cross-source disagreement
- **Divider.**
- Footer caption: "9 Indian languages · {n} fact-checkers · IT Rules 2021 compliant".

### 6.2 Header (top of main area)
- **H1:** "🛡️ India Fake News Detection Platform"
- **Caption:** "Multilingual veracity detection · Real-time fact-checking · {kb_count:,}+ indexed fact-checks" (or "fact-checker knowledge base" if KB count unknown).
- **Right metric:** "API Status" — Online/Error (green/red).

### 6.3 Tab 1 — Claim Checker
- Intro: "Submit any claim, WhatsApp forward, or news headline for real-time verification."
- **Form:** "Claim text" textarea (height ~100px) with placeholder examples (free laptops / EVM hack Hindi / 5G microchip). Submit button "Verify Claim" (primary). Language hint select ("Auto" + 9).
- **Result (after submit):** verdict banner (FAKE → red error block "🔴 FAKE", REAL → green success "🟢 REAL", UNVERIFIED → amber warning "🟡 UNVERIFIED"), headline bold, explanation, optional coverage warning (info, 🌐), "Sources: **Name** (T0) · …" line, caption "Language: {lang} · Checked: {timestamp}".
- **Signal metrics row (3 columns):**
  - "Temporal Risk" — `tgnn_score` to 2 decimals (0.00–1.00) — labelled "Temporal Risk", never "TGNN Score" (B-1b honesty contract)
  - "Virality" — badge High/Medium/Low (red/amber/green)
  - "Coordination" — "Detected" / "None"
- If `cib_detected`: warning "CIB Detected: coordinated amplification signals found." + expander "Actor Cluster Details" showing "Cluster ID: {actor_cluster_id}".
- **Confidence gauge** (right column): radial gauge 0–100% colored by label.
- **Evaluator mode:** expander "Score Breakdown" with 5 metric columns (Final / Content / Temporal / Source / Cross-src) + caption "RAG coverage: · RAG verdict: · Fact-checker:" + `debug_explanation` code block.

### 6.4 Tab 2 — Flagged Stories
- **Overview row:** 
  - Box 1: "Total Stories" metric + "Avg Confidence" metric (percent).
  - Box 2: **Donut chart** Fake/Unverified/Real (red/amber/green), hole 0.65.
  - Box 3: "Detection Coverage" — "Languages detected" + comma list, and "Sources involved" + first 5 names.
- **Story list:** each story container shows:
  - Row: 🔴 FAKE / 🟢 REAL / 🟡 UNVERIFIED badge · Confidence metric · Language caption · timestamp caption.
  - Headline (bold, truncate ~200 chars), explanation caption.
  - Signal metrics row (Temporal Risk / Virality / CIB) as in Tab 1.
  - Optional CIB warning + cluster expander, coverage warning.
  - Source chips row: `Name` T{tier} separated by " · ".
  - Evaluator mode: "Score Breakdown" expander (Final/Content/Temporal/Source/Cross-src + debug code).
- **Empty:** info "No stories yet. Run `python run.py --seed-demo` to populate demo data."
- **Error:** error "Cannot reach API. Start the backend: `python run.py`".

### 6.5 Tab 3 — System Overview
Static educational content, sections in order:
- Intro: "How the platform turns a claim into a verdict — architecture, scoring, and the design decisions specific to India's information ecosystem."
- **Knowledge base** (3 metrics): "Indexed fact-checks" · "Fact-checker orgs (Tier 0)" · "Total registered sources" + caption of Tier-0 names. Warning if API unreachable.
- **Architecture:** "One FastAPI backend is the single source of truth for **three consumption surfaces** — this dashboard, a public REST API, and an embeddable widget. No business logic lives in any client; this dashboard only calls the same `/v1/*` endpoints any external consumer would use."
- **Four detection signals** (4 metrics): Content 35% · Temporal spread 20% · Source credibility 30% · Cross-source 15%, + caption "fake_score = 0.35×content + 0.20×temporal + 0.30×source + 0.15×cross-source — weights are frozen by design, not tuned per-claim."
- **Source credibility — 4 tiers** table (same as §5.3).
- **Weak-language honesty:** "Bengali, Tamil, Marathi, Gujarati, and Punjabi have few strong fact-checkers. Every verdict carries a `rag_language_coverage` grade (strong/partial/weak/none) and confidence is penalized accordingly — a FAKE label is never assigned on RAG evidence alone when coverage is weak. The public API surfaces this as a `coverage_warning` field rather than presenting a falsely confident verdict."
- **Source gate:** "A high-risk story (score ≥ 0.60) with no Tier-1 confirmation is held at UNVERIFIED rather than labeled FAKE, and is rechecked every 30 minutes for up to 2 hours awaiting independent confirmation — a deliberate brake against false positives on fast-moving claims."
- **Compliance:** "All API requests are written to an audit log per IT Rules 2021. Public responses never leak internal score breakdowns — those are only visible in Evaluator mode."
- **Known scope decisions** (bullets): WhatsApp has no public API (acknowledged blind spot); Twitter/X API is paid (out of scope); Telegram monitor built but blocked by India-wide access restriction; Koo shut down 2024; ShareChat/Facebook have no workable free APIs.

---

## 7. Shared Component Specs

### 7.1 Verdict badge (used in cards everywhere)
- Three semantic states, each = tinted pill with icon + label:
  - **FAKE** → "Likely False" / icon ✕ / red (`--fake`)
  - **REAL** → "Likely True" / icon ✓ / green (`--real`)
  - **UNVERIFIED** → "Not Enough Evidence" (public) or "Unclear" (feed badge) / icon ? / amber (`--unverified`)
- Badges must be readable at a glance; icons currently use unicode glyphs (✕ ✓ ?) — replace with proper SVG icons in the redesign (§13). On the Streamlit side, big labels use "🔴 FAKE", "🟢 REAL", "🟡 UNVERIFIED".

### 7.2 Verdict Card (result of a claim check)
- 3px **top accent bar** colored by verdict.
- **Top row:** icon tile (44px, rounded, tinted bg + colored icon) + **label** ("Likely False", 20px extrabold, verdict color) + **sub** ("This looks like misinformation" / "This checks out" / "We can't confirm this either way", 13.5px muted).
- **Headline** (17px bold) — the user's claim text.
- **Explanation** (15px, muted, multi-line).
- **Evidence block** (optional, when `fact_check_url` exists): bordered card, label "Fact-check from {source}" (tiny uppercase accent), quoted title in italics, CTA "Read the full fact-check →". Hover: lift + accent border.
- **Coverage note** (optional, when `coverage_warning`): amber-tinted box with globe icon + the warning text.

### 7.3 Story card (feed item)
- Card with **left accent border** (3px) colored by verdict.
- **Top row:** verdict badge + language name · timestamp (right-aligned, muted).
- **Headline** (bold), **explanation** (13.5px).
- Optional "Read the full fact-check →" link.

### 7.4 DebugBlock (Evaluator + dashboard evaluator-mode)
- **Score grid (5 cells):** Final / Content / Temporal / Source / Cross-src — tiny uppercase labels, bold 3-decimal values.
- **Meta line:** "RAG coverage: {grade} · RAG verdict: {value} · Fact-checker: {value}" (with inline code styling).
- **`debug_explanation`** — monospace pre-block, muted, `white-space: pre-wrap`.

### 7.5 Buttons
- **Primary:** accent fill (or accent gradient), dark text, extrabold; hover lifts 1px; active presses down 1px; disabled = reduced opacity + not-allowed. No neon outer glow.
- **Secondary/ghost:** border + muted text; hover: accent border/text.
- **Example chip:** tiny pill, border + muted text; hover accent.

### 7.6 Inputs & selects
- Label **above** input. Placeholder muted. Focus ring in accent (not a border-color-only change — a soft halo or ring). Error text below in red.
- Textareas: rounded, 1.5px border, `resize: vertical`.

### 7.7 Tables (Evaluator + Overview)
- Plain header row (tiny uppercase, muted), hairline `border-bottom` separators, generous padding. No heavy card chrome around tables.

---

## 8. Data Contracts (Every API Field)

The UI is a **pure client** of the FastAPI `/v1/*` API. Never hardcode data; render from these fields.

### 8.1 `GET /v1/health`
```json
{ "status": "ok", "api_version": "v1", "postgres": "up|degraded", "redis": "up|degraded" }
```
→ Drives the header status pill ("Live" if `status === "ok"`, else "Offline").

### 8.2 `GET /v1/stats`
```json
{
  "kb_fact_check_count": 1684,
  "fact_checker_orgs": ["AltNews", "BOOM Live", "Factly", "Vishvas News", "Newschecker", "Fact Crescendo"],
  "fact_checker_feed_count": 14,
  "total_registered_sources": 35,
  "total_rss_feeds": 32,
  "fusion_weights": {
    "content": 0.35, "temporal": 0.20,
    "source_credibility": 0.30, "cross_source_disagreement": 0.15
  },
  "thresholds": { "fake": 0.6, "real": 0.35 },
  "api_version": "v1"
}
```

### 8.3 `POST /v1/check` — request
```json
{ "text": "<claim, 10..5000 chars>", "url": null, "lang": "hi" }
```
`lang` optional (auto-detect hint). Returns a PublicVerdict (below).

### 8.4 `GET /v1/stories/top?n=20&lang=en&debug=false`
```json
{ "stories": [ <PublicVerdict>, ... ], "count": 20, "api_version": "v1" }
```

### 8.5 `GET /v1/stories/{story_id}?debug=false`
Returns a single PublicVerdict.

### 8.6 PublicVerdict (the universal verdict shape)
```json
{
  "id": "a1b2c3d4e5f60708",
  "headline": "<the claim text / story title>",
  "label": "FAKE | REAL | UNVERIFIED",
  "confidence": 0.71,
  "language": "en",
  "coverage_warning": "Limited fact-checker coverage in this language. This verdict relies on weaker signals and has reduced confidence.",
  "explanation": "<human-readable, grounded in the final label>",
  "sources": [ { "name": "AltNews", "tier": 0 } ],
  "checked_at": "2026-08-18T12:34:56+00:00",
  "fact_check_source": "Vishvas News",
  "fact_check_url": "https://...",
  "fact_check_title": "...",
  "fact_check_similarity": 0.62,
  "fact_check_date": "2018-05-01T00:00:00+00:00",
  "fact_check_age_days": 3140,
  "fact_check_relevance": "related",
  "api_version": "v1",
  "tgnn_score": 0.0,
  "virality_score": 0.0,
  "cib_detected": false,
  "actor_cluster_id": "abc123",
  "score_breakdown": null
}
```
- `coverage_warning` null when coverage is strong; else one of two canned strings ("weak" / "none").
- `score_breakdown` present **only** when `debug=true` — Evaluator mode:
```json
{
  "final_score": 0.71, "content_score": 0.9, "temporal_score": 0.0,
  "source_score": 0.7, "cross_source_score": 0.0,
  "rag_language_coverage": "strong|partial|weak|none",
  "fact_checker_verdict": "FAKE|REAL|null",
  "rag_verdict": "FAKE|REAL|null",
  "rag_confidence": 0.8,
  "debug_explanation": "<multiline technical trace>"
}
```
- `sources` never exposes internal keys — only `name` + `tier`.

### 8.7 Verdict semantics (must be reflected in UI)
| Condition | Label |
|-----------|-------|
| `final_score >= 0.60` (and not held by source gate) | FAKE |
| `final_score <= 0.35` | REAL |
| otherwise | UNVERIFIED |
| High-risk story (score ≥ 0.60) with **no Tier-1 confirmation** | held at UNVERIFIED ("FAKE label withheld pending verification") |
| Tier 0 fact-checker verdict | hard overrides (FAKE floor 0.85 / REAL ceiling 0.25) |
| Confident RAG verdict alone | may clear threshold (FAKE floor 0.65 / REAL ceiling 0.30) |
| `confidence = abs(final_score - 0.5) * 2 * coverage_multiplier` | 0 (uncertain) … 1 (certain); coverage multiplier: strong 1.0, partial 0.9, weak 0.75, none 0.6 |

---

## 9. States: Loading / Empty / Error / Analyzing

Every data region must define all four states:

| State | Where | UI |
|-------|-------|----|
| **Checking** | Header status pill | neutral "…" pill until `/v1/health` resolves |
| **Analyzing** | Checker form | staged narration panel + 4-step progress bar (≥1.6s minimum display) |
| **Loading** | Story feeds | skeleton shimmer rows (or "Loading…" minimal fallback); prefer skeletons matching card height |
| **Empty** | Story feeds | "Nothing checked yet in this language." / dashboard: "No stories yet. Run `python run.py --seed-demo` to populate demo data." |
| **Error (form)** | Checker | inline red line: "Please enter at least 10 characters." or `{detail}` from API |
| **Error (network)** | Any fetch | `null` response → show unavailable copy, e.g. "Stats unavailable — API unreachable." / dashboard: "Cannot reach API. Start the backend: `python run.py`" |
| **Server down** | Check result | "Could not reach the server. Is the API running?" / "Something went wrong." |
| **Debug off** | score fields | `score_breakdown` absent → DebugBlock hidden entirely |

---

## 10. Design System: Color, Typography, Shape, Space

### 10.1 Current tokens (the redesign must improve, but keep the semantic meaning)

Current (dark):
```
--bg: #0a0c12            near-black canvas
--bg-elevated: #12151e   cards
--bg-elevated-2: #171b27  nested surfaces
--ink: #f3f5fb           primary text
--ink-soft: #a6acc0      secondary text
--ink-faint: #6b7284     tertiary/metadata
--accent-1: #7c6bff      violet
--accent-2: #22d3ee      cyan
--fake: #fb5675          rose-red
--real: #2fd881          green
--unverified: #ffb84d    amber
--radius: 20px  --radius-sm: 12px
```

### 10.2 Recommended redesign tokens (premium, trust-first, modern-dark)

**Atmosphere:** "A calm verification lab after dark — deep ink surfaces, precise typography, one confident accent, and verdict colors that read like a traffic light. Dense enough to feel technical, spacious enough to feel trustworthy."

- **Canvas / Page bg:** Deep Ink `#0B0E14` (off-black with blue undertone — never pure `#000`).
- **Surface (cards):** `#12161F`.
- **Surface raised (inset/nested):** `#181D29`.
- **Border hairline:** `rgba(255,255,255,0.08)` for cards; `rgba(255,255,255,0.05)` for section dividers.
- **Primary text:** `#F4F6FB`.
- **Secondary text:** `#A7AFC2`.
- **Tertiary/meta text:** `#6E7689`.
- **Accent (exactly ONE):** **Signal Cyan** `#22D3EE` (current `--accent-2`) — use it as THE brand accent for CTAs, active states, focus rings, links, the "true" emphasized word, key numbers. Keep saturation ≤ 60%. Optional secondary neutral emphasis: **Soft Violet** `#7C6BFF` (current `--accent-1`) allowed ONLY as the brand-mark/eyebrow gradient accent, never as a competing CTA color. Do NOT add a third accent.
- **Verdict semantics (color = meaning):**
  - **FAKE — Alert Red** `#FB5675` (text), tinted bg `rgba(251,86,117,0.12)`, border `rgba(251,86,117,0.35)`.
  - **REAL — Verified Green** `#2FD881` (text), bg `rgba(47,216,129,0.12)`, border `rgba(47,216,129,0.35)`.
  - **UNVERIFIED — Caution Amber** `#FFB84D` (text), bg `rgba(255,184,77,0.12)`, border `rgba(255,184,77,0.35)`.
  - Dashboard equivalents: FAKE `#DC2626`, REAL `#059669`, UNVERIFIED `#D97706`.

**Typography (interfaces — dashboard/software: sans-serif only, serif BANNED):**
- **Display/Headlines:** `Geist` (or `Satoshi`, `Outfit`, `Space Grotesk` as alternatives) — track-tight (`tracking-tight`/`-0.02em`), extrabold, hierarchy via weight + color, not size alone. Scale: H1 `clamp(32px, 5vw, 52px)`, H2 `clamp(24px, 3.4vw, 32px)`, H3 18px.
- **Body:** same sans, relaxed leading (1.6), max-width ~65ch, secondary color.
- **Mono (numbers, formula, code, debug, timestamps, metrics):** `Geist Mono` / `JetBrains Mono` — all numeric metrics (scores, counts, percentages, the fusion formula, `debug_explanation`) use mono.
- **Current font is Inter** (loaded via Google Fonts). The redesign should move to a more distinctive face (Geist/Outfit/Satoshi) and self-host via `@font-face` rather than a Google Fonts `<link>`.
- **Language support is CRITICAL:** text arrives in 9 scripts — Devanagari (Hindi), Bengali, Tamil, Telugu, Gujarati, Gurmukhi (Punjabi) + Latin (English, Hinglish). The font stack MUST include Noto Sans per script (see current `--font` stack) so Devanagari/Bengali/Tamil/etc. render cleanly. Test with the Hindi example claim and a Tamil story.
- **Emphasis rule:** emphasize one word in a headline via **italic or bold of the same font family** (the "true" in "…is true?" uses the gradient accent — keep that signature).

**Shape (one radius scale, consistent):**
- Cards: 16–20px radius. Buttons/pills: full-pill (999px). Inputs: 10–12px. Badges/chips: full-pill. Tables: minimal rounding on container if any. Document and follow exactly one scale.

**Space:**
- Section vertical padding: `clamp(48px, 8vw, 80px)`. Container max-width 900px (public site) / 960px (evaluator); wrap padding `0 24px` desktop, `0 18px` mobile. Card grid gaps 12–18px.

### 10.3 Light/dark
- **Current product is dark-only.** Recommendation: keep dark as the default (the product is a monitoring/verification console), but if a light mode is added, maintain identical semantic tokens and AA contrast. Do not ship a light mode that loses the verdict color meaning. If the reference image is light, honor it but preserve accent + verdict semantics.

---

## 11. Layout & Responsive Rules

- **Grid over flex-math:** use CSS Grid for multi-column layouts; never `calc(33% - 1rem)` hacks. Public site content is single-column stacked sections; evaluator uses a 4-col stat grid and a 5-col score grid via `repeat(auto-fit, minmax(...))`.
- **Mobile-first collapse (< 768px):** every multi-column region collapses to one column — checker form select goes full width, stat grids stack, story summaries wrap, sidebar becomes a top block (Streamlit handles this natively). No horizontal scroll, ever.
- **Hero fits the initial viewport** on desktop: headline ≤2 lines, sub ≤20 words/≤4 lines, CTA visible without scrolling. Top padding cap ~6rem.
- **Sticky header** ≤72px with backdrop blur.
- **Full-height sections:** use `min-h-[100dvh]` semantics (never `h-screen` — iOS address-bar jump).
- **Breakpoints:** 640 / 768 / 1024 / 1280. Touch targets ≥44px. Body text min 14–16px.

---

## 12. Motion & Interaction

- **Default engine:** CSS transitions + spring physics for interactive elements (`transform`, `opacity` ONLY — never `top/left/width/height`).
- **Signature micro-interaction (must keep):** the 4-stage analyzing narration with bouncing dots + progress bar in the checker hero. It is the product's emotional centerpiece — polish it, don't remove it.
- **Staged reveals:** fade-up entrance (`opacity 0 → 1`, `translateY(14px)`) for hero and results (current `.fade-in`, 0.5s cubic-bezier(0.16,1,0.3,1)). Cascade (stagger ~60–90ms) for story-card lists instead of mounting all at once.
- **Perpetual micro-interaction:** the "Live" status dot pulse (2s loop) — keep; it's the one always-on animation and it's meaningful.
- **Hover/active:** buttons lift 1px / press 1px. Cards lift 2–3px on hover with accent border tint. Nothing else should animate continuously.
- **Motion honesty:** `MOTION_INTENSITY` is ~5 — restrained. Honor `prefers-reduced-motion`: collapse all loops/transforms to static.
- **Scroll:** no scroll-hijacking, no parallax, no horizontal pan. Smooth-scroll anchor navigation is fine.

---

## 13. Anti-Patterns (Banned)

1. **No emojis** in the React redesign — replace `✕ ✓ ? 🔍 📚 🌐 ⚖️ →` with proper SVG icon components (one icon family: Phosphor / Tabler / Radix; single strokeWidth). The Streamlit dashboard currently uses emoji (`🛡️ 🔴 🟢 🟡 🌐 ⚠️ 🧭 🔍 📰 📭 🔌 ✏️ 🚨 ✅`) — they may stay only if the redesign does not cover Streamlit; otherwise swap for a consistent treatment.
2. **No `Inter`** as the hero font (allowed only as neutral fallback for accessibility-constrained contexts).
3. **No generic serif** (`Times New Roman`, `Georgia`, `Garamond`, `Playfair`) anywhere — software/dashboard surfaces are sans-serif. (Current evidence-block title uses `font-style: italic` on a sans — that's fine.)
4. **No pure black `#000000`** — use Deep Ink `#0B0E14`.
5. **No neon/outer glow** shadows, no purple button glow (current `box-shadow: 0 0 24px rgba(124,107,255,0.4)` on the brand mark and gradient buttons must be softened/removed).
6. **No oversaturated accents** — the violet `#7C6BFF` gradient CTA (`--accent-grad`) should be reconsidered; the redesign uses **one** cyan accent for CTAs.
7. **No excessive gradient text** — the one exception is the hero "true" word (signature).
8. **No custom mouse cursors.**
9. **No overlapping elements / absolute-positioned stacking** — every element in its own spatial zone.
10. **No generic AI copy** — no "Elevate", "Seamless", "Next-Gen", "Unleash"; no filler "Scroll to explore". Keep the existing honest, plain-spoken copy verbatim (it's good and on-brand).
11. **No fake numbers** — the platform shows real stats (`kb_fact_check_count`, weights, scores). Never invent `99.99%`.
12. **No 3-column equal feature cards as default** — the "How this works" trio is acceptable (3 distinct real points), but vary the composition if it looks templated.
13. **No 6-line wraps / 4-line hero headlines.**
14. **No two CTAs with the same intent** on one page.
15. **No broken images / dead links** — no Unsplash placeholders; use inline SVG or generated visuals.
16. **No centered-hero default** if variance > 4 — but the checker is a centered form-led hero, which is correct for a trust/utility product (documented exception).
17. **No `h-screen`; no horizontal scroll on mobile; no em-dash bullets** in body copy (existing copy uses em-dashes in prose — acceptable, but don't add more).
18. **No mixing icon families; no hand-rolled SVG icon paths** — use an installed icon library.
19. **No mixed warm/cool gray palettes** — stay consistent blue-tinted ink.
20. **Preserve honest copy**: never change verdict labels, thresholds, or coverage warnings in the redesign; they are product semantics, not UI decoration.

---

## 14. How to Apply a Reference Image

When redesigning from a reference image, treat it as the **aesthetic north star** but map it onto this spec:

1. **Extract the reference's design language** — its palette, type scale, spacing rhythm, card treatment, radius, shadow, and motion feel. If the reference has a light theme, translate tokens to the §10.2 system while keeping verdict colors legible.
2. **Map reference components to real slots** — don't invent screens. Use §3–§6 to know exactly which surfaces exist. Every reference pattern must attach to a real component: header, checker form, analyzing panel, verdict card, story card, stat grid, tier table, DebugBlock, dashboard sidebar/tabs.
3. **Preserve semantics over style** — verdict colors, coverage warnings, thresholds, the staged analyzing narration, and all copy are fixed. Style anything else.
4. **Produce one coherent system** — one palette, one radius scale, one font family (+ mono), one icon family, one motion language across ALL surfaces (§4, §5, §6) so the product feels like one product.
5. **Deliverables expected:**
   - Full design token sheet (colors, type, spacing, radius, icons) in §10.2 format.
   - Redesigned screens for: public site (header, hero+form, analyzing state, verdict card, story feed, how-it-works, footer), evaluator (stats, model, checker, debug list), dashboard (sidebar, 3 tabs) — each in desktop + mobile.
   - Component spec deltas (what changed vs §7).
   - Implementation guidance (which CSS tokens map to the current `index.css` / `App.css` / `EvaluatorApp.css` variables so the team can apply the design without touching backend or copy).

---

> **End of design spec.** Redesigners: if anything here is ambiguous, ask before inventing — the platform's honest-copy and semantics contract (§13.20, §8.7) must never be violated.