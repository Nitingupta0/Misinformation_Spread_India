const VERDICT_COPY = {
  FAKE: { label: "Likely False", icon: "✕", sub: "This looks like misinformation" },
  REAL: { label: "Likely True", icon: "✓", sub: "This checks out" },
  UNVERIFIED: { label: "Not Enough Evidence", icon: "?", sub: "We can't confirm this either way" },
};

export default function VerdictCard({ verdict }) {
  const copy = VERDICT_COPY[verdict.label] || VERDICT_COPY.UNVERIFIED;

  return (
    <div className={`verdict-card fade-in verdict-${verdict.label}`}>
      <div className="verdict-top">
        <div className={`verdict-icon verdict-icon-${verdict.label}`}>{copy.icon}</div>
        <div>
          <div className={`verdict-label verdict-label-${verdict.label}`}>{copy.label}</div>
          <div className="verdict-sub">{copy.sub}</div>
        </div>
      </div>

      <p className="verdict-headline">{verdict.headline}</p>
      <p className="verdict-explanation">{verdict.explanation}</p>

      {verdict.fact_check_url && (
        <a
          className="evidence-block"
          href={verdict.fact_check_url}
          target="_blank"
          rel="noopener noreferrer"
        >
          <div className="evidence-label">
            {verdict.fact_check_source ? `Fact-check from ${verdict.fact_check_source}` : "Related fact-check"}
          </div>
          {verdict.fact_check_title && (
            <div className="evidence-title">&ldquo;{verdict.fact_check_title}&rdquo;</div>
          )}
          <div className="evidence-cta">Read the full fact-check →</div>
        </a>
      )}

      {verdict.coverage_warning && (
        <div className="coverage-note">🌐 {verdict.coverage_warning}</div>
      )}
    </div>
  );
}
