(() => {
  "use strict";

  const DEMO_HOSTS = new Set(["localhost", "127.0.0.1", "::1"]);
  const DEFAULT_DEMO_KEY = "demo-key-2026";

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const escapeHtml = (value) => String(value ?? "").replace(/[&<>'"]/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", "'": "&#39;", "\"": "&quot;"
  }[character]));

  const fmtNum = (value, digits = 2) => (value === null || value === undefined || Number.isNaN(Number(value)) ? "—" : Number(value).toFixed(digits));

  const timestampFormatter = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

  const apiKey = () => {
    const configuredKey = window.localStorage.getItem("netsentry-api-key");
    if (configuredKey) return configuredKey;
    return DEMO_HOSTS.has(window.location.hostname) ? DEFAULT_DEMO_KEY : null;
  };

  async function request(path, options = {}) {
    const headers = new Headers(options.headers || {});
    const key = apiKey();
    if (key) headers.set("X-API-Key", key);
    if (options.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");

    const response = await fetch(path, { ...options, headers });
    const isJson = response.headers.get("content-type")?.includes("application/json");
    const payload = isJson ? await response.json() : null;
    if (!response.ok) {
      const detail = payload?.detail || `Request failed (${response.status}).`;
      if (response.status === 401 && !key) {
        throw new Error("API authentication is required. Set a localStorage netsentry-api-key before using this hosted demo.");
      }
      throw new Error(detail);
    }
    return payload;
  }

  function setBusy(button, busy, idleText, busyText = "ANALYZING…") {
    if (!button) return;
    button.disabled = busy;
    const label = $("span[id$='btn-text']", button) || $("#check-btn-text, #deep-scan-btn-text, #inject-btn-text", button) || button;
    if (label.dataset.label === undefined) label.dataset.label = label.textContent;
    label.textContent = busy ? busyText : (label.dataset.label ?? idleText);
  }

  function verdictClass(label) {
    return ["FAKE", "REAL", "UNVERIFIED"].includes(label) ? label : "UNVERIFIED";
  }

  function renderVerdict(result) {
    const label = verdictClass(result.label);
    const confidence = Math.round(Number(result.confidence || 0) * 100);
    const warning = result.coverage_warning
      ? `<p class="font-label-mono text-label-mono mt-4 border-l-4 border-secondary-container pl-3">${escapeHtml(result.coverage_warning)}</p>`
      : "";
    const source = result.fact_check_source ? escapeHtml(result.fact_check_source) : "No direct fact-check match";
    return `<article class="netsentry-result" data-verdict="${label}">
      <span class="netsentry-result__label">${label}</span>
      <h2 class="netsentry-result__headline">${escapeHtml(result.headline)}</h2>
      <p class="font-body-md text-body-md">${escapeHtml(result.explanation)}</p>
      ${warning}
      <dl class="netsentry-result__meta">
        <div><dt>CONFIDENCE</dt><dd>${confidence}%</dd></div>
        <div><dt>LANGUAGE</dt><dd>${escapeHtml(result.language || "—")}</dd></div>
        <div><dt>FACT_CHECK</dt><dd>${source}</dd></div>
      </dl>
    </article>`;
  }

  function renderError(message) {
    return `<p class="netsentry-error" role="alert">${escapeHtml(message)}</p>`;
  }

  function initMobileNav() {
    const button = $("#menu-btn");
    const nav = $("#mobile-nav");
    if (!button || !nav) return;
    button.setAttribute("aria-expanded", "false");
    button.addEventListener("click", () => {
      const open = nav.classList.toggle("hidden") === false;
      nav.classList.toggle("flex", open);
      button.setAttribute("aria-expanded", String(open));
    });
  }

  async function updateHealthStatus() {
    const statusText = $("#api-status-text");
    const feedStatus = $("#feed-status");
    try {
      const health = await request("/v1/health");
      const operational = health.status === "ok";
      if (statusText) statusText.textContent = operational ? "SYS_OK" : "DEGRADED";
      if (feedStatus) feedStatus.textContent = operational ? "SYSTEMS_OPERATIONAL" : "DEGRADED";
    } catch {
      if (statusText) statusText.textContent = "OFFLINE";
      if (feedStatus) feedStatus.textContent = "DEGRADED";
    }
  }

  function initHome() {
    const input = $("#claim-input");
    const language = $("#claim-lang");
    const button = $("#check-btn");
    const resultSection = $("#result-section");
    const resultContainer = $("#result-container");
    if (!input || !button || !resultSection || !resultContainer) return;

    const submit = async () => {
      const text = input.value.trim();
      if (text.length < 10) {
        resultSection.classList.remove("hidden");
        resultContainer.innerHTML = renderError("Enter at least 10 characters before verification.");
        return;
      }
      setBusy(button, true, "VERIFY NOW");
      resultSection.classList.remove("hidden");
      resultContainer.innerHTML = "<p class='font-label-mono text-label-mono uppercase'>VERIFYING_CLAIM…</p>";
      try {
        const result = await request("/v1/check", {
          method: "POST",
          body: JSON.stringify({ text, lang: language?.value || "en" })
        });
        resultContainer.innerHTML = renderVerdict(result);
        resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
      } catch (error) {
        resultContainer.innerHTML = renderError(error.message);
      } finally {
        setBusy(button, false, "VERIFY NOW");
      }
    };

    button.addEventListener("click", submit);
    input.addEventListener("keydown", (event) => {
      if ((event.ctrlKey || event.metaKey) && event.key === "Enter") submit();
    });

    $("#fab-search")?.addEventListener("click", () => input.focus());
    void loadRecentStories();
  }

  async function loadRecentStories() {
    const container = $("#recent-list");
    if (!container) return;
    const emptyState = `<p class="p-8 text-center font-label-mono text-label-mono uppercase text-on-surface-variant">NO_PROCESSED_STORIES_YET</p>`;
    try {
      const data = await request("/v1/stories/top?n=3");
      if (!data.stories?.length) {
        container.innerHTML = emptyState;
        return;
      }
      container.innerHTML = data.stories.map((story) => `<a href="/evaluator" class="group hover:bg-primary hover:text-on-primary transition-colors duration-300 flex flex-col min-h-56 p-6 border-primary">
        <div class="flex justify-between gap-4 mb-6"><span class="font-label-mono text-label-mono border border-primary px-2 py-1" data-verdict="${verdictClass(story.label)}">${escapeHtml(story.label)}</span><span class="font-label-mono text-label-mono">${Math.round(Number(story.confidence || 0) * 100)}%</span></div>
        <h3 class="font-headline-lg-mobile text-headline-lg-mobile md:text-[32px] leading-tight uppercase">${escapeHtml(story.headline)}</h3>
      </a>`).join("");
    } catch {
      container.innerHTML = emptyState;
    }
  }

  function initEvaluator() {
    const button = $("#inject-btn");
    const target = $("#inject-target");
    const heuristic = $("#inject-heuristic");
    const threshold = $("#inject-threshold");
    if (button && target) {
      button.addEventListener("click", async () => {
        const text = target.value.trim();
        if (text.length < 10) {
          target.setCustomValidity("Enter a claim with at least 10 characters.");
          target.reportValidity();
          target.setCustomValidity("");
          return;
        }
        const params = new URLSearchParams({ debug: "true" });
        if (heuristic?.value && heuristic.value !== "DEFAULT_FUSION") params.set("heuristic", heuristic.value);
        if (threshold?.value) params.set("threshold", threshold.value);
        setBusy(button, true, "EXECUTE_INJECTION");
        try {
          const result = await request(`/v1/check?${params}`, { method: "POST", body: JSON.stringify({ text }) });
          appendExecution(result);
        } catch (error) {
          appendExecution(null, error.message);
        } finally {
          setBusy(button, false, "EXECUTE_INJECTION");
        }
      });
    }
    $("#live-status-btn")?.addEventListener("click", () => void updateHealthStatus());
    void loadEvaluatorStats();
    void loadExecutionLog();
    void loadViralityBenchmark();
    initViralityDemo();
  }

  async function loadViralityBenchmark() {
    const container = $("#virality-benchmark-rows");
    if (!container) return;
    try {
      const data = await request("/v1/virality/benchmark");
      const summary = data.summary || {};
      const centroid = summary.centroid || [];
      const logistic = summary.logistic || [];
      const merged = new Map();
      centroid.forEach((row) => merged.set(`${row.window_type}|${row.window_value}`, { row }));
      logistic.forEach((row) => {
        const key = `${row.window_type}|${row.window_value}`;
        const entry = merged.get(key) || { row };
        entry.logistic = row;
        merged.set(key, entry);
      });
      const rows = Array.from(merged.values()).sort((a, b) => {
        if (a.row.window_type !== b.row.window_type) return a.row.window_type.localeCompare(b.row.window_type);
        return a.row.window_value - b.row.window_value;
      });
      if (!rows.length) {
        container.innerHTML = `<p class="p-4 text-center font-label-mono text-label-mono text-on-surface-variant uppercase">NO_BENCHMARK_AVAILABLE</p>`;
        return;
      }
      container.innerHTML = rows
        .map(({ row, logistic: lg }) => {
          const c = fmtNum(row.macro_f1);
          const l = lg ? fmtNum(lg.macro_f1) : "—";
          return `<div class="grid grid-cols-3 px-4 py-2 border-b-[1.5px] border-primary last:border-b-0">
            <span class="font-label-mono text-label-mono text-primary">${escapeHtml(row.window_type)}=${escapeHtml(row.window_value)}</span>
            <span class="font-label-mono text-label-mono text-on-surface-variant text-right">${c}</span>
            <span class="font-label-mono text-label-mono text-primary font-bold text-right">${l}</span>
          </div>`;
        })
        .join("");
      const overall = data.overall_mean_macro_f1 || {};
      const overallEl = $("#virality-overall");
      if (overallEl && overall.logistic != null) {
        overallEl.textContent = `${fmtNum(overall.logistic, 4)} (centroid ${fmtNum(overall.centroid, 4)})`;
      }
      const noteEl = $("#virality-model-note");
      if (noteEl && data.model) {
        const windows = (data.model.windows || []).map(([t, v]) => `${t}=${v}`).join(", ");
        noteEl.textContent = windows ? ` · served: ${windows}` : "";
      }
    } catch (error) {
      container.innerHTML = `<p class="p-4 text-center font-label-mono text-label-mono text-error uppercase">${escapeHtml(error.message)}</p>`;
    }
  }

  const VIRALITY_SAMPLE = [
    { timestamp: "2026-01-01T00:00:00Z", user_id: "u_root", tweet_id: "t1", kind: "source", text: "Breaking: claim circulating" },
    { timestamp: "2026-01-01T00:05:00Z", user_id: "u_a", tweet_id: "t2", kind: "reply", in_reply_to_tweet_id: "t1", text: "Is this true?" },
    { timestamp: "2026-01-01T00:11:00Z", user_id: "u_b", tweet_id: "t3", kind: "reply", in_reply_to_tweet_id: "t1", text: "Sharing widely" },
    { timestamp: "2026-01-01T00:19:00Z", user_id: "u_c", tweet_id: "t4", kind: "reply", in_reply_to_tweet_id: "t2", text: "Confirmed by sources" },
    { timestamp: "2026-01-01T00:34:00Z", user_id: "u_d", tweet_id: "t5", kind: "reply", in_reply_to_tweet_id: "t3", mentions: ["u_root"], text: "@u_root any update?" },
  ];

  function initViralityDemo() {
    const button = $("#virality-btn");
    const input = $("#virality-input");
    if (!button || !input) return;
    $("#virality-sample-btn")?.addEventListener("click", () => {
      input.value = JSON.stringify(VIRALITY_SAMPLE, null, 2);
    });
    button.addEventListener("click", async () => {
      let events;
      try {
        events = JSON.parse(input.value.trim());
      } catch {
        renderViralityResult(null, "Input must be valid JSON.");
        return;
      }
      if (!Array.isArray(events) || !events.length) {
        renderViralityResult(null, "Provide a non-empty JSON array of events.");
        return;
      }
      setBusy(button, true, "FORECAST_SPREAD");
      try {
        const result = await request("/v1/virality", { method: "POST", body: JSON.stringify({ events }) });
        renderViralityResult(result, null);
      } catch (error) {
        renderViralityResult(null, error.message);
      } finally {
        setBusy(button, false, "FORECAST_SPREAD");
      }
    });
  }

  function renderViralityResult(result, errorMessage) {
    const container = $("#virality-result");
    if (!container) return;
    if (errorMessage) {
      container.innerHTML = `<span class="text-error">${escapeHtml(errorMessage)}</span>`;
      return;
    }
    const probs = result.probabilities || {};
    const bars = Object.keys(probs)
      .map((k) => `${escapeHtml(k)}: ${Number(probs[k]).toFixed(3)}`)
      .join(" · ");
    container.innerHTML = `<div class="flex flex-col gap-2">
      <span>SPREAD_FORECAST: <span class="font-bold">${escapeHtml(String(result.virality_label || "—").toUpperCase())}</span> (class ${escapeHtml(result.virality_class)})</span>
      <span class="text-on-surface-variant">P: ${bars}</span>
      <span class="text-on-surface-variant">cascade_size=${escapeHtml(result.cascade_size)} · window ${escapeHtml(result.window_type)}=${escapeHtml(result.window_value)}</span>
      <span class="text-on-surface-variant">${escapeHtml(result.disclaimer || "")}</span>
    </div>`;
  }

  async function loadEvaluatorStats() {
    try {
      const data = await request("/v1/stats");
      const values = {
        "#stat-total-facts": data.kb_fact_check_count ?? "—",
        "#stat-trust-orgs": data.fact_checker_orgs?.length ?? "—",
        "#stat-live-sources": data.total_registered_sources ?? "—",
        "#stat-ingest-stream": data.total_rss_feeds ?? "—"
      };
      Object.entries(values).forEach(([selector, value]) => {
        const element = $(selector);
        if (element) element.textContent = String(value);
      });
      const weights = data.fusion_weights || {};
      const weightIds = { content: "#wt-content", temporal: "#wt-temporal", source_credibility: "#wt-source", cross_source_disagreement: "#wt-cross" };
      Object.entries(weightIds).forEach(([key, selector]) => {
        const element = $(selector);
        if (element && weights[key] !== undefined && weights[key] !== null) {
          element.textContent = `${Math.round(Number(weights[key]) * 100)}%`;
        }
      });
    } catch {
      ["#stat-trust-orgs", "#stat-live-sources", "#stat-ingest-stream"].forEach((selector) => {
        const element = $(selector);
        if (element) element.textContent = "—";
      });
    }
  }

  async function loadExecutionLog() {
    const container = $("#execution-log-list");
    if (!container) return;
    try {
      const data = await request("/v1/stories/top?n=5");
      if (!data.stories?.length) {
        container.innerHTML = "<p class='p-8 text-center font-label-mono text-label-mono'>NO_EXECUTIONS_RECORDED</p>";
        return;
      }
      container.innerHTML = data.stories.map((story) => executionRow(story)).join("");
    } catch (error) {
      container.innerHTML = renderError(error.message);
    }
  }

  function evidenceDetails(result) {
    const parts = [];
    const breakdown = result.score_breakdown;
    if (breakdown && typeof breakdown === "object") {
      const rows = ["content_score", "temporal_score", "source_score", "cross_source_score"]
        .filter((key) => breakdown[key] !== undefined && breakdown[key] !== null)
        .map((key) => `${key.replace("_score", "")}: ${breakdown[key]}`);
      if (rows.length) parts.push(`<div>FUSION { ${escapeHtml(rows.join(" // "))} }</div>`);
      if (breakdown.rag_verdict) parts.push(`<div>RAG: ${escapeHtml(String(breakdown.rag_verdict))} @ ${escapeHtml(String(breakdown.rag_confidence ?? "?"))}</div>`);
      if (breakdown.fact_checker_verdict) parts.push(`<div>TIER0: ${escapeHtml(String(breakdown.fact_checker_verdict))}</div>`);
    }
    if (Array.isArray(result.sources) && result.sources.length) {
      const names = result.sources.map((s) => `${s.name || "?"}(T${s.tier ?? "?"})`).join(", ");
      parts.push(`<div>SOURCES: ${escapeHtml(names)}</div>`);
    }
    if (result.fact_check_source) {
      const title = result.fact_check_title || result.fact_check_source;
      parts.push(result.fact_check_url
        ? `<div>FACT_CHECK: <a class="underline" href="${escapeHtml(result.fact_check_url)}" target="_blank" rel="noopener">${escapeHtml(title)}</a></div>`
        : `<div>FACT_CHECK: ${escapeHtml(title)}</div>`);
    }
    if (result.tgnn_score !== undefined && result.tgnn_score !== null) parts.push(`<div>TEMPORAL_RISK: ${escapeHtml(String(result.tgnn_score))}${result.cib_detected ? " // CIB_DETECTED" : ""}</div>`);
    else if (result.cib_detected) parts.push(`<div>CIB_DETECTED</div>`);
    if (!parts.length) return "";
    return `<details class="col-span-full opacity-80"><summary class="cursor-pointer uppercase">Evidence</summary><div class="pt-1 space-y-1">${parts.join("")}</div></details>`;
  }

  function executionRow(result) {
    return `<article class="grid grid-cols-1 md:grid-cols-[10rem_1fr_auto] gap-3 border-b-[1.5px] border-primary p-4 font-label-mono text-label-mono">
      <span data-verdict="${verdictClass(result.label)}">${escapeHtml(result.label)}</span>
      <span>${escapeHtml(result.headline)}</span>
      <span>${Math.round(Number(result.confidence || 0) * 100)}%</span>
      ${evidenceDetails(result)}
    </article>`;
  }

  function appendExecution(result, errorMessage) {
    const container = $("#execution-log-list");
    if (!container) return;
    if (errorMessage) {
      container.insertAdjacentHTML("afterbegin", renderError(errorMessage));
      return;
    }
    const empty = $("p", container);
    if (empty?.textContent.includes("LOADING") || empty?.textContent.includes("NO_EXECUTIONS")) empty.remove();
    container.insertAdjacentHTML("afterbegin", executionRow(result));
  }

  function initMonitoring() {
    const strictToggle = $("#strict-toggle");
    let strict = false;
    strictToggle?.setAttribute("aria-pressed", "false");
    strictToggle?.addEventListener("click", () => {
      strict = !strict;
      strictToggle.setAttribute("aria-pressed", String(strict));
      strictToggle.classList.toggle("bg-bg-sage", strict);
      strictToggle.classList.toggle("bg-background", !strict);
      const knob = $("div", strictToggle);
      knob?.classList.toggle("right-[3px]", strict);
      knob?.classList.toggle("left-[3px]", !strict);
    });

    const activateTab = (selected, updateHash = true) => {
      $$(".mon-tab").forEach((item) => {
        const active = item.dataset.tab === selected;
        item.classList.toggle("bg-bg-sage", active);
        item.setAttribute("aria-selected", String(active));
      });
      $$(".mon-panel").forEach((panel) => {
        const active = panel.id === `tab-${selected}`;
        panel.classList.toggle("hidden", !active);
        panel.classList.toggle("flex", active);
      });
      if (updateHash && window.location.hash !== `#${selected}`) {
        window.history.replaceState(null, "", `#${selected}`);
      }
      if (selected === "flagged") void loadFlaggedStories();
      if (selected === "overview") {
        void loadOverview();
        void loadAnalytics();
        void loadCoordination();
      }
    };

    $$(".mon-tab").forEach((tab) => tab.addEventListener("click", () => activateTab(tab.dataset.tab)));

    const hashTab = window.location.hash.slice(1);
    activateTab(document.getElementById(`tab-${hashTab}`) ? hashTab : "checker", false);

    const input = $("#mon-input");
    const scan = $("#deep-scan-btn");
    scan?.addEventListener("click", async () => {
      const text = input?.value.trim() || "";
      if (text.length < 10) {
        renderMonitoringError("Enter at least 10 characters before running a deep scan.");
        return;
      }
      setBusy(scan, true, "Initiate Deep Scan");
      try {
        const language = $("#mon-lang")?.value || "en";
        const result = await request(`/v1/check${strict ? "?strict=true" : ""}`, {
          method: "POST",
          body: JSON.stringify({ text, lang: language })
        });
        renderMonitoringVerdict(result);
      } catch (error) {
        renderMonitoringError(error.message);
      } finally {
        setBusy(scan, false, "Initiate Deep Scan");
      }
    });

    $("#ingest-vol")?.addEventListener("change", () => void loadFlaggedStories());
    void loadFlaggedStories();
  }

  function renderMonitoringVerdict(result) {
    const label = verdictClass(result.label);
    const verdict = $("#mon-verdict");
    const confidence = $("#mon-confidence");
    const analysis = $("#mon-analysis");
    const timestamp = $("#mon-timestamp");
    if (verdict) {
      verdict.dataset.verdict = label;
      verdict.textContent = `DETECTED: ${label}`;
    }
    if (confidence) confidence.innerHTML = `${Math.round(Number(result.confidence || 0) * 100)}<span class="text-4xl">%</span>`;
    if (analysis) analysis.innerHTML = `<p>${escapeHtml(result.explanation)}</p>${result.coverage_warning ? `<p class="font-label-mono text-sm border-l-4 border-secondary-container pl-3 py-1">${escapeHtml(result.coverage_warning)}</p>` : ""}${evidenceDetails(result)}`;
    if (timestamp) {
      const checkedAt = result.checked_at ? new Date(result.checked_at) : null;
      const valid = checkedAt && !Number.isNaN(checkedAt.getTime());
      timestamp.textContent = `T_STAMP: ${valid ? timestampFormatter.format(checkedAt) : "—"}`;
    }
  }

  function renderMonitoringError(message) {
    const analysis = $("#mon-analysis");
    if (analysis) analysis.innerHTML = renderError(message);
  }

  async function loadFlaggedStories() {
    const container = $("#flagged-list");
    if (!container) return;
    const range = Number($("#ingest-vol")?.value || 20);
    const n = Math.max(1, Math.min(100, range));
    const scanned = $("#claims-scanned");
    try {
      const data = await request(`/v1/stories/top?n=${n}`);
      const stories = data.stories || [];
      if (scanned) scanned.textContent = String(stories.length);
      container.innerHTML = stories.length
        ? stories.map((story) => executionRow(story)).join("")
        : "<p class='font-label-mono text-label-mono uppercase text-on-surface-variant p-8 text-center'>NO_FLAGGED_STORIES</p>";
    } catch (error) {
      if (scanned) scanned.textContent = "—";
      container.innerHTML = renderError(error.message);
    }
  }

  async function loadOverview() {
    try {
      const data = await request("/v1/stats");
      const fields = {
        "#ov-kb": data.kb_fact_check_count,
        "#ov-orgs": data.fact_checker_orgs?.length,
        "#ov-sources": data.total_registered_sources,
        "#ov-feeds": data.total_rss_feeds,
        "#ov-weights": Object.entries(data.fusion_weights || {}).map(([name, value]) => `${name}: ${Math.round(value * 100)}%`).join(" // ")
      };
      Object.entries(fields).forEach(([selector, value]) => {
        const element = $(selector);
        if (element) element.textContent = value ?? "—";
      });
    } catch (error) {
      const grid = $("#overview-grid");
      if (grid) grid.insertAdjacentHTML("beforeend", renderError(error.message));
    }
  }

  async function loadAnalytics() {
    const set = (selector, value) => {
      const element = $(selector);
      if (element) element.textContent = value;
    };
    let data;
    try {
      data = await request("/v1/stats/analytics");
    } catch {
      set("#an-updated", "UNAVAILABLE");
      return;
    }
    const count = (value) => Number(value ?? 0).toLocaleString("en-US");
    set("#an-total", count(data.total));
    set("#an-fake", count(data.by_label?.FAKE));
    set("#an-cib", count(data.account_coordination?.flagged_accounts));
    set("#an-await", count(data.awaiting_tier1_confirmation));
    set("#an-updated", `UPDATED ${new Date().toISOString().slice(11, 19)}Z`);

    const timeline = $("#an-timeline");
    if (timeline) {
      const buckets = data.timeline_24h || [];
      const peak = Math.max(1, ...buckets.map((bucket) => bucket.total));
      const segment = (value, color) => (value ? `<div class="${color}" style="flex:${value}"></div>` : "");
      timeline.innerHTML = buckets.map((bucket) => {
        const height = bucket.total ? Math.max(4, Math.round((bucket.total / peak) * 100)) : 1;
        return `<div class="flex-1 flex flex-col-reverse" style="height:${height}%" title="${escapeHtml(bucket.hour.slice(11, 16))}Z · ${bucket.total} stories">`
          + `${segment(bucket.FAKE, "bg-error")}${segment(bucket.UNVERIFIED, "bg-outline")}${segment(bucket.REAL, "bg-bg-sage")}</div>`;
      }).join("");
    }

    const languages = $("#an-lang");
    if (languages) {
      const entries = Object.entries(data.by_language || {}).slice(0, 8);
      const peak = Math.max(1, ...entries.map(([, value]) => value));
      languages.innerHTML = entries.length
        ? entries.map(([language, value]) => `<div class="flex items-center gap-3">
            <span class="font-label-mono text-label-mono uppercase w-12 shrink-0">${escapeHtml(language)}</span>
            <div class="flex-1 h-3 border-[1.5px] border-primary"><div class="h-full bg-primary" style="width:${Math.round((value / peak) * 100)}%"></div></div>
            <span class="font-label-mono text-label-mono w-10 text-right">${value}</span></div>`).join("")
        : "<p class='font-label-mono text-label-mono text-on-surface-variant'>NO_DATA</p>";
    }

    const histogram = $("#an-hist");
    if (histogram) {
      const bins = data.score_histogram || [];
      const peak = Math.max(1, ...bins);
      histogram.innerHTML = bins.map((value, index) => {
        const color = index >= 6 ? "bg-error" : index >= 4 ? "bg-outline" : "bg-bg-sage";
        const height = Math.max(value ? 4 : 1, Math.round((value / peak) * 100));
        return `<div class="flex-1 ${color}" style="height:${height}%" title="${(index / 10).toFixed(1)}–${((index + 1) / 10).toFixed(1)} · ${value}"></div>`;
      }).join("");
    }
  }

  async function loadCoordination() {
    const list = $("#coord-clusters");
    if (!list) return;
    try {
      const [status, result] = await Promise.all([request("/v1/coordination/status"), request("/v1/coordination/clusters")]);
      const sources = Object.entries(status.sources || {}).map(([name, count]) => `${name}: ${count}`).join(" · ") || "no data";
      const label = $("#coord-status");
      if (label) label.textContent = `${status.buffer_events} EVENTS · ${status.accounts} ACCOUNTS · ${sources}`.toUpperCase();
      list.innerHTML = result.clusters.length
        ? result.clusters.map((cluster) => {
          const badge = cluster.simulated
            ? "<span class='px-2 py-0.5 bg-secondary-container text-primary font-label-mono text-[10px] uppercase'>SIMULATED</span>"
            : "<span class='px-2 py-0.5 bg-primary text-on-primary font-label-mono text-[10px] uppercase'>LIVE</span>";
          const shown = cluster.members.slice(0, 4).map(escapeHtml).join(", ");
          const more = cluster.members.length > 4 ? ` +${cluster.members.length - 4} more` : "";
          const kinds = Object.keys(cluster.shared_feature_kinds || {}).map(escapeHtml).join(", ");
          return `<div class="border-[1.5px] border-primary p-3 flex flex-col gap-1">
            <div class="flex items-center gap-3 flex-wrap">${badge}
              <span class="font-nav-link text-nav-link uppercase">${cluster.size} ACCOUNTS</span>
              <span class="font-label-mono text-label-mono text-on-surface-variant">SIMILARITY ${fmtNum(cluster.avg_similarity)} · SHARED: ${kinds}</span></div>
            <div class="font-label-mono text-label-mono break-all">${shown}${more}</div></div>`;
        }).join("")
        : "<p class='font-label-mono text-label-mono text-on-surface-variant'>NO_CLUSTERS</p>";
    } catch (error) {
      list.innerHTML = renderError(error.message);
    }
  }

  function initCoordination() {
    const simulate = $("#coord-sim-btn");
    const clear = $("#coord-clear-btn");
    const output = $("#coord-sim-result");
    simulate?.addEventListener("click", async () => {
      setBusy(simulate, true, "Inject simulated campaign", "INJECTING…");
      try {
        const out = await request("/v1/coordination/simulate", { method: "POST", body: "{}" });
        const d = out.detected;
        if (output) {
          output.textContent = `SIMULATION · planted ${out.planted.rings} rings (${out.planted.ring_accounts} accounts) among ${out.planted.organic_accounts} organic + ${out.planted.fan_group_decoys} fan-group decoys · `
            + `detected ${d.clusters} clusters / ${d.flagged_accounts} accounts · recall ${d.recall} · precision ${d.precision} · organic false-flag rate ${d.organic_flag_rate}`;
        }
        void loadCoordination();
        void loadAnalytics();
      } catch (error) {
        if (output) output.textContent = `ERROR · ${error.message}`;
      } finally {
        setBusy(simulate, false, "Inject simulated campaign");
      }
    });
    clear?.addEventListener("click", async () => {
      try {
        const out = await request("/v1/coordination/events?source=simulation", { method: "DELETE" });
        if (output) output.textContent = `Removed ${out.removed} simulated events.`;
        void loadCoordination();
        void loadAnalytics();
      } catch (error) {
        if (output) output.textContent = `ERROR · ${error.message}`;
      }
    });
  }

  function populateHeroGrid() {
    const grid = $("#hero-grid");
    if (!grid || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    for (let index = 0; index < 18; index += 1) {
      const cell = document.createElement("div");
      cell.className = "border border-primary/20";
      cell.style.gridColumn = String((index * 7) % 12 + 1);
      cell.style.gridRow = String((index * 5) % 6 + 1);
      grid.appendChild(cell);
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    initMobileNav();
    void updateHealthStatus();
    initHome();
    initEvaluator();
    initMonitoring();
    initCoordination();
    populateHeroGrid();
  });
})();
