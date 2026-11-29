/* NetSentry — Unified Client API */
const API_KEY = "demo-key-2026";

const VERDICT_COPY = {
  FAKE: { label: "Likely False", icon: "🚫", class: "bg-error/10 text-error border-error group-hover:bg-error group-hover:text-on-error" },
  REAL: { label: "Likely True", icon: "✅", class: "bg-bg-sage/20 text-bg-sage border-bg-sage group-hover:bg-bg-sage group-hover:text-on-primary" },
  UNVERIFIED: { label: "Not Enough Evidence", icon: "❔", class: "bg-outline/10 text-outline border-outline group-hover:bg-surface group-hover:text-primary" },
};

async function apiGet(path, params) {
  const url = new URL(path, window.location.origin);
  if (params) Object.entries(params).forEach(([k, v]) => v !== undefined && v !== "" && url.searchParams.set(k, v));
  try {
    const r = await fetch(url, { headers: { "X-API-Key": API_KEY } });
    if (!r.ok) return null;
    return await r.json();
  } catch {
    return null;
  }
}

async function apiPost(path, body, params) {
  const url = new URL(path, window.location.origin);
  if (params) Object.entries(params).forEach(([k, v]) => v !== undefined && v !== "" && url.searchParams.set(k, v));
  try {
    const r = await fetch(url, {
      method: "POST",
      headers: { "X-API-Key": API_KEY, "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!r.ok) return { error: (await r.json().catch(() => null))?.detail || "Something went wrong." };
    return { data: await r.json() };
  } catch {
    return { error: "Could not reach the server. Is the API running?" };
  }
}

function escapeHtml(s) {
  const div = document.createElement("div");
  div.textContent = s ?? "";
  return div.innerHTML;
}

/* ---------------- Global: API Status ---------------- */
async function refreshApiStatus() {
  const pillText = document.getElementById("api-status-text");
  if (!pillText) return;
  const health = await apiGet("/v1/health");
  if (health && health.status === "ok") {
    pillText.textContent = "ONLINE";
    pillText.parentElement.classList.add("border-bg-sage", "text-bg-sage");
    pillText.parentElement.classList.remove("border-error", "text-error");
  } else {
    pillText.textContent = "OFFLINE";
    pillText.parentElement.classList.add("border-error", "text-error");
    pillText.parentElement.classList.remove("border-bg-sage", "text-bg-sage");
  }
}

/* ---------------- Global: Mobile Nav Toggle ---------------- */
function initMobileNav() {
  const btn = document.getElementById("menu-btn");
  const nav = document.getElementById("mobile-nav");
  if (!btn || !nav) return;
  btn.addEventListener("click", () => {
    const open = !nav.classList.contains("flex");
    nav.classList.toggle("flex", open);
    nav.classList.toggle("hidden", !open);
  });
  nav.querySelectorAll("a").forEach(a => {
    a.addEventListener("click", () => {
      nav.classList.remove("flex");
      nav.classList.add("hidden");
    });
  });
}

/* ---------------- Global: FAB focuses claim input ---------------- */
function initFabSearch() {
  const fab = document.getElementById("fab-search");
  const input = document.getElementById("claim-input");
  if (!fab || !input) return;
  fab.addEventListener("click", () => {
    input.focus();
    input.scrollIntoView({ behavior: "smooth", block: "center" });
  });
}

/* ---------------- Evaluator: LIVE_STATUS + stats grid ---------------- */
async function initEvaluatorStatus() {
  const liveBtn = document.getElementById("live-status-btn");
  const sysOk = document.getElementById("sys-ok");
  if (liveBtn) {
    liveBtn.addEventListener("click", refreshEvaluatorHealth);
    refreshEvaluatorHealth();
  }
  await loadEvaluatorStats();
}

async function refreshEvaluatorHealth() {
  const sysOk = document.getElementById("sys-ok");
  const liveBtn = document.getElementById("live-status-btn");
  const health = await apiGet("/v1/health");
  if (health && health.status === "ok") {
    if (sysOk) sysOk.textContent = "SYS_OK";
    if (liveBtn) liveBtn.textContent = "LIVE_STATUS";
  } else {
    if (sysOk) sysOk.textContent = "SYS_ERR";
    if (liveBtn) liveBtn.textContent = "STATUS_ERR";
  }
}

async function loadEvaluatorStats() {
  const data = await apiGet("/v1/stats");
  if (!data) return;
  const fmt = n => n == null ? "—" : Number(n).toLocaleString("en-US");
  const set = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  set("stat-total-facts", fmt(data.kb_fact_check_count));
  set("stat-trust-orgs", data.fact_checker_orgs ? String(data.fact_checker_orgs.length) : "—");
  set("stat-live-sources", fmt(data.total_registered_sources));
  set("stat-ingest-stream", fmt(data.total_rss_feeds));
}

/* ---------------- Evaluator: Manual Injection (debug check) ---------------- */
function initInjection() {
  const form = document.getElementById("injection-form");
  const btn = document.getElementById("inject-btn");
  if (!form || !btn) return;

  btn.addEventListener("click", async () => {
    const target = (document.getElementById("inject-target") || {}).value || "";
    const thresholdEl = document.getElementById("inject-threshold");
    const threshold = thresholdEl && thresholdEl.value ? parseFloat(thresholdEl.value) : null;
    const heuristicEl = document.getElementById("inject-heuristic");
    const heuristic = heuristicEl ? heuristicEl.value : "DEFAULT_FUSION";

    if (!target.trim()) {
      alert("Enter a target URI or claim text first.");
      return;
    }
    const btnText = document.getElementById("inject-btn-text");
    btn.disabled = true;
    btnText.textContent = "RUNNING...";
    const params = { debug: true };
    if (heuristic && heuristic !== "DEFAULT_FUSION") params.heuristic = heuristic;
    if (threshold != null && !Number.isNaN(threshold)) params.threshold = threshold;
    const result = await apiPost("/v1/check?debug=true", { text: target.trim() }, params);
    btn.disabled = false;
    btnText.textContent = "EXECUTE_INJECTION";
    if (result.error) {
      alert(result.error);
      return;
    }
    const v = result.data;
    const breakdown = v.score_breakdown || {};
    const lines = [
      `VERDICT: ${v.label} (${Math.round((v.confidence || 0) * 100)}%)`,
      `FINAL: ${breakdown.final_score ?? "—"}  CONTENT: ${breakdown.content_score ?? "—"}`,
      `SOURCE: ${breakdown.source_score ?? "—"}  TEMPORAL: ${breakdown.temporal_score ?? "—"}`,
      `CROSS: ${breakdown.cross_source_score ?? "—"}  RAG: ${breakdown.rag_verdict ?? "—"}`,
    ];
    alert(lines.join("\n"));
  });
}

/* ---------------- Evaluator: Execution logs from /v1/stories/top ---------------- */
async function loadExecutionLogs() {
  const list = document.getElementById("execution-log-list");
  if (!list) return;
  const data = await apiGet("/v1/stories/top", { n: 5 });
  if (!data || !data.stories || !data.stories.length) return;

  const statusFor = label => {
    if (label === "REAL") return { cls: "border-bg-sage text-bg-sage", icon: "check_circle", txt: "VERIFIED" };
    if (label === "FAKE") return { cls: "border-error text-error", icon: "warning", txt: "FLAGGED" };
    return { cls: "border-secondary-container text-secondary-container", icon: "pending_actions", txt: "REVIEW" };
  };

  list.innerHTML = data.stories.slice(0, 5).map((s, i) => {
    const st = statusFor(s.label);
    const score = (s.score_breakdown && s.score_breakdown.final_score != null)
      ? Number(s.score_breakdown.final_score).toFixed(2)
      : (s.confidence != null ? Number(s.confidence).toFixed(2) : "0.00");
    return `
      <div class="list-row group flex flex-col md:flex-row md:items-center justify-between p-4 md:px-8 border-b-[1.5px] border-primary relative overflow-hidden bg-background">
        <div class="flex flex-col md:flex-row md:items-center gap-2 md:gap-8 z-10">
          <span class="font-label-mono text-label-mono w-24">EX_${(9000 + 1 - i)}</span>
          <span class="font-body-md text-body-md truncate max-w-xs md:max-w-md">${escapeHtml(s.headline || "")}</span>
        </div>
        <div class="flex items-center justify-between md:justify-end gap-6 mt-4 md:mt-0 z-10 w-full md:w-auto">
          <span class="font-stat-number text-[24px] leading-none">${score}</span>
          <div class="border-[1.5px] ${st.cls} group-hover:border-on-primary group-hover:text-on-primary px-2 py-1 font-label-mono text-label-mono uppercase flex items-center gap-1 transition-colors">
            <span class="material-symbols-outlined text-[14px]">${st.icon}</span>
            ${st.txt}
          </div>
          <a href="/soon" class="border-[1.5px] border-primary group-hover:border-on-primary group-hover:text-on-primary px-3 py-1 font-label-mono text-label-mono hover:bg-secondary-container hover:text-on-secondary-container hover:border-secondary-container transition-colors ml-4 z-20 hidden md:block">VIEW</a>
        </div>
        <div class="list-row-indicator absolute right-4 top-1/2 -translate-y-1/2 w-3 h-3 bg-secondary-container rounded-full scale-0 transition-transform duration-300 ease-[cubic-bezier(0.85,0,0.15,1)] hidden md:block"></div>
      </div>`;
  }).join("");
}

/* ---------------- Monitoring Dashboard ---------------- */
async function refreshMonitoringHeader() {
  const feed = document.getElementById("feed-status");
  const health = await apiGet("/v1/health");
  if (feed) {
    const ok = health && health.status === "ok";
    feed.textContent = ok ? "LIVE FEED ACTIVE" : "FEED STATUS: DOWN";
    feed.classList.toggle("text-error", !ok);
  }
  // The header counter ("STORIES SCORED") is populated by loadAnalytics().
}

function initMonitoringDashboard() {
  if (document.getElementById("tier-list")) {
    loadAnalytics();
    setInterval(loadAnalytics, 30000);
  }
  const deepBtn = document.getElementById("deep-scan-btn");
  const monInput = document.getElementById("mon-input");
  const monResults = document.getElementById("mon-results");

  // Tabs
  document.querySelectorAll(".mon-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".mon-tab").forEach(t => {
        t.classList.remove("bg-primary", "text-on-primary");
        t.classList.add("text-primary");
      });
      tab.classList.add("bg-primary", "text-on-primary");
      tab.classList.remove("text-primary");
      document.querySelectorAll(".mon-panel").forEach(p => p.classList.add("hidden"));
      const panel = document.getElementById(`tab-${tab.dataset.tab}`);
      if (panel) panel.classList.remove("hidden");
      if (tab.dataset.tab === "checker") {
        const results = document.getElementById("mon-results");
        if (results) results.classList.remove("hidden");
      }
      if (tab.dataset.tab === "flagged") loadFlaggedStories();
      if (tab.dataset.tab === "overview") { loadSystemOverview(); loadAnalytics(); }
    });
  });

  // Deep scan
  if (deepBtn && monInput) {
    deepBtn.addEventListener("click", async () => {
      const text = monInput.value.trim();
      if (text.length < 10) {
        alert("Please enter at least 10 characters.");
        return;
      }
      const langEl = document.getElementById("mon-lang");
      const lang = langEl ? langEl.value : undefined;
      const strictBtnEl = document.getElementById("strict-toggle");
      const strict = strictBtnEl ? strictBtnEl.classList.contains("bg-bg-sage") : false;
      const btnText = document.getElementById("deep-scan-btn-text");
      deepBtn.disabled = true;
      btnText.textContent = "SCANNING...";
      const result = await apiPost("/v1/check", { text, lang }, strict ? { strict: "true" } : undefined);
      deepBtn.disabled = false;
      btnText.textContent = "Initiate Deep Scan";
      if (result.error) {
        if (monResults) monResults.innerHTML = `<div class="text-error font-label-mono uppercase p-4 border border-error">${escapeHtml(result.error)}</div>`;
        return;
      }
      renderMonitorVerdict(result.data);
    });
  }

  // Strict Mode toggle
  const strictBtn = document.getElementById("strict-toggle");
  if (strictBtn) {
    strictBtn.addEventListener("click", () => {
      const dot = strictBtn.querySelector("div");
      const on = !strictBtn.classList.contains("bg-bg-sage");
      strictBtn.classList.toggle("bg-bg-sage", !on);
      strictBtn.classList.toggle("bg-secondary-container", on);
      if (dot) dot.style.right = on ? "3px" : "auto";
    });
  }

  // Ingest_Vol slider → flagged-stories count (live reload on the flagged tab)
  const volEl = document.getElementById("ingest-vol");
  if (volEl) {
    volEl.addEventListener("change", () => {
      const flaggedPanel = document.getElementById("tab-flagged");
      if (flaggedPanel && !flaggedPanel.classList.contains("hidden")) loadFlaggedStories();
    });
  }
}

function renderMonitorVerdict(v) {
  const verdict = document.getElementById("mon-verdict");
  const conf = document.getElementById("mon-confidence");
  const stamp = document.getElementById("mon-timestamp");
  const analysis = document.getElementById("mon-analysis");
  if (verdict) verdict.innerHTML = `${escapeHtml(v.label)}<br/>`;
  if (conf) conf.innerHTML = `${Math.round((v.confidence || 0) * 100)}<span class="text-4xl">%</span>`;
  if (stamp) stamp.textContent = `T_STAMP: ${new Date().toISOString().slice(11, 19)}Z`;
  const signals = document.getElementById("mon-signals");
  if (signals) {
    const tags = [];
    if (v.cib_detected) tags.push("COORDINATED");
    if (v.coverage_warning) tags.push("LOW_COVERAGE");
    if (typeof v.tgnn_score === "number") tags.push(`TEMPORAL_RISK ${v.tgnn_score.toFixed(2)}`);
    signals.textContent = tags.length ? tags.join(" · ") : "NO_FLAGS";
  }
  if (analysis) {
    analysis.innerHTML = `<p><span class="font-label-mono bg-surface-container-high px-1 mr-2">SYS.OUT</span> ${escapeHtml(v.explanation || "")}</p>`;
    if (v.coverage_warning) {
      analysis.innerHTML += `<p class="font-label-mono text-sm border-l-4 border-secondary-container pl-3 py-1 bg-surface-container-high">WARNING: ${escapeHtml(v.coverage_warning)}</p>`;
    }
  }
}

async function loadFlaggedStories() {
  const list = document.getElementById("flagged-list");
  if (!list) return;
  const volEl = document.getElementById("ingest-vol");
  const n = volEl ? Math.max(1, Math.min(100, parseInt(volEl.value, 10) || 10)) : 10;
  const data = await apiGet("/v1/stories/top", { n });
  if (!data || !data.stories || !data.stories.length) {
    list.innerHTML = `<p class="font-label-mono text-label-mono uppercase text-on-surface-variant p-8 text-center">NO_STORIES_FOUND</p>`;
    return;
  }
  list.innerHTML = data.stories.map(s => {
    const copy = VERDICT_COPY[s.label] || VERDICT_COPY.UNVERIFIED;
    return `
      <a href="/evaluator" class="group flex items-center justify-between gap-4 p-4 border-b-[1.5px] border-primary last:border-b-0 hover:bg-primary hover:text-on-primary transition-colors duration-300">
        <div class="flex items-center gap-3 min-w-0">
          <span class="font-label-mono text-label-mono uppercase px-2 py-1 border-[1.5px] whitespace-nowrap ${copy.class}">${copy.label}</span>
          <span class="font-body-md text-body-md truncate">${escapeHtml(s.headline || "")}</span>
        </div>
        <span class="material-symbols-outlined text-sm shrink-0">arrow_forward</span>
      </a>`;
  }).join("");
}

async function loadSystemOverview() {
  const data = await apiGet("/v1/stats");
  if (!data) return;
  const fmt = n => n == null ? "—" : Number(n).toLocaleString("en-US");
  const set = (id, v) => {
    const el = document.getElementById(id);
    if (el) el.textContent = v;
  };
  set("ov-kb", fmt(data.kb_fact_check_count));
  set("ov-orgs", data.fact_checker_orgs ? String(data.fact_checker_orgs.length) : "—");
  set("ov-sources", fmt(data.total_registered_sources));
  set("ov-feeds", fmt(data.total_rss_feeds));
  if (data.fusion_weights) {
    const w = data.fusion_weights;
    set("ov-weights", `CONTENT ${w.content} · SOURCE ${w.source_credibility} · TEMPORAL ${w.temporal} · CROSS ${w.cross_source_disagreement}`);
  }
}

/* ---------------- Live analytics (monitoring) ---------------- */
const TIER_META = [
  { tier: "0", name: "FACT-CHECKERS", note: "AltNews, BOOM, Factly, Vishvas News. Can override a verdict.", cls: "text-bg-sage" },
  { tier: "1", name: "TRUSTED NEWS", note: "Major outlets that confirm high-risk stories.", cls: "text-primary" },
  { tier: "2", name: "REGIONAL / MODERATE", note: "Mainstream and regional-language media; presence & disagreement signal.", cls: "text-primary" },
  { tier: "3", name: "SOCIAL / UNVERIFIED", note: "Forwards, anonymous pages. Highest manipulation risk.", cls: "text-secondary-container" },
];

function barRow(label, value, max, cls) {
  const pct = max ? Math.round((value / max) * 100) : 0;
  return `<div class="flex items-center gap-3">
    <span class="font-label-mono text-label-mono uppercase w-12 shrink-0">${escapeHtml(label)}</span>
    <div class="flex-1 h-3 border-[1.5px] border-primary"><div class="h-full ${cls}" style="width:${pct}%"></div></div>
    <span class="font-label-mono text-label-mono w-10 text-right">${value}</span></div>`;
}

function renderColumns(el, values, colorFor, titleFor) {
  if (!el) return;
  const max = Math.max(1, ...values);
  el.innerHTML = values.map((v, i) =>
    `<div class="flex-1 ${colorFor(i)}" style="height:${Math.max(v ? 4 : 1, Math.round((v / max) * 100))}%" title="${escapeHtml(titleFor(i, v))}"></div>`
  ).join("");
}

async function loadAnalytics() {
  const data = await apiGet("/v1/stats/analytics");
  if (!data) return;
  const set = (id, v) => { const el = document.getElementById(id); if (el) el.textContent = v; };
  const fmt = n => Number(n ?? 0).toLocaleString("en-US");

  set("claims-scanned", fmt(data.total));
  set("an-total", fmt(data.total));
  set("an-fake", fmt(data.by_label.FAKE));
  set("an-cib", fmt(data.coordinated.stories_flagged));
  set("an-await", fmt(data.awaiting_tier1_confirmation));
  const stamp = new Date().toISOString().slice(11, 19) + "Z";
  set("an-updated", `UPDATED ${stamp}`);
  set("sync-stamp", `SYNC ${stamp}`);

  // Sidebar: source mentions per credibility tier
  const tierList = document.getElementById("tier-list");
  if (tierList) {
    const mentions = data.source_mentions_by_tier;
    const max = Math.max(1, ...Object.values(mentions));
    tierList.innerHTML = TIER_META.map(t => `
      <div class="p-6 border-b-[1.5px] border-primary hover:bg-surface-container-high transition-colors cursor-default">
        <div class="flex justify-between items-end mb-2">
          <span class="font-headline-lg-mobile text-3xl leading-none ${t.cls}">T${t.tier}</span>
          <span class="font-label-mono text-label-mono uppercase font-bold ${t.cls}">${t.name}</span>
        </div>
        <div class="font-body-md text-on-surface-variant text-sm mb-4">${t.note}</div>
        <div class="flex justify-between items-center bg-background border-[1.5px] border-primary p-2 relative">
          <span class="font-label-mono text-label-mono uppercase">Mentions</span>
          <span class="font-nav-link text-nav-link">${fmt(mentions[t.tier])}</span>
          <div class="absolute left-0 bottom-0 h-[3px] bg-primary" style="width:${Math.round((mentions[t.tier] / max) * 100)}%"></div>
        </div>
      </div>`).join("");
  }

  // Timeline (stacked by label, colours match verdict chips)
  const tl = document.getElementById("an-timeline");
  if (tl) {
    const max = Math.max(1, ...data.timeline_24h.map(b => b.total));
    tl.innerHTML = data.timeline_24h.map(b => {
      const h = b.total ? Math.max(4, Math.round((b.total / max) * 100)) : 1;
      const seg = (n, cls) => n ? `<div class="${cls}" style="flex:${n}"></div>` : "";
      return `<div class="flex-1 flex flex-col-reverse" style="height:${h}%" title="${b.hour.slice(11, 16)}Z · ${b.total} stories">
        ${seg(b.FAKE, "bg-error")}${seg(b.UNVERIFIED, "bg-outline")}${seg(b.REAL, "bg-bg-sage")}</div>`;
    }).join("");
  }

  // Languages
  const langEl = document.getElementById("an-lang");
  if (langEl) {
    const entries = Object.entries(data.by_language).slice(0, 8);
    const max = Math.max(1, ...entries.map(e => e[1]));
    langEl.innerHTML = entries.length
      ? entries.map(([k, v]) => barRow(k, v, max, "bg-primary")).join("")
      : `<p class="font-label-mono text-label-mono text-on-surface-variant">NO_DATA</p>`;
  }

  // Score distribution
  renderColumns(
    document.getElementById("an-hist"), data.score_histogram,
    i => (i >= 6 ? "bg-error" : i >= 4 ? "bg-outline" : "bg-bg-sage"),
    (i, v) => `${(i / 10).toFixed(1)}–${((i + 1) / 10).toFixed(1)} · ${v}`
  );
}

/* ---------------- Public Site: Check Claim ---------------- */
function initClaimChecker() {
  const btn = document.getElementById("check-btn");
  const input = document.getElementById("claim-input");
  if (!btn || !input) return;

  btn.addEventListener("click", async () => {
    const text = input.value.trim();
    if (text.length < 10) {
      alert("Please enter at least 10 characters.");
      return;
    }
    
    const langSelect = document.getElementById("claim-lang");
    const lang = langSelect ? langSelect.value : "en";
    
    const btnText = document.getElementById("check-btn-text");
    btn.disabled = true;
    btnText.textContent = "PROCESSING...";

    const result = await apiPost("/v1/check", { text, lang });
    
    btn.disabled = false;
    btnText.textContent = "CHECK THIS CLAIM";

    const resSection = document.getElementById("result-section");
    const resContainer = document.getElementById("result-container");
    
    if (result.error) {
      resContainer.innerHTML = `<div class="text-error font-label-mono uppercase p-4 border border-error">${escapeHtml(result.error)}</div>`;
      resSection.classList.remove("hidden");
      return;
    }

    const v = result.data;
    const copy = VERDICT_COPY[v.label] || VERDICT_COPY.UNVERIFIED;
    
    let html = `
      <div class="mb-6 flex gap-4 items-center">
        <span class="font-label-mono uppercase px-3 py-1 border-[1.5px] ${copy.class}">${copy.icon} ${copy.label}</span>
      </div>
      <h3 class="font-headline-lg-mobile md:text-[40px] text-primary uppercase mb-4 leading-tight">${escapeHtml(v.headline)}</h3>
      <p class="font-body-md text-on-surface-variant max-w-3xl mb-6">${escapeHtml(v.explanation)}</p>
    `;
    
    if (v.sources && v.sources.length) {
      html += `<div class="mt-4 border-t-[1.5px] border-primary pt-4"><p class="font-label-mono uppercase text-sm text-on-surface-variant">Sources:</p><ul class="list-disc pl-5 mt-2">`;
      v.sources.forEach(s => {
        html += `<li class="font-body-md text-sm">${escapeHtml(s.name)} (Tier ${s.tier})</li>`;
      });
      html += `</ul></div>`;
    }

    resContainer.innerHTML = html;
    resSection.classList.remove("hidden");
    resSection.scrollIntoView({ behavior: "smooth" });
  });
}

/* ---------------- Public Site: Recent Feed ---------------- */
async function loadRecentPublic() {
  const list = document.getElementById("recent-list");
  if (!list) return;

  const data = await apiGet("/v1/stories/top", { n: 6 });
  if (!data || !data.stories) return;

  list.innerHTML = "";
  data.stories.forEach(story => {
    const copy = VERDICT_COPY[story.label] || VERDICT_COPY.UNVERIFIED;
    const timeAgo = story.checked_at ? "RECENTLY" : "JUST NOW";
    
    const article = document.createElement("a");
    article.href = "/evaluator";
    article.className = "group hover:bg-primary hover:text-on-primary transition-colors duration-300 flex flex-col h-full relative overflow-hidden cursor-pointer " + (story.label === 'REAL' ? 'bg-bg-sage/10' : '');
    article.innerHTML = `
      <div class="absolute right-4 top-1/2 -translate-y-1/2 w-8 h-8 rounded-full bg-secondary-container opacity-0 scale-0 group-hover:opacity-100 group-hover:scale-100 transition-all duration-300 ease-[cubic-bezier(0.85,0,0.15,1)] flex items-center justify-center">
        <span class="material-symbols-outlined text-on-secondary-container text-sm" data-icon="arrow_forward">arrow_forward</span>
      </div>
      <div class="p-6 flex-grow border-b-[1.5px] border-primary group-hover:border-surface transition-colors">
        <div class="flex justify-between items-start mb-6">
          <span class="font-label-mono text-label-mono uppercase px-2 py-1 border-[1.5px] ${copy.class}">${copy.label}</span>
          <span class="font-label-mono text-label-mono text-on-surface-variant group-hover:text-surface-variant">${timeAgo}</span>
        </div>
        <h3 class="font-headline-lg-mobile text-headline-lg-mobile md:text-[32px] md:leading-tight text-primary uppercase group-hover:text-on-primary mb-4">
            ${escapeHtml(story.headline)}
        </h3>
      </div>
      <div class="px-6 py-3 flex justify-between items-center bg-surface-variant/50 group-hover:bg-surface/10 transition-colors">
        <span class="font-label-mono text-label-mono text-on-surface-variant group-hover:text-surface-variant">SYS_ID: #${Math.floor(Math.random()*90000)+10000}</span>
      </div>
    `;
    list.appendChild(article);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  refreshApiStatus();
  initClaimChecker();
  loadRecentPublic();
  initMobileNav();
  initFabSearch();
  initAnimeBackground();
  initEvaluatorStatus();
  initInjection();
  loadExecutionLogs();
  initMonitoringDashboard();
  refreshMonitoringHeader();
});

/* ---------------- Background Animation (Weaverine) ---------------- */
function initAnimeBackground() {
  if (typeof anime === 'undefined') return;

  const grid = document.getElementById("hero-grid");
  if (!grid) return;

  // Clear and populate grid with 72 nodes (12x6)
  grid.innerHTML = "";
  for (let i = 0; i < 72; i++) {
    const square = document.createElement("div");
    square.className = "border-[1px] border-black/20 bg-black/5 w-full h-full origin-center opacity-0 rounded-sm";
    grid.appendChild(square);
  }

  // Staggered matrix scan effect
  anime({
    targets: '#hero-grid div',
    scale: [
      {value: 0.85, easing: 'easeOutSine', duration: 500},
      {value: 1, easing: 'easeInOutQuad', duration: 1500}
    ],
    opacity: [
      {value: 0, duration: 500},
      {value: 0.8, duration: 1500}
    ],
    delay: anime.stagger(150, {grid: [12, 6], from: 'center'}),
    loop: true,
    direction: 'alternate',
    easing: 'easeInOutQuad'
  });
}
