"""Choose RAG_FALLBACK_MIN_SIM from data instead of guessing.

For each labelled story the knowledge base is queried once; then every candidate gate is evaluated
offline for the case where the LLM is unavailable. A *false alarm* is a story labelled REAL that the
no-LLM fallback would call FAKE; *caught* is a story labelled FAKE that it still calls FAKE.

    python scripts/sweep_fallback.py
    python scripts/sweep_fallback.py --max-false-alarm 0.05 --output data/processed/fallback_sweep.json

Needs Qdrant and the MiniLM model (the same as the app). Labelled set: the labelled demo stories in
run.py (25 fake, 15 real) plus the real-story claims used by the regression tests. It is small, so treat
the result as a starting point and re-run it on a larger labelled sample before relying on it.
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
from pathlib import Path

from _bootstrap import bootstrap_src

bootstrap_src()

from rag.diagnostics import decide

THRESHOLDS = (0.40, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.92)

# Real stories the regression tests rely on (label "real").
EXTRA_REAL = (
    "Supreme Court upholds electoral bonds judgment",
    "ISRO successfully launches Chandrayaan-4 mission",
    "Chennai floods: authorities confirm rescue operations underway",
)


def sweep(labelled: list[tuple[str, list]], thresholds=THRESHOLDS) -> list[dict]:
    """``labelled`` is ``[(label, kb_matches), ...]`` with label ``"real"`` or ``"fake"``.

    Evaluated with the LLM unavailable, which is exactly when the fallback gate matters."""
    real = [m for label, m in labelled if label == "real"]
    fake = [m for label, m in labelled if label == "fake"]
    rows = []
    for gate in thresholds:
        real_verdicts = [decide(m, llm_available=False, fallback_min_sim=gate).verdict for m in real]
        fake_verdicts = [decide(m, llm_available=False, fallback_min_sim=gate).verdict for m in fake]
        rows.append({
            "gate": gate,
            "real_total": len(real),
            "false_alarms": sum(v == "FAKE" for v in real_verdicts),
            "real_no_signal": sum(v is None for v in real_verdicts),
            "fake_total": len(fake),
            "caught": sum(v == "FAKE" for v in fake_verdicts),
            "fake_no_signal": sum(v is None for v in fake_verdicts),
            "fake_called_real": sum(v == "REAL" for v in fake_verdicts),
        })
    return rows


def recommend(rows: list[dict], max_false_alarm: float = 0.05) -> dict:
    """Lowest gate whose false-alarm rate is within budget (that maximises the catch rate)."""
    def rate(row, num, den):
        return row[num] / row[den] if row[den] else 0.0

    ok = [r for r in rows if rate(r, "false_alarms", "real_total") <= max_false_alarm]
    if not ok:
        best = max(rows, key=lambda r: r["gate"])
        return {"gate": best["gate"], "met_budget": False,
                "note": f"No gate keeps false alarms within {max_false_alarm:.0%}; the highest gate tested is shown."}
    best = max(ok, key=lambda r: (rate(r, "caught", "fake_total"), -r["gate"]))
    return {"gate": best["gate"], "met_budget": True,
            "note": f"Highest catch rate with false alarms <= {max_false_alarm:.0%}."}


def persistent_errors(titled: list[tuple[str, str, list]], thresholds=THRESHOLDS) -> list[dict]:
    """Stories the fallback gets wrong at EVERY gate: ``(label, title, matches)`` in, details out.

    A real story called FAKE (or a fake called REAL) no matter how high the gate is decided by a close
    match, so the gate cannot fix it: the cause is the KB entry itself (a wrong stored verdict, or a
    genuinely related fact-check). These rows say which entry to look at."""
    wrong_label = {"real": "FAKE", "fake": "REAL"}
    out = []
    for label, title, matches in titled:
        decisions = [decide(matches, llm_available=False, fallback_min_sim=g) for g in thresholds]
        if all(d.verdict == wrong_label[label] for d in decisions):
            top = decisions[-1].top
            out.append({
                "label": label, "title": title, "rag_verdict": decisions[-1].verdict,
                "decided_by": {"title": top.title, "verdict": top.verdict, "similarity": round(top.similarity, 3),
                               "source": top.source, "origin": top.dataset or "live feed", "url": top.url},
            })
    return out


def load_labelled_stories() -> list[tuple[str, str, str]]:
    """(label, title, content) from run.py's DEMO_STORIES (labelled ones) plus the regression-test claims."""
    spec = importlib.util.spec_from_file_location("netsentry_run", Path(__file__).resolve().parents[1] / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    stories = [(s["label"], s["title"], s["content"]) for s in module.DEMO_STORIES if s.get("label") in {"fake", "real"}]
    known = {title for _, title, _ in stories}
    stories += [("real", title, "") for title in EXTRA_REAL if title not in known]
    return stories


async def collect(stories, qdrant_url: str | None) -> list[tuple[str, str, list]]:
    from sentence_transformers import SentenceTransformer

    from config.settings import EMBEDDING_MODEL, QDRANT_URL
    from rag.embedder import build_rag_text
    from rag.knowledge_base import KnowledgeBase

    model = SentenceTransformer(EMBEDDING_MODEL)
    kb = KnowledgeBase(qdrant_url or QDRANT_URL)
    labelled = []
    for label, title, content in stories:
        vector = model.encode([build_rag_text(title, content)], show_progress_bar=False)[0].tolist()
        labelled.append((label, title, await kb.search(vector, top_k=5)))
    await kb.close()
    return labelled


def print_table(rows: list[dict], pick: dict) -> None:
    print(f"\n{'gate':>5} {'false alarms':>13} {'real w/o signal':>16} {'fake caught':>12} {'fake w/o signal':>16} {'fake->REAL':>11}")
    for r in rows:
        mark = "  <== recommended" if r["gate"] == pick["gate"] else ""
        print(f"{r['gate']:>5.2f} {r['false_alarms']:>6}/{r['real_total']:<6} {r['real_no_signal']:>16} "
              f"{r['caught']:>6}/{r['fake_total']:<5} {r['fake_no_signal']:>16} {r['fake_called_real']:>11}{mark}")
    print(f"\nRecommendation: RAG_FALLBACK_MIN_SIM={pick['gate']:.2f}  ({pick['note']})")
    print("Small labelled set, LLM off: use as a starting point, then confirm with the regression and consistency tests.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--max-false-alarm", type=float, default=0.05)
    parser.add_argument("--qdrant-url", default=None)
    parser.add_argument("--output", type=Path, help="write the table as JSON")
    args = parser.parse_args()

    stories = load_labelled_stories()
    print(f"{len(stories)} labelled stories ({sum(1 for s in stories if s[0] == 'real')} real, "
          f"{sum(1 for s in stories if s[0] == 'fake')} fake); querying the knowledge base...")
    titled = asyncio.run(collect(stories, args.qdrant_url))
    rows = sweep([(label, matches) for label, _title, matches in titled])
    pick = recommend(rows, args.max_false_alarm)
    print_table(rows, pick)
    stuck = persistent_errors(titled)
    if stuck:
        print(f"\n{len(stuck)} stories are wrong at EVERY gate (a close KB entry decides them; the gate cannot fix this):")
        for e in stuck:
            d = e["decided_by"]
            print(f"  [{e['label']}] {e['title'][:70]}\n      -> {e['rag_verdict']} because of [{d['verdict']}] \"{d['title'][:70]}\" "
                  f"(sim {d['similarity']}, {d['source']}, {d['origin']})\n      {d['url']}")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"rows": rows, "recommendation": pick, "persistent_errors": stuck}, indent=2),
                               encoding="utf-8")
        print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
