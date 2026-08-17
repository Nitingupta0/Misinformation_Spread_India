/* Sach Check — pure client of the /v1/* API. No business logic here. */

const API_KEY = "demo-key-2026";

const LANG_NAMES = {
  en: "English", hi: "Hindi", "hi-Latn": "Hinglish", bn: "Bengali",
  ta: "Tamil", te: "Telugu", mr: "Marathi", gu: "Gujarati", pa: "Punjabi",
};

const VERDICT_COPY = {
  FAKE: { label: "Likely False", icon: "🚫" },
  REAL: { label: "Likely True", icon: "✅" },
  UNVERIFIED: { label: "Not Enough Evidence", icon: "❔" },
};

function confidenceWord(confidence) {
  if (confidence >= 0.75) return "High confidence";
  if (confidence >= 0.45) return "Moderate confidence";
  return "Low confidence";
}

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

/* ---------------- Header: API status ---------------- */
async function refreshApiStatus() {
  const pill = document.getElementById("apiStatus");
  const health = await apiGet("/v1/health");
  if (health && health.status === "ok") {
    pill.textContent = "Online";
    pill.className = "api-pill online";
  } else {
    pill.textContent = "Offline";
    pill.className = "api-pill offline";
  }
}

/* ---------------- Claim checker ---------------- */
function renderResult(v) {
  const card = document.getElementById("resultCard");
  const copy = VERDICT_COPY[v.label] || VERDICT_COPY.UNVERIFIED;
  const langName = LANG_NAMES[v.language] || v.language;

  let html = `
    <span class="verdict-badge ${v.label}">${copy.icon} ${copy.label}</span>
    ${v.label !== "UNVERIFIED" ? `<div class="confidence-pill">${confidenceWord(v.confidence)}</div>` : ""}
    <div class="result-headline">${escapeHtml(v.headline)}</div>
    <p class="result-explanation">${escapeHtml(v.explanation)}</p>
  `;

  if (v.coverage_warning) {
    html += `<div class="coverage-warning">🌐 ${escapeHtml(v.coverage_warning)}</div>`;
  }

  if (v.fact_check_url) {
    html += `<a class="fact-check-link" href="${escapeHtml(v.fact_check_url)}" target="_blank" rel="noopener noreferrer">
      Read the full fact-check${v.fact_check_source ? " from " + escapeHtml(v.fact_check_source) : ""} →
    </a>`;
  }

  if (v.sources && v.sources.length) {
    html += `<div class="result-sources">Checked against: ` +
      v.sources.map(s => `<code>${escapeHtml(s.name)} · T${s.tier}</code>`).join(" ") +
      `</div>`;
  }

  html += `<p class="result-sources">Language detected: ${escapeHtml(langName)}</p>`;

  html += `
    <div class="tech-panel">
      <button class="tech-toggle-btn" id="resultTechToggle">Show technical details ▾</button>
      <div id="resultTechBody" hidden></div>
    </div>
  `;

  card.innerHTML = html;
  document.getElementById("resultSection").hidden = false;
  document.getElementById("resultSection").scrollIntoView({ behavior: "smooth", block: "start" });

  document.getElementById("resultTechToggle").addEventListener("click", async (e) => {
    const body = document.getElementById("resultTechBody");
    const showing = !body.hidden;
    if (showing) {
      body.hidden = true;
      e.target.textContent = "Show technical details ▾";
      return;
    }
    e.target.textContent = "Loading…";
    const debugData = await apiPost("/v1/check", { text: lastCheckedText, lang: lastCheckedLang }, { debug: "true" });
    e.target.textContent = "Hide technical details ▴";
    const sb = debugData.data?.score_breakdown;
    if (!sb) {
      body.innerHTML = `<p class="result-sources">Technical details unavailable.</p>`;
    } else {
      body.innerHTML = `
        <div class="tech-metrics">
          <div class="tech-metric"><div class="tech-metric-label">Final</div><div class="tech-metric-value">${sb.final_score.toFixed(3)}</div></div>
          <div class="tech-metric"><div class="tech-metric-label">Content</div><div class="tech-metric-value">${sb.content_score.toFixed(3)}</div></div>
          <div class="tech-metric"><div class="tech-metric-label">Temporal</div><div class="tech-metric-value">${sb.temporal_score.toFixed(3)}</div></div>
          <div class="tech-metric"><div class="tech-metric-label">Source</div><div class="tech-metric-value">${sb.source_score.toFixed(3)}</div></div>
          <div class="tech-metric"><div class="tech-metric-label">Cross-src</div><div class="tech-metric-value">${sb.cross_source_score.toFixed(3)}</div></div>
        </div>
        <div class="tech-explanation">
          RAG coverage: ${sb.rag_language_coverage || "—"} · RAG verdict: ${sb.rag_verdict || "—"} ·
          Fact-checker: ${sb.fact_checker_verdict || "—"}
          ${sb.debug_explanation ? "<br>" + escapeHtml(sb.debug_explanation) : ""}
        </div>
      `;
    }
    body.hidden = false;
  });
}

let lastCheckedText = "";
let lastCheckedLang = "";

function initCheckForm() {
  const form = document.getElementById("checkForm");
  const textarea = document.getElementById("claimText");
  const btn = document.getElementById("checkBtn");
  const hint = document.getElementById("formHint");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = textarea.value.trim();
    if (text.length < 10) {
      hint.textContent = "Please enter at least 10 characters.";
      hint.classList.add("error");
      return;
    }
    hint.classList.remove("error");
    hint.textContent = "Type at least 10 characters.";

    const lang = document.getElementById("langHint").value;
    lastCheckedText = text;
    lastCheckedLang = lang;

    btn.disabled = true;
    btn.textContent = "Checking…";
    document.getElementById("resultSection").hidden = true;

    const body = { text };
    if (lang) body.lang = lang;
    const result = await apiPost("/v1/check", body);

    btn.disabled = false;
    btn.textContent = "Check this claim";

    if (result.error) {
      hint.textContent = result.error;
      hint.classList.add("error");
      return;
    }
    renderResult(result.data);
  });
}

/* ---------------- Recently checked ---------------- */
function renderStoryCard(story, techMode) {
  const copy = VERDICT_COPY[story.label] || VERDICT_COPY.UNVERIFIED;
  const langName = LANG_NAMES[story.language] || story.language;
  const checked = (story.checked_at || "").slice(0, 16).replace("T", " ");

  let html = `
    <div class="story-top">
      <span class="story-badge ${story.label}">${copy.icon} ${copy.label}</span>
      <span class="story-meta">${escapeHtml(langName)} · ${escapeHtml(checked)}</span>
    </div>
    <div class="story-headline">${escapeHtml(story.headline)}</div>
    <p class="story-explanation">${escapeHtml(story.explanation)}</p>
  `;

  if (story.coverage_warning) {
    html += `<div class="coverage-warning">🌐 ${escapeHtml(story.coverage_warning)}</div>`;
  }
  if (story.fact_check_url) {
    html += `<a class="fact-check-link" href="${escapeHtml(story.fact_check_url)}" target="_blank" rel="noopener noreferrer">
      Read the full fact-check →
    </a>`;
  }

  if (techMode) {
    const sb = story.score_breakdown;
    const sourceTags = (story.sources || []).map(s => `<code>${escapeHtml(s.name)} T${s.tier}</code>`).join(" ");
    html += `<div class="story-tech">`;
    if (sb) {
      html += `
        <div>Final <strong>${sb.final_score.toFixed(2)}</strong></div>
        <div>Content <strong>${sb.content_score.toFixed(2)}</strong></div>
        <div>Temporal <strong>${sb.temporal_score.toFixed(2)}</strong></div>
        <div>Source <strong>${sb.source_score.toFixed(2)}</strong></div>
        <div>Cross-src <strong>${sb.cross_source_score.toFixed(2)}</strong></div>
      `;
    }
    html += `</div>`;
    if (sourceTags) html += `<div class="story-tech">${sourceTags}</div>`;
  }

  const el = document.createElement("div");
  el.className = "story-card";
  el.innerHTML = html;
  return el;
}

async function loadRecent() {
  const list = document.getElementById("recentList");
  const summary = document.getElementById("recentSummary");
  const lang = document.getElementById("recentLang").value;
  const techMode = document.getElementById("techMode").checked;

  list.innerHTML = `<p class="loading-line">Loading…</p>`;
  summary.innerHTML = "";

  const params = { n: 20 };
  if (lang !== "all") params.lang = lang;
  if (techMode) params.debug = "true";

  const data = await apiGet("/v1/stories/top", params);

  if (!data) {
    list.innerHTML = `<p class="empty-line">Couldn't reach the server. Make sure the API is running.</p>`;
    return;
  }
  if (!data.stories || !data.stories.length) {
    list.innerHTML = `<p class="empty-line">Nothing checked yet.</p>`;
    return;
  }

  const stories = data.stories;
  const fakeN = stories.filter(s => s.label === "FAKE").length;
  const unvN = stories.filter(s => s.label === "UNVERIFIED").length;
  const realN = stories.filter(s => s.label === "REAL").length;

  summary.innerHTML = `
    <span><strong>${stories.length}</strong> checked</span>
    <span>🚫 <strong>${fakeN}</strong> likely false</span>
    <span>❔ <strong>${unvN}</strong> not enough evidence</span>
    <span>✅ <strong>${realN}</strong> likely true</span>
  `;

  list.innerHTML = "";
  stories.forEach(story => list.appendChild(renderStoryCard(story, techMode)));
}

function initRecent() {
  document.getElementById("recentLang").addEventListener("change", loadRecent);
  document.getElementById("techMode").addEventListener("change", loadRecent);
  loadRecent();
}

/* ---------------- How it works: live stats ---------------- */
async function loadStats() {
  const stats = await apiGet("/v1/stats");
  const statsRow = document.getElementById("statsRow");
  const weightsRow = document.getElementById("weightsRow");
  const formulaLine = document.getElementById("formulaLine");

  if (!stats) {
    statsRow.innerHTML = `<p class="result-sources">Live stats unavailable — API unreachable.</p>`;
    return;
  }

  statsRow.innerHTML = `
    <div class="stat-box"><div class="stat-value">${(stats.kb_fact_check_count || 0).toLocaleString()}</div><div class="stat-label">Indexed fact-checks</div></div>
    <div class="stat-box"><div class="stat-value">${(stats.fact_checker_orgs || []).length}</div><div class="stat-label">Fact-checker orgs (Tier 0)</div></div>
    <div class="stat-box"><div class="stat-value">${stats.total_registered_sources ?? "—"}</div><div class="stat-label">Total registered sources</div></div>
  `;

  const w = stats.fusion_weights || {};
  weightsRow.innerHTML = `
    <div class="weight-box"><div class="weight-value">${Math.round((w.content || 0) * 100)}%</div><div class="weight-label">Content</div></div>
    <div class="weight-box"><div class="weight-value">${Math.round((w.temporal || 0) * 100)}%</div><div class="weight-label">Temporal spread</div></div>
    <div class="weight-box"><div class="weight-value">${Math.round((w.source_credibility || 0) * 100)}%</div><div class="weight-label">Source credibility</div></div>
    <div class="weight-box"><div class="weight-value">${Math.round((w.cross_source_disagreement || 0) * 100)}%</div><div class="weight-label">Cross-source</div></div>
  `;
  formulaLine.textContent =
    `fake_score = ${w.content ?? "—"}×content + ${w.temporal ?? "—"}×temporal + ` +
    `${w.source_credibility ?? "—"}×source + ${w.cross_source_disagreement ?? "—"}×cross-source — weights are frozen by design.`;
}

function initHow() {
  const toggle = document.getElementById("techDetailsToggle");
  const details = document.getElementById("techDetails");
  toggle.addEventListener("click", () => {
    const showing = !details.hidden;
    details.hidden = showing;
    toggle.setAttribute("aria-expanded", String(!showing));
    toggle.textContent = showing ? "Show technical details ▾" : "Hide technical details ▴";
    if (!showing) loadStats();
  });
}

/* ---------------- Init ---------------- */
document.addEventListener("DOMContentLoaded", () => {
  refreshApiStatus();
  initCheckForm();
  initRecent();
  initHow();
});
