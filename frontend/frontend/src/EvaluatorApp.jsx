import { useEffect, useState } from "react";
import { apiGet, apiPost, LANG_NAMES } from "./api";
import "./EvaluatorApp.css";

function ScoreRow({ label, value }) {
  return (
    <div className="score-cell">
      <div className="score-cell-label">{label}</div>
      <div className="score-cell-value">{value != null ? value.toFixed(3) : "—"}</div>
    </div>
  );
}

function DebugBlock({ sb }) {
  if (!sb) return null;
  return (
    <div className="debug-block">
      <div className="score-grid">
        <ScoreRow label="Final" value={sb.final_score} />
        <ScoreRow label="Content" value={sb.content_score} />
        <ScoreRow label="Temporal" value={sb.temporal_score} />
        <ScoreRow label="Source" value={sb.source_score} />
        <ScoreRow label="Cross-src" value={sb.cross_source_score} />
      </div>
      <div className="debug-meta">
        RAG coverage: <code>{sb.rag_language_coverage || "—"}</code> · RAG verdict:{" "}
        <code>{sb.rag_verdict || "—"}</code> · Fact-checker: <code>{sb.fact_checker_verdict || "—"}</code>
      </div>
      {sb.debug_explanation && <pre className="debug-raw">{sb.debug_explanation}</pre>}
    </div>
  );
}

export default function EvaluatorApp() {
  const [stats, setStats] = useState(null);
  const [text, setText] = useState("");
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [stories, setStories] = useState(null);
  const [lang, setLang] = useState("all");

  useEffect(() => {
    apiGet("/v1/stats").then(setStats);
  }, []);

  useEffect(() => {
    const params = { n: 20, debug: "true" };
    if (lang !== "all") params.lang = lang;
    apiGet("/v1/stories/top", params).then(setStories);
  }, [lang]);

  async function handleCheck(e) {
    e.preventDefault();
    const trimmed = text.trim();
    if (trimmed.length < 10) {
      setError("Enter at least 10 characters.");
      return;
    }
    setError("");
    setChecking(true);
    setResult(null);
    const res = await apiPost("/v1/check", { text: trimmed }, { debug: "true" });
    setChecking(false);
    if (res.error) {
      setError(res.error);
      return;
    }
    setResult(res.data);
  }

  const weights = stats?.fusion_weights;

  return (
    <div className="eval-app">
      <header className="eval-header">
        <div className="eval-wrap eval-header-row">
          <div className="eval-brand">Sach Check <span className="eval-tag">Evaluator</span></div>
          <a href="/" className="eval-back">← Back to public site</a>
        </div>
      </header>

      <main className="eval-wrap">
        <section className="eval-section">
          <h2>Live system stats</h2>
          {stats ? (
            <div className="stat-row">
              <div className="stat-box">
                <div className="stat-value">{stats.kb_fact_check_count?.toLocaleString() ?? "—"}</div>
                <div className="stat-label">Indexed fact-checks</div>
              </div>
              <div className="stat-box">
                <div className="stat-value">{stats.fact_checker_orgs?.length ?? "—"}</div>
                <div className="stat-label">Fact-checker orgs (Tier 0)</div>
              </div>
              <div className="stat-box">
                <div className="stat-value">{stats.total_registered_sources ?? "—"}</div>
                <div className="stat-label">Total registered sources</div>
              </div>
              <div className="stat-box">
                <div className="stat-value">{stats.total_rss_feeds ?? "—"}</div>
                <div className="stat-label">RSS feeds polled</div>
              </div>
            </div>
          ) : (
            <p className="eval-muted">Stats unavailable — API unreachable.</p>
          )}
          {stats?.fact_checker_orgs && (
            <p className="eval-muted">Tier 0 sources: {stats.fact_checker_orgs.join(", ")}</p>
          )}
        </section>

        <section className="eval-section">
          <h2>Scoring model</h2>
          {weights && (
            <>
              <div className="weight-row">
                <div className="weight-box"><span>{Math.round(weights.content * 100)}%</span>Content</div>
                <div className="weight-box"><span>{Math.round(weights.temporal * 100)}%</span>Temporal</div>
                <div className="weight-box"><span>{Math.round(weights.source_credibility * 100)}%</span>Source</div>
                <div className="weight-box"><span>{Math.round(weights.cross_source_disagreement * 100)}%</span>Cross-source</div>
              </div>
              <p className="eval-formula">
                fake_score = {weights.content}×content + {weights.temporal}×temporal +{" "}
                {weights.source_credibility}×source + {weights.cross_source_disagreement}×cross-source
                — weights are frozen by design. Thresholds: FAKE ≥ {stats.thresholds?.fake}, REAL ≤ {stats.thresholds?.real}.
              </p>
            </>
          )}
          <table className="tier-table">
            <thead><tr><th>Tier</th><th>Meaning</th><th>Example</th></tr></thead>
            <tbody>
              <tr><td>0</td><td>Fact-checkers — hard-overrides the score</td><td>AltNews, BOOM, Factly, Vishvas</td></tr>
              <tr><td>1</td><td>High-credibility news</td><td>The Hindu, NDTV, Indian Express</td></tr>
              <tr><td>1.5</td><td>Government fact-check — signal only, never an override</td><td>PIB Fact Check</td></tr>
              <tr><td>2</td><td>Moderate / regional-language press</td><td>Anandabazar, Thinanthi, Eenadu</td></tr>
              <tr><td>3</td><td>Low credibility / social</td><td>WhatsApp forwards, unverified social</td></tr>
            </tbody>
          </table>
        </section>

        <section className="eval-section">
          <h2>Check a claim (debug mode)</h2>
          <form className="eval-form" onSubmit={handleCheck}>
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste a claim to see the full score breakdown…"
              rows={3}
            />
            <button type="submit" disabled={checking}>{checking ? "Checking…" : "Check with full breakdown"}</button>
          </form>
          {error && <p className="eval-error">{error}</p>}
          {result && (
            <div className="eval-result">
              <div className="eval-result-top">
                <span className={`eval-badge eval-badge-${result.label}`}>{result.label}</span>
                <span className="eval-confidence">confidence {result.confidence}</span>
              </div>
              <p className="eval-headline">{result.headline}</p>
              <p className="eval-explanation">{result.explanation}</p>
              {result.fact_check_url && (
                <p className="eval-muted">
                  Fact-check: <a href={result.fact_check_url} target="_blank" rel="noopener noreferrer">
                    {result.fact_check_source} — {result.fact_check_title}
                  </a>
                </p>
              )}
              <DebugBlock sb={result.score_breakdown} />
            </div>
          )}
        </section>

        <section className="eval-section">
          <h2>Recently checked (debug)</h2>
          <select value={lang} onChange={(e) => setLang(e.target.value)} className="eval-select">
            <option value="all">All languages</option>
            {Object.entries(LANG_NAMES).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
          <div className="eval-story-list">
            {(stories?.stories || []).map((s) => (
              <div key={s.id} className="eval-story">
                <div className="eval-result-top">
                  <span className={`eval-badge eval-badge-${s.label}`}>{s.label}</span>
                  <span className="eval-confidence">{s.language} · {(s.checked_at || "").slice(0, 16)}</span>
                </div>
                <p className="eval-headline">{s.headline}</p>
                <div className="eval-sources">
                  {(s.sources || []).map((src, i) => (
                    <code key={i}>{src.name} T{src.tier}</code>
                  ))}
                </div>
                <DebugBlock sb={s.score_breakdown} />
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
