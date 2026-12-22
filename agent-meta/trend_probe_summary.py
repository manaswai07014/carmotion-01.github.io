"""Summarize trend probe JSON -> compact ranked table (read-only)."""
import json
import sys

with open("/tmp/trend_probe.json", encoding="utf-8") as f:
    d = json.load(f)

vel = d["velocity"]
rss = d["rss"]


def diversity_bonus(n):
    # mirrors trend_monitor_v3.source_diversity_bonus exactly (line 258-267)
    if n >= 8:
        return 20
    if n >= 5:
        return 10
    if n >= 3:
        return 5
    return 0


rows = []
for kw, v in vel.items():
    r = rss.get(kw, {})
    sc = r.get("source_count", 0)
    rows.append({
        "keyword": kw,
        "mean_1d": v.get("mean_1d"),
        "mean_7d": v.get("mean_7d"),
        "velocity": v.get("velocity"),
        "rss_status": r.get("status"),
        "rss_articles": r.get("articles"),
        "rss_recent24h": r.get("recent_24h"),
        "rss_weighted": r.get("weighted_count"),
        "source_count": sc,
        "diversity_bonus": diversity_bonus(sc) if r.get("status") == "google_news" else 0,
        "rss_error": r.get("error"),
        "sources": r.get("sources", [])[:12],
    })

rows.sort(key=lambda x: (x["mean_7d"] or 0), reverse=True)

print(f"{'keyword':<20}{'7d_mean':>9}{'1d_mean':>9}{'vel':>7}{'src':>6}{'24h':>5}{'arts':>6}{'div':>5}")
print("-" * 72)
for r in rows:
    vel_s = "n/a" if r["velocity"] is None else f"{r['velocity']:.2f}x"
    v1 = "-" if r["mean_1d"] is None else f"{r['mean_1d']:.1f}"
    v7 = "-" if r["mean_7d"] is None else f"{r['mean_7d']:.1f}"
    print(f"{r['keyword']:<20}{v7:>9}{v1:>9}{vel_s:>7}{r['source_count']:>6}{r['rss_recent24h']:>5}{r['rss_articles']:>6}{r['diversity_bonus']:>5}")

print()
print("RSS failures:", [kw for kw, r in rss.items() if r.get("status") != "google_news"])
print()
print("Top source lists (24h-window distinct sources):")
for r in rows[:8]:
    print(f"  {r['keyword']}: {r['source_count']} src | {', '.join(r['sources'][:8])}")
