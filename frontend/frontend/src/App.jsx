import { useEffect, useState } from "react";
import { apiGet } from "./api";
import Header from "./components/Header";
import Hero from "./components/Hero";
import RecentFeed from "./components/RecentFeed";
import HowItWorks from "./components/HowItWorks";
import "./App.css";

export default function App() {
  const [status, setStatus] = useState("checking");
  const [kbCount, setKbCount] = useState(null);

  useEffect(() => {
    apiGet("/v1/health").then((h) => setStatus(h?.status === "ok" ? "online" : "offline"));
    apiGet("/v1/stats").then((s) => setKbCount(s?.kb_fact_check_count ?? null));
  }, []);

  return (
    <>
      <Header status={status} />
      <main>
        <Hero kbCount={kbCount} />
        <RecentFeed />
        <HowItWorks />
      </main>
      <footer className="site-footer">
        <div className="wrap">
          <p>
            Sach Check is a research prototype. Verdicts are automated signals, not legal or
            journalistic fact rulings — always check the linked source yourself.
          </p>
        </div>
      </footer>
    </>
  );
}
