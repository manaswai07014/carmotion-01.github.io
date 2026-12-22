#!/usr/bin/env python3
"""Read-only RSS v3 trend probe — 2026-12-11.

Why: today's agent-meta/trend-report.md came from the pytrends branch
(Source: Google Trends API (live)), so the RSS v3 section is absent and
velocity/source-count are placeholders (1.00x / src=0).

This probe runs the RSS v3 fetch + scoring WITHOUT calling
save_today_to_history() so the 7-day velocity baseline is NOT polluted.
Read-only: no writes to trend-history.jsonl, trend-report.md, wiki, DB.
"""
import asyncio, json, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

import trend_monitor_v3 as tm  # noqa: E402

results, source = asyncio.run(tm.fetch_all_rss(tm.KEYWORDS))
history = tm.load_history()
scored = [tm.score_keyword(r, history) for r in results]

out = {"source": source, "keywords": [], "history_entries": {k: len(v) for k, v in history.items()}}
for r in sorted(scored, key=lambda x: -x["score"]):
    out["keywords"].append({
        "keyword": r["keyword"],
        "score": r["score"],
        "status": r.get("status"),
        "weighted_count": round(r.get("weighted_count", 0), 1),
        "recent_articles": r.get("recent_articles", 0),
        "velocity": round(r.get("velocity", 1.0), 2),
        "sources": len(r.get("sources", [])),
        "recent": r.get("recent_articles", 0),
    })

(BASE / "agent-meta" / "topic_priority_rss_probe_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"source: {source}")
for k in out["keywords"]:
    print(f"  {k['keyword']:<20} score={k['score']:>3} status={k['status']} "
          f"wc={k['weighted_count']:>6} vel={k['velocity']:.2f}x src={k['sources']:>3} recent={k['recent']}")
print("history entries:", out["history_entries"])
print("NOTE: history NOT written (read-only probe).")
