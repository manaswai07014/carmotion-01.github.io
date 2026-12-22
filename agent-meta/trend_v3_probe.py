"""Read-only probe: real velocity (pytrends 1d vs 7d mean) + real source count
(Google News RSS 24h distinct sources) for trend_monitor_v3 keywords.
Mutates NOTHING. Prints JSON to stdout.
"""
import asyncio
import json
import sys
import time
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

import trend_monitor_v3 as tm  # noqa: E402

OUT = {}


def probe_pytrends():
    from pytrends.request import TrendReq

    pt = TrendReq(hl="en-US", tz=360, timeout=15)
    raw = {}
    for timeframe in ("now 7-d", "now 1-d"):
        for i in range(0, len(tm.KEYWORDS), 5):
            chunk = tm.KEYWORDS[i:i + 5]
            try:
                pt.build_payload(chunk, cat=47, timeframe=timeframe, geo=tm.REGION)
                interest = pt.interest_over_time()
                for kw in chunk:
                    if kw in interest.columns and not interest[kw].empty:
                        raw.setdefault(kw, {})[timeframe] = float(interest[kw].mean())
                    else:
                        raw.setdefault(kw, {})[timeframe] = 0.0
            except Exception as e:
                print(f"  WARN pytrends {timeframe} chunk {chunk}: {str(e)[:120]}", file=sys.stderr)
                for kw in chunk:
                    raw.setdefault(kw, {})
            time.sleep(1.0)
    for kw, d in raw.items():
        m7 = d.get("now 7-d")
        m1 = d.get("now 1-d")
        if m1 is None or m7 is None:
            OUT[kw] = {"velocity": None, "mean_1d": m1, "mean_7d": m7}
        elif m7 <= 0:
            OUT[kw] = {"velocity": None, "mean_1d": m1, "mean_7d": m7}
        else:
            OUT[kw] = {
                "velocity": round(m1 / m7, 2),
                "mean_1d": round(m1, 2),
                "mean_7d": round(m7, 2),
            }
    return raw


def probe_rss():
    results, source = asyncio.run(tm.fetch_all_rss(tm.KEYWORDS))
    rss = {}
    for r in results:
        rss[r["keyword"]] = {
            "status": r.get("status"),
            "articles": r.get("articles"),
            "recent_24h": r.get("recent_articles"),
            "weighted_count": round(r.get("weighted_count", 0.0), 1),
            "sources": r.get("sources", []),
            "source_count": len(r.get("sources", [])),
            "diversity_bonus": r.get("diversity_bonus", 0),
            "error": r.get("error"),
        }
    return rss, source


if __name__ == "__main__":
    print("[probe] pytrends 7d+1d ...", file=sys.stderr)
    probe_pytrends()
    print("[probe] google news rss 24h ...", file=sys.stderr)
    rss, rss_source = probe_rss()
    payload = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "rss_source": rss_source,
        "velocity": OUT,
        "rss": rss,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
