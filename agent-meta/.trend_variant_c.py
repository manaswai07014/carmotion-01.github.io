#!/usr/bin/env python3
"""Variant C: script-exact calc_velocity but with TODAY's earlier runs excluded.

Rationale: the script's RSS branch computes velocity BEFORE calling
save_today_to_history(), so today's earlier RSS runs are NOT part of the
baseline for a faithful reproduction of "what the report would have shown
if the RSS branch had been the primary source at 07:22".

Also audits calc_velocity's baseline semantics:
  script uses days[-HISTORY_DAYS:] -> last 7 ROWS (= last 7 runs), not 7 days.
Reads only; never writes trend-history.jsonl.
"""
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import trend_monitor_v3 as t  # noqa: E402

HISTORY = BASE / "agent-meta" / "trend-history.jsonl"
PROBE_FINAL = BASE / "agent-meta" / ".trend_rss_final.json"
OUT = BASE / "agent-meta" / ".trend_variant_c.json"


def raw_entries():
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
    pf = json.loads(PROBE_FINAL.read_text(encoding="utf-8"))
    raw = raw_entries()
    today = datetime.now().strftime("%Y-%m-%d")

    # history without today's rows, script's load_history cutoff still applied
    hist_notoday = defaultdict(list)
    for kw, entries in raw.items():
        kept = []
        for e in entries:
            ts = str(e.get("ts", ""))
            if ts.startswith(today):
                continue
            kept.append(e)
        # apply script's 8-day cutoff on ts
        from datetime import timedelta
        cutoff = datetime.now() - timedelta(days=t.HISTORY_DAYS + 1)
        final = []
        for e in kept:
            try:
                ts = datetime.fromisoformat(e.get("ts", "2000-01-01"))
            except Exception:
                continue
            if ts < cutoff:
                continue
            final.append({
                "ts": e.get("ts", ""),
                "weighted_count": e.get("weighted_count", 0),
                "sources": e.get("sources", []),
            })
        hist_notoday[kw] = final

    rows = []
    for r in pf["rows"]:
        kw = r["keyword"]
        wc = float(r["weighted_count"])
        vel_c = t.calc_velocity(kw, hist_notoday, wc)
        div = t.source_diversity_bonus([1] * r["sources_count"])
        score_c = min(int(wc * vel_c + div), 100)

        # baseline audit: how many rows & how many distinct days behind
        base_rows = hist_notoday.get(kw, [])
        base_days = sorted({str(e.get("ts", ""))[:10] for e in base_rows})
        past7 = [e["weighted_count"] for e in base_rows[-t.HISTORY_DAYS:] if e.get("weighted_count", 0) > 0]

        rows.append({
            "keyword": kw,
            "velocity_excl_today": round(vel_c, 2),
            "score_recomputed": score_c,
            "script_score_incl_today": r["score_script"],
            "sources_count": r["sources_count"],
            "recent_articles": r["recent_articles"],
            "weighted_count": r["weighted_count"],
            "baseline_rows_used": len(past7),
            "baseline_distinct_days": len(base_days),
            "baseline_day_span": (base_days[0], base_days[-1]) if base_days else None,
            "baseline_avg_wc": round(sum(past7) / len(past7), 2) if past7 else None,
        })

    rows.sort(key=lambda x: (-x["score_recomputed"], x["keyword"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i

    out = {
        "probe_ts": pf["probe_ts"],
        "method": "script calc_velocity, today's earlier RSS runs excluded from baseline",
        "spikes_ge_70": [r["keyword"] for r in rows if r["score_recomputed"] >= 70],
        "rows": rows,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    print("PROBE_TS:", out["probe_ts"])
    print("SPIKES_GE_70:", out["spikes_ge_70"])
    print("RK | KEYWORD | SCORE_C | VEL_C | SRC | RECENT | WC | BASE_ROWS | BASE_DAYS | BASE_AVG")
    for r in rows:
        print("%2d | %-18s | %6d | %5.2fx | %3d | %4d | %8.2f | %9d | %9d | %s" % (
            r["rank"], r["keyword"], r["score_recomputed"], r["velocity_excl_today"],
            r["sources_count"], r["recent_articles"], r["weighted_count"],
            r["baseline_rows_used"], r["baseline_distinct_days"], r["baseline_avg_wc"]))
    print("OUT:", str(OUT))


if __name__ == "__main__":
    main()
