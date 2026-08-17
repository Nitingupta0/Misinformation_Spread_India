import { useEffect, useState } from "react";
import { apiGet, LANG_NAMES } from "../api";

const BADGE = {
  FAKE: { label: "Likely False", icon: "✕" },
  REAL: { label: "Likely True", icon: "✓" },
  UNVERIFIED: { label: "Unclear", icon: "?" },
};

export default function RecentFeed() {
  const [lang, setLang] = useState("all");
  const [stories, setStories] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    const params = { n: 20 };
    if (lang !== "all") params.lang = lang;
    apiGet("/v1/stories/top", params).then((data) => {
      if (cancelled) return;
      setStories(data);
      setLoading(false);
    });
    return () => { cancelled = true; };
  }, [lang]);

  const list = stories?.stories || [];
  const fakeN = list.filter((s) => s.label === "FAKE").length;
  const realN = list.filter((s) => s.label === "REAL").length;
  const unvN = list.filter((s) => s.label === "UNVERIFIED").length;

  return (
    <section className="recent" id="recent">
      <div className="wrap">
        <h2>Recently checked</h2>
        <p className="section-sub">
          This system continuously scans Indian news and fact-checkers in the background —
          not just when someone types a claim. Here's a live look at what it's found, so you
          can see it working even before you use it.
        </p>

        <div className="recent-controls">
          <select value={lang} onChange={(e) => setLang(e.target.value)}>
            <option value="all">All languages</option>
            {Object.entries(LANG_NAMES).map(([code, name]) => (
              <option key={code} value={code}>{name}</option>
            ))}
          </select>
          {list.length > 0 && (
            <div className="recent-summary">
              <span>{list.length} checked</span>
              <span className="dot">·</span>
              <span>✕ {fakeN} false</span>
              <span className="dot">·</span>
              <span>? {unvN} unclear</span>
              <span className="dot">·</span>
              <span>✓ {realN} true</span>
            </div>
          )}
        </div>

        <div className="recent-list">
          {loading && <p className="empty-line">Loading…</p>}
          {!loading && list.length === 0 && (
            <p className="empty-line">Nothing checked yet in this language.</p>
          )}
          {!loading && list.map((s) => {
            const badge = BADGE[s.label] || BADGE.UNVERIFIED;
            const checked = (s.checked_at || "").slice(0, 16).replace("T", " ");
            return (
              <div key={s.id} className={`story-card story-${s.label}`}>
                <div className="story-top">
                  <span className={`story-badge story-badge-${s.label}`}>{badge.icon} {badge.label}</span>
                  <span className="story-meta">{LANG_NAMES[s.language] || s.language} · {checked}</span>
                </div>
                <div className="story-headline">{s.headline}</div>
                <p className="story-explanation">{s.explanation}</p>
                {s.fact_check_url && (
                  <a className="story-link" href={s.fact_check_url} target="_blank" rel="noopener noreferrer">
                    Read the full fact-check →
                  </a>
                )}
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
