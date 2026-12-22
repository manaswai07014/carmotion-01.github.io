"""Compute what the v3 RSS branch WOULD have produced (read-only).
Uses trend_monitor_v3.score_keyword() with the real history file.
"""
import asyncio
import json
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import trend_monitor_v3 as tm  # noqa: E402

hist = tm.load_history()
print(f"HISTORY file: {tm.HISTORY} exists={tm.HISTORY.exists()}", file=sys.stderr)
if tm.HISTORY.exists():
    print(f"  bytes={tm.HISTORY.stat().st_size} lines={len(tm.HISTORY.read_text(encoding='utf-8').strip().splitlines())}", file=sys.stderr)
    print(f"  keywords with history: {len(hist)} -> {list(hist.keys())}", file=sys.stderr)

results, source = asyncio.run(tm.fetch_all_rss(tm.KEYWORDS))
scored = [tm.score_keyword(r, hist) for r in results]
scored.sort(key=lambda x: x["score"], reverse=True)

print(f"{'rank':<6}{'keyword':<20}{'v3_rss_score':>14}{'vel':>8}{'wc':>7}{'src':>6}{'24h':>5}")
print("-" * 66)
for i, r in enumerate(scored, 1):
    print(f"{i:<6}{r['keyword']:<20}{r['score']:>14}{r.get('velocity',1.0):>7.2f}x"
          f"{r.get('weighted_count',0):>7.1f}{len(r.get('sources',[])):>6}{r.get('recent_articles',0):>5}")

spikes = [r for r in scored if r["score"] >= tm.SPIKE_THRESHOLD]
print()
print(f"v3 RSS-branch spikes (>= {tm.SPIKE_THRESHOLD}): {len(spikes)}")
for s in spikes:
    print(f"  SPIKE {s['keyword']} score={s['score']} vel={s.get('velocity',1.0):.2f}x src={len(s.get('sources',[]))}")
print()
print("RSS branch source:", source)
