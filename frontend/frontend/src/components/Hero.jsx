import { useEffect, useRef, useState } from "react";
import { apiPost, LANG_NAMES } from "../api";
import VerdictCard from "./VerdictCard";

const STAGE_TEMPLATES = (kbCount) => [
  "Reading the claim…",
  kbCount ? `Searching ${kbCount.toLocaleString()} verified fact-checks…` : "Searching verified fact-checks…",
  "Weighing sources and how it's spreading…",
  "Putting together a plain-language answer…",
];

const EXAMPLES = [
  "PM announces free laptops for all students",
  "चुनाव में EVM हैक होने का वीडियो वायरल",
  "Vaccine causes 5G microchip implant",
];

export default function Hero({ kbCount }) {
  const [text, setText] = useState("");
  const [lang, setLang] = useState("");
  const [status, setStatus] = useState("idle"); // idle | analyzing | done
  const [stage, setStage] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const resultRef = useRef(null);
  const stageInterval = useRef(null);
  const stages = STAGE_TEMPLATES(kbCount);

  useEffect(() => {
    if (status === "analyzing") {
      setStage(0);
      stageInterval.current = setInterval(() => {
        setStage((s) => Math.min(s + 1, stages.length - 1));
      }, 900);
      return () => clearInterval(stageInterval.current);
    }
  }, [status]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (status === "done" && resultRef.current) {
      resultRef.current.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [status]);

  async function handleSubmit(e) {
    e.preventDefault();
    const trimmed = text.trim();
    if (trimmed.length < 10) {
      setError("Please enter at least 10 characters.");
      return;
    }
    setError("");
    setResult(null);
    setStatus("analyzing");

    const started = Date.now();
    const body = { text: trimmed };
    if (lang) body.lang = lang;
    const res = await apiPost("/v1/check", body);

    // Keep the analysis sequence visible for at least ~1.6s so it reads as
    // real work rather than a flash — the multi-stage narration IS the
    // interactive centerpiece of the checker, not filler.
    const elapsed = Date.now() - started;
    const minDelay = Math.max(0, 1600 - elapsed);
    await new Promise((r) => setTimeout(r, minDelay));

    clearInterval(stageInterval.current);

    if (res.error) {
      setError(res.error);
      setStatus("idle");
      return;
    }
    setResult(res.data);
    setStatus("done");
  }

  function useExample(ex) {
    setText(ex);
  }

  return (
    <section className="hero">
      <div className="wrap">
        <div className="eyebrow fade-in">🔍 Claim verification</div>
        <h1 className="fade-in">
          Not sure if something<br />you read is <span className="gradient-text">true</span>?
        </h1>
        <p className="hero-sub fade-in">
          Paste a headline, a forwarded message, or a claim you saw online.
          We'll check it against India's fact-checkers and tell you what we find.
        </p>

        <form className="check-form fade-in" onSubmit={handleSubmit}>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste a claim, headline, or WhatsApp forward here…"
            rows={4}
            maxLength={5000}
            disabled={status === "analyzing"}
          />
          <div className="check-form-row">
            <select value={lang} onChange={(e) => setLang(e.target.value)} disabled={status === "analyzing"}>
              <option value="">Detect language automatically</option>
              {Object.entries(LANG_NAMES).map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
            <button type="submit" disabled={status === "analyzing"}>
              {status === "analyzing" ? "Checking…" : "Check this claim"}
            </button>
          </div>
          {error && <p className="form-error">{error}</p>}
          {status === "idle" && !error && (
            <div className="example-row">
              <span>Try:</span>
              {EXAMPLES.map((ex) => (
                <button type="button" key={ex} className="example-chip" onClick={() => useExample(ex)}>
                  {ex.length > 40 ? ex.slice(0, 40) + "…" : ex}
                </button>
              ))}
            </div>
          )}
        </form>

        {status === "analyzing" && (
          <div className="analyzing-panel fade-in">
            <div className="analyzing-dots">
              <span /><span /><span />
            </div>
            <div className="analyzing-stage">{stages[stage]}</div>
            <div className="analyzing-track">
              <div
                className="analyzing-bar"
                style={{ width: `${((stage + 1) / stages.length) * 100}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {status === "done" && result && (
        <div className="wrap" ref={resultRef}>
          <VerdictCard verdict={result} />
        </div>
      )}
    </section>
  );
}
