"""
Streamlit evaluation dashboard — a pure CLIENT of the FastAPI backend.

MIGRATION CONTRACT: this file holds ZERO business logic and imports NOTHING
from models/, db/, rag/, or pipeline. It calls the same /v1 endpoints any
external consumer uses. Swapping to React later touches no backend code.

Run:  streamlit run dashboard/streamlit_app.py
Env:  API_BASE_URL (default http://localhost:8000), API_MASTER_KEY
"""

from __future__ import annotations

import os

import requests
import streamlit as st
import plotly.graph_objects as go

API_BASE = os.getenv("API_BASE_URL", "http://localhost:8000")
API_KEY = os.getenv("API_MASTER_KEY", "demo-key-2026")

st.set_page_config(
    page_title="India Fake News Detection Platform",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

LANG_NAMES = {
    "en": "English", "hi": "Hindi", "hi-Latn": "Hinglish", "bn": "Bengali",
    "ta": "Tamil", "te": "Telugu", "mr": "Marathi", "gu": "Gujarati", "pa": "Punjabi",
}
TIER_LABELS = {0: "Fact-checker", 1: "High credibility", 2: "Moderate", 3: "Social / Unverified"}


# ---------------------------------------------------------------------------
# API helpers
# ---------------------------------------------------------------------------

def api_get(path, params=None):
    try:
        r = requests.get(f"{API_BASE}{path}", params=params,
                         headers={"X-API-Key": API_KEY}, timeout=15)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def api_post(path, body, params=None):
    try:
        r = requests.post(f"{API_BASE}{path}", json=body, params=params,
                          headers={"X-API-Key": API_KEY}, timeout=30)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Plotly charts
# ---------------------------------------------------------------------------

def make_gauge(value, label):
    colors = {"FAKE": "#DC2626", "UNVERIFIED": "#D97706", "REAL": "#059669"}
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value * 100,
        number={"suffix": "%", "font": {"size": 36, "color": "white"}},
        title={"text": "Confidence", "font": {"size": 14, "color": "#9CA3AF"}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 0, "tickcolor": "#1F2937",
                     "tickfont": {"size": 9, "color": "#6B7280"}},
            "bar": {"color": colors.get(label, "#6B7280"), "thickness": 0.8},
            "bgcolor": "#1F2937",
            "borderwidth": 0,
        },
    ))
    fig.update_layout(
        height=200, margin=dict(t=40, b=0, l=20, r=20),
        paper_bgcolor="rgba(0,0,0,0)", font={"color": "white"},
    )
    return fig


def make_donut(fake, unverified, real):
    fig = go.Figure(go.Pie(
        values=[fake, unverified, real],
        labels=["Fake", "Unverified", "Real"],
        marker={"colors": ["#DC2626", "#D97706", "#059669"]},
        hole=0.65,
        textinfo="value",
        textfont={"size": 16, "color": "white"},
        hoverinfo="label+value",
    ))
    fig.update_layout(
        height=220, margin=dict(t=10, b=10, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(font=dict(color="white", size=11), orientation="h",
                    yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        showlegend=True,
    )
    return fig


def virality_badge(value):
    if value is None:
        return "Unknown", "#6B7280"
    if value >= 0.67:
        return "High", "#DC2626"
    if value >= 0.34:
        return "Medium", "#D97706"
    return "Low", "#059669"


# ===========================================================================
# PAGE
# ===========================================================================

stats = api_get("/v1/stats")
kb_count = stats.get("kb_fact_check_count") if stats else None
fc_orgs = stats.get("fact_checker_orgs", []) if stats else []

# --- Sidebar ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/verified-badge.png", width=48)
    st.title("Controls")

    n = st.slider("Stories to show", 5, 50, 20)
    lang = st.selectbox(
        "Language",
        ["all"] + list(LANG_NAMES.keys()),
        format_func=lambda k: "All" if k == "all" else LANG_NAMES.get(k, k),
    )
    debug_mode = st.toggle("Evaluator mode", value=False,
                           help="Shows internal score breakdown on each verdict")

    st.divider()
    st.caption("**Signals used:**")
    st.caption("1. RAG fact-checker knowledge base")
    st.caption("2. Source credibility (4-tier)")
    st.caption("3. Temporal spread analysis")
    st.caption("4. Cross-source disagreement")
    st.divider()
    fc_count = len(fc_orgs) if fc_orgs else 4
    st.caption(f"9 Indian languages · {fc_count} fact-checkers · IT Rules 2021 compliant")

# --- Header ---
tcol1, tcol2 = st.columns([3, 1])
with tcol1:
    st.markdown("# 🛡️ India Fake News Detection Platform")
    kb_caption = f"{kb_count:,}+ indexed fact-checks" if kb_count else "fact-checker knowledge base"
    st.caption(f"Multilingual veracity detection · Real-time fact-checking · {kb_caption}")
with tcol2:
    health = api_get("/v1/health")
    if health:
        st.metric("API Status", "Online" if health["status"] == "ok" else "Error")

# --- Tabs ---
tab_checker, tab_stories, tab_overview = st.tabs(
    ["🔍 **Claim Checker**", "📰 **Flagged Stories**", "🧭 **System Overview**"]
)


# ===========================================================================
# TAB 1: CLAIM CHECKER
# ===========================================================================

with tab_checker:
    st.markdown("")
    st.markdown("Submit any claim, WhatsApp forward, or news headline for real-time verification.")

    with st.form("check_form"):
        claim_text = st.text_area(
            "Claim text",
            height=100,
            placeholder="Type or paste a claim here...\n\nExamples:\n• PM Modi announced free laptops for all students\n• चुनाव में EVM हैक होने का वीडियो वायरल\n• Vaccine causes 5G microchip implant",
        )
        fcol1, fcol2 = st.columns([3, 1])
        with fcol1:
            submitted = st.form_submit_button("Verify Claim", type="primary", use_container_width=True)
        with fcol2:
            claim_lang = st.selectbox(
                "Language hint",
                ["auto"] + list(LANG_NAMES.keys()),
                format_func=lambda k: "Auto" if k == "auto" else LANG_NAMES.get(k, k),
                label_visibility="collapsed",
            )

    if submitted and claim_text.strip():
        params = {"debug": "true"} if debug_mode else None
        body = {"text": claim_text.strip()}
        if claim_lang != "auto":
            body["lang"] = claim_lang

        with st.spinner("Analyzing..."):
            v = api_post("/v1/check", body, params=params)

        if v:
            st.markdown("---")
            label = v["label"]
            lang_name = LANG_NAMES.get(v.get("language", ""), v.get("language", "en"))

            # Result row
            r1, r2 = st.columns([2, 1])

            with r1:
                if label == "FAKE":
                    st.error(f"### 🔴 FAKE", icon="🚨")
                elif label == "REAL":
                    st.success(f"### 🟢 REAL", icon="✅")
                else:
                    st.warning(f"### 🟡 UNVERIFIED", icon="⚠️")

                st.markdown(f"**{v['headline']}**")
                st.markdown(v["explanation"])

                if v.get("coverage_warning"):
                    st.info(v["coverage_warning"], icon="🌐")

                # Meta
                src_text = " · ".join(
                    f"**{s['name']}** (T{s['tier']})" for s in v.get("sources", [])
                )
                if src_text:
                    st.markdown(f"Sources: {src_text}")
                st.caption(f"Language: {lang_name} · Checked: {v.get('checked_at', '')[:19]}")

                virality_label, virality_color = virality_badge(v.get("virality_score"))
                sig1, sig2, sig3 = st.columns(3)
                sig1.metric("Temporal Risk", f"{(v.get('tgnn_score') or 0.0):.2f}")
                sig2.metric("Virality", virality_label)
                sig3.metric("Coordination", "Detected" if v.get("cib_detected") else "None")
                sig2.markdown(
                    f"<span style='color:{virality_color};font-weight:600'>Virality class: {virality_label}</span>",
                    unsafe_allow_html=True,
                )
                if v.get("cib_detected"):
                    st.warning("CIB Detected: coordinated amplification signals found.", icon="🧭")
                    with st.expander("Actor Cluster Details"):
                        st.write(f"Cluster ID: {v.get('actor_cluster_id') or 'N/A'}")

            with r2:
                st.plotly_chart(make_gauge(v["confidence"], label),
                                use_container_width=True, key="cg")

            # Debug
            if debug_mode and v.get("score_breakdown"):
                sb = v["score_breakdown"]
                with st.expander("Score Breakdown"):
                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("Final", f"{sb['final_score']:.3f}")
                    c2.metric("Content", f"{sb['content_score']:.3f}")
                    c3.metric("Temporal", f"{sb['temporal_score']:.3f}")
                    c4.metric("Source", f"{sb['source_score']:.3f}")
                    c5.metric("Cross-src", f"{sb['cross_source_score']:.3f}")
                    st.caption(f"RAG coverage: {sb.get('rag_language_coverage','—')} · "
                               f"RAG verdict: {sb.get('rag_verdict') or '—'} · "
                               f"Fact-checker: {sb.get('fact_checker_verdict') or '—'}")
                    if sb.get("debug_explanation"):
                        st.code(sb["debug_explanation"])

    elif submitted:
        st.warning("Enter at least 10 characters.", icon="✏️")


# ===========================================================================
# TAB 2: FLAGGED STORIES
# ===========================================================================

with tab_stories:
    params = {"n": n}
    if lang != "all":
        params["lang"] = lang
    if debug_mode:
        params["debug"] = "true"

    data = api_get("/v1/stories/top", params)

    if data and data["stories"]:
        stories = data["stories"]
        fake_n = sum(1 for s in stories if s["label"] == "FAKE")
        unv_n = sum(1 for s in stories if s["label"] == "UNVERIFIED")
        real_n = sum(1 for s in stories if s["label"] == "REAL")
        avg_c = sum(s["confidence"] for s in stories) / len(stories)

        # Overview row
        st.markdown("")
        ov1, ov2, ov3 = st.columns([1, 1, 2])

        with ov1:
            with st.container(border=True):
                st.metric("Total Stories", len(stories))
                st.metric("Avg Confidence", f"{avg_c:.0%}")

        with ov2:
            st.plotly_chart(make_donut(fake_n, unv_n, real_n),
                            use_container_width=True, key="donut")

        with ov3:
            with st.container(border=True):
                st.markdown("**Detection Coverage**")
                cov_col1, cov_col2 = st.columns(2)
                langs_seen = set(s.get("language", "en") for s in stories)
                with cov_col1:
                    st.metric("Languages detected", len(langs_seen))
                    st.caption(", ".join(LANG_NAMES.get(l, l) for l in sorted(langs_seen)))
                with cov_col2:
                    all_sources = set()
                    for s in stories:
                        for src in s.get("sources", []):
                            all_sources.add(src.get("name", ""))
                    st.metric("Sources involved", len(all_sources))
                    st.caption(", ".join(sorted(all_sources)[:5]) + ("..." if len(all_sources) > 5 else ""))

        st.markdown("---")

        # Story list
        for i, story in enumerate(stories):
            label = story["label"]
            lang_name = LANG_NAMES.get(story.get("language", "en"), story.get("language", "en"))
            checked = story.get("checked_at", "")[:16].replace("T", " ")

            with st.container(border=True):
                # Header row
                hc1, hc2, hc3, hc4 = st.columns([3, 1, 1, 1])
                with hc1:
                    if label == "FAKE":
                        st.markdown(f"🔴 **FAKE**")
                    elif label == "REAL":
                        st.markdown(f"🟢 **REAL**")
                    else:
                        st.markdown(f"🟡 **UNVERIFIED**")
                with hc2:
                    st.metric("Confidence", f"{story['confidence']:.0%}", label_visibility="collapsed")
                with hc3:
                    st.caption(f"**{lang_name}**")
                with hc4:
                    st.caption(checked)

                # Content
                st.markdown(f"**{story['headline'][:200]}**")
                st.caption(story["explanation"])

                virality_label, virality_color = virality_badge(story.get("virality_score"))
                vc1, vc2, vc3 = st.columns(3)
                vc1.metric("Temporal Risk", f"{(story.get('tgnn_score') or 0.0):.2f}")
                vc2.metric("Virality", virality_label)
                vc3.metric("CIB", "Detected" if story.get("cib_detected") else "None")
                vc2.markdown(
                    f"<span style='color:{virality_color};font-weight:600'>Virality class: {virality_label}</span>",
                    unsafe_allow_html=True,
                )
                if story.get("cib_detected"):
                    st.warning("CIB Detected for this story.", icon="🧭")
                    with st.expander("Actor Cluster Details"):
                        st.write(f"Cluster ID: {story.get('actor_cluster_id') or 'N/A'}")

                if story.get("coverage_warning"):
                    st.warning(story["coverage_warning"], icon="🌐")

                # Sources
                sources = story.get("sources", [])
                if sources:
                    src_parts = []
                    for s in sources:
                        t = s.get("tier", 3)
                        src_parts.append(f"`{s.get('name','')}` T{t}")
                    st.markdown(" · ".join(src_parts))

                # Debug
                if debug_mode and story.get("score_breakdown"):
                    sb = story["score_breakdown"]
                    with st.expander("Score Breakdown"):
                        dc1, dc2, dc3, dc4, dc5 = st.columns(5)
                        dc1.metric("Final", f"{sb['final_score']:.3f}")
                        dc2.metric("Content", f"{sb['content_score']:.3f}")
                        dc3.metric("Temporal", f"{sb['temporal_score']:.3f}")
                        dc4.metric("Source", f"{sb['source_score']:.3f}")
                        dc5.metric("Cross-src", f"{sb['cross_source_score']:.3f}")
                        if sb.get("debug_explanation"):
                            st.code(sb["debug_explanation"])

    elif data:
        st.info("No stories yet. Run `python run.py --seed-demo` to populate demo data.", icon="📭")
    else:
        st.error("Cannot reach API. Start the backend: `python run.py`", icon="🔌")


# ===========================================================================
# TAB 3: SYSTEM OVERVIEW
# ===========================================================================

with tab_overview:
    st.markdown("")
    st.markdown(
        "How the platform turns a claim into a verdict — architecture, scoring, "
        "and the design decisions specific to India's information ecosystem."
    )

    # --- Live KB stats ---
    st.markdown("### Knowledge base")
    kc1, kc2, kc3 = st.columns(3)
    kc1.metric("Indexed fact-checks", f"{kb_count:,}" if kb_count else "—")
    kc2.metric("Fact-checker orgs (Tier 0)", len(fc_orgs) if fc_orgs else "—")
    kc3.metric("Total registered sources", stats.get("total_registered_sources", "—") if stats else "—")
    if fc_orgs:
        st.caption("Tier 0 (hard-override) sources: " + ", ".join(fc_orgs))
    if not stats:
        st.warning("Live stats unavailable — API unreachable.", icon="🔌")

    st.markdown("---")

    # --- Architecture ---
    st.markdown("### Architecture")
    st.markdown(
        "One FastAPI backend is the single source of truth for **three consumption "
        "surfaces** — this dashboard, a public REST API, and an embeddable widget. "
        "No business logic lives in any client; this dashboard only calls the same "
        "`/v1/*` endpoints any external consumer would use."
    )

    st.markdown("### Four detection signals")
    weights = stats.get("fusion_weights") if stats else None
    if weights:
        wc1, wc2, wc3, wc4 = st.columns(4)
        wc1.metric("Content", f"{weights['content']:.0%}")
        wc2.metric("Temporal spread", f"{weights['temporal']:.0%}")
        wc3.metric("Source credibility", f"{weights['source_credibility']:.0%}")
        wc4.metric("Cross-source", f"{weights['cross_source_disagreement']:.0%}")
        st.caption(
            "fake_score = 0.35×content + 0.20×temporal + 0.30×source + 0.15×cross-source "
            "— weights are frozen by design, not tuned per-claim."
        )
    else:
        st.caption("Content · Temporal spread · Source credibility · Cross-source disagreement")

    st.markdown("### Source credibility — 4 tiers")
    st.markdown(
        "| Tier | Meaning | Example |\n"
        "|---|---|---|\n"
        "| **0** | Fact-checkers — **hard-override** the score | AltNews, BOOM, Factly, Vishvas |\n"
        "| **1** | High-credibility news | The Hindu, NDTV, Indian Express |\n"
        "| **1.5** | Government fact-check — signal only, **never** a hard override | PIB Fact Check |\n"
        "| **2** | Moderate / regional-language press | Anandabazar, Thinanthi, Eenadu |\n"
        "| **3** | Low credibility / social | WhatsApp forwards, unverified social |\n"
    )

    st.markdown("### Weak-language honesty")
    st.markdown(
        "Bengali, Tamil, Marathi, Gujarati, and Punjabi have few strong fact-checkers. "
        "Every verdict carries a `rag_language_coverage` grade (**strong / partial / weak / "
        "none**) and confidence is penalized accordingly — a **FAKE** label is never assigned "
        "on RAG evidence alone when coverage is weak. The public API surfaces this as a "
        "`coverage_warning` field rather than presenting a falsely confident verdict."
    )

    st.markdown("### Source gate")
    st.markdown(
        "A high-risk story (score ≥ 0.60) with **no Tier-1 confirmation** is held at "
        "**UNVERIFIED** rather than labeled FAKE, and is rechecked every 30 minutes for up "
        "to 2 hours awaiting independent confirmation — a deliberate brake against "
        "false positives on fast-moving claims."
    )

    st.markdown("### Compliance")
    st.markdown(
        "All API requests are written to an audit log per **IT Rules 2021**. Public "
        "responses never leak internal score breakdowns — those are only visible in "
        "Evaluator mode, which mirrors an internal/debug view of the same verdict."
    )

    st.markdown("### Known scope decisions")
    st.markdown(
        "- **WhatsApp** is India's #1 misinformation vector but has no public API — "
        "acknowledged blind spot, never claimed as covered.\n"
        "- **Twitter/X** API is paid; out of scope for a zero-budget student deployment.\n"
        "- **Telegram** monitor is built and ready, currently blocked by an India-wide "
        "access restriction.\n"
        "- **Koo** shut down in 2024; **ShareChat/Facebook** have no workable free APIs."
    )
