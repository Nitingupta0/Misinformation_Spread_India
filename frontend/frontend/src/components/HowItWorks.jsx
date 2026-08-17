const CARDS = [
  {
    icon: "📚",
    title: "We check against real fact-checks",
    body: "Every claim is compared against a knowledge base built from India's leading " +
      "fact-checking organisations — AltNews, BOOM Live, Factly, and Vishvas News — " +
      "plus credible news reporting.",
  },
  {
    icon: "🌐",
    title: "We're honest about our limits",
    body: "Fact-checking coverage is strong in English and Hindi but thinner in Bengali, " +
      "Tamil, Marathi, Gujarati, and Punjabi. When coverage is limited, we say so and lower " +
      "our confidence — we never claim certainty we don't have.",
  },
  {
    icon: "⚖️",
    title: "We don't jump to conclusions",
    body: "A single suspicious signal isn't enough to call something false. High-risk claims " +
      "without independent confirmation are held as “not enough evidence” rather than " +
      "labelled false too early.",
  },
];

export default function HowItWorks() {
  return (
    <section className="how" id="how">
      <div className="wrap">
        <h2>How this works</h2>
        <div className="how-grid">
          {CARDS.map((c) => (
            <div className="how-card" key={c.title}>
              <div className="how-icon">{c.icon}</div>
              <h3>{c.title}</h3>
              <p>{c.body}</p>
            </div>
          ))}
        </div>
        <a className="evaluator-link" href="/evaluator" target="_blank" rel="noopener noreferrer">
          Want the technical breakdown — scoring model, source tiers, live stats? See the evaluator view →
        </a>
      </div>
    </section>
  );
}
