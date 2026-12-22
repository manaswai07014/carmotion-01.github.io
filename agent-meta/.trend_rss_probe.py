#!/usr/bin/env python3
"""Read-only RSS v3 probe for trend_monitor_v3.
Does NOT call save_today_to_history() — no history pollution.
"""
import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

import trend_monitor_v3 as t  # noqa: E402

OUT = BASE / "agent-meta" / ".trend_rss_probe.json"


def main():
    history = t.load_history()
    results, source = asyncio.run(t.fetch_all_rss(t.KEYWORDS))
    scored = [t.score_keyword(r, history) for r in results]
    scored.sort(key=lambda x: (-x.get("score", 0), x.get("keyword", "")))

    payload = {
        "probe_ts": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "rss_source": source,
        "spike_threshold": t.SPIKE_THRESHOLD,
        "results": [
            {
                "keyword": r.get("keyword"),
                "score": r.get("score"),
                "velocity": r.get("velocity"),
                "sources_count": len(r.get("sources", [])),
                "weighted_count": round(float(r.get("weighted_count", 0)), 2),
                "recent_articles": r.get("recent_articles"),
                "total_items": r.get("articles"),
                "diversity_bonus": r.get("diversity_bonus"),
                "status": r.get("status"),
                "error": r.get("error"),
            }
            for r in scored
        ],
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Human-readable stdout (ASCII only to avoid Tirith emoji scans)
    print("PROBE_TS:", payload["probe_ts"])
    print("RSS_SOURCE:", source)
    print("SPIKES_GE_%d:" % t.SPIKE_THRESHOLD,
          [r["keyword"] for r in scored if r.get("score", 0) >= t.SPIKE_THRESHOLD])
    print("--- RANK | KW | SCORE | VEL | SRC | RECENT | WC | STATUS ---")
    for r in payload["results"]:
        print("%2d | %-18s | %3d | %4.2fx | %3d | %4d | %8.2f | %s" % (
            scored.index(r) + 1,
            r["keyword"], r["score"], r["velocity"], r["sources_count"],
            r["recent_articles"], r["weighted_count"], r["status"]))
    print("PROBE_JSON:", str(OUT))


if __name__ == "__main__":
    main()
