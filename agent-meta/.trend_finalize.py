#!/usr/bin/env python3
"""Recompute velocity for trend RSS probe WITHOUT re-fetching RSS.
- Reads agent-meta/.trend_rss_probe.json (raw weighted_count etc.)
- Recomputes velocity two ways:
  (a) script-exact: t.calc_velocity with full load_history()
  (b) day-level: average of per-day max weighted_count over prior days, today excluded
- Compares against today's 01:00 HKT RSS run stored in trend-history.jsonl
- Does NOT write to trend-history.jsonl
"""
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import trend_monitor_v3 as t  # noqa: E402

PROBE = BASE / "agent-meta" / ".trend_rss_probe.json"
HISTORY = BASE / "agent-meta" / "trend-history.jsonl"
OUT = BASE / "agent-meta" / ".trend_rss_final.json"


def load_history_entries():
    """Return {keyword: [entry, ...]} raw, all entries (no cutoff)."""
    hist = defaultdict(list)
    if not HISTORY.exists():
        return hist
    for line in HISTORY.read_text(encoding="utf-8").split("\n"):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        hist[e.get("keyword", "")].append(e)
    return hist


def main():
    probe = json.loads(PROBE.read_text(encoding="utf-8"))
    raw_hist = load_history_entries()
    today = datetime.now().strftime("%Y-%m-%d")

    # (a) script-exact velocity (full load_history, includes today's 01:00 row)
    script_hist = t.load_history()

    rows = []
    for i, r in enumerate(probe["results"], 1):
        kw = r["keyword"]
        wc = float(r["weighted_count"])

        vel_a = t.calc_velocity(kw, script_hist, wc)

        # (b) day-level avg of prior days (today excluded), per-day max
        per_day = defaultdict(float)
        for e in raw_hist.get(kw, []):
            ts = str(e.get("ts", ""))
            day = ts[:10]
            if day == today:
                continue
            v = float(e.get("weighted_count", 0) or 0)
            if v > per_day[day]:
                per_day[day] = v
        days = sorted(per_day.items())[-t.HISTORY_DAYS:]
        if days:
            avg = sum(v for _, v in days) / len(days)
            vel_b = min(max(wc / avg, 0.3), 2.0) if avg > 0 else 2.0
        else:
            vel_b = 1.0

        # today's 01:00 run entry for this keyword
        today_rows = [e for e in raw_hist.get(kw, []) if str(e.get("ts", "")).startswith(today)]
        prior_today = None
        if today_rows:
            prior_today = {
                "ts": today_rows[-1].get("ts"),
                "weighted_count": float(today_rows[-1].get("weighted_count", 0) or 0),
                "recent_articles": today_rows[-1].get("recent_articles"),
                "sources": len(today_rows[-1].get("sources", [])),
            }

        rows.append({
            "rank": i,
            "keyword": kw,
            "score_script": r["score"],
            "velocity_script_exact": round(vel_a, 2),
            "velocity_daylevel": round(vel_b, 2),
            "sources_count": r["sources_count"],
            "recent_articles": r["recent_articles"],
            "weighted_count": r["weighted_count"],
            "total_items": r["total_items"],
            "diversity_bonus": r["diversity_bonus"],
            "status": r["status"],
            "error": r["error"],
            "history_days_used": [d for d, _ in days],
            "prior_0100_run": prior_today,
        })

    out = {
        "probe_ts": probe["probe_ts"],
        "rss_source": probe["rss_source"],
        "spike_threshold": probe["spike_threshold"],
        "spikes": [r["keyword"] for r in rows if r["score_script"] >= probe["spike_threshold"]],
        "rows": rows,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("PROBE_TS:", out["probe_ts"])
    print("SPIKES:", out["spikes"])
    print("RK | KEYWORD | SCORE | VEL(script) | VEL(day) | SRC | RECENT | WC | 0100RUN_WC")
    for r in rows:
        p = r["prior_0100_run"]
        pw = "%.2f" % p["weighted_count"] if p else "none"
        print("%2d | %-18s | %3d | %5.2fx | %5.2fx | %3d | %4d | %8.2f | %s" % (
            r["rank"], r["keyword"], r["score_script"],
            r["velocity_script_exact"], r["velocity_daylevel"],
            r["sources_count"], r["recent_articles"], r["weighted_count"], pw))
    print("OUT:", str(OUT))


if __name__ == "__main__":
    main()
