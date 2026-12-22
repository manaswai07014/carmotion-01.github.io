#!/usr/bin/env python3
import json
d = json.load(open("/tmp/audit_2026-12-10.json"))
print("=== NEWS ITEM COUNT:", d["news_item_count"], "===")
print("=== RSS v3 TREND (top 12) ===")
for k, v in sorted(d["trend_rss_v3"].items(), key=lambda x: -x[1]["score"])[:12]:
    print(f"  {k}: {v['score']} vel={v['vel']} src={v['src']} recent={v['recent']}")
print("=== COMPETITOR LIVE ===")
for k, v in sorted(d["competitor_live"].items(), key=lambda x: -x[1]["total"]):
    print(f"  {k}: {v['total']} (k={v['kizzombie']} m={v['motomorfosis']})")
print("=== COMPETITOR CACHE (missing brands) ===")
for k in ["audi","tesla","ford","mazda","volkswagen","dodge","chevrolet","jeep","subaru","alpine"]:
    print(f"  {k}: {d['competitor_cache_counts'].get(k, 0)}")
print(f"=== WIKI: {d['wiki_series_total']} series files, {d['wiki_node_bearing']} node-bearing, {d['wiki_stub_count']} stubs, {d['generator_reachable_count']} generator-flat-reachable ===")
print("=== CORRECTED TOP 16 ===")
for i, r in enumerate(d["corrected_top"], 1):
    w = r["wiki"]
    wtxt = f"{w['path'].split('wiki/series/')[-1]} nodes={w['nodes']} hp={w['hp']} {w['bytes']}B" if w else "NO PAGE"
    nh = "; ".join(f"#{h['n']} {h['title'][:58]}" for h in r["news_hits"]) or "0 model-level hits"
    print(f"{i:2}. {r['brand']} {r['model']:22} tot={r['total']:5} | trend {r['trend_pts']:4} ({r['trend_src']}) | news {r['news_pts']:2} | blue {r['blue_pts']:2} ({r['blue_total']}, {r['blue_src']}, {r['blue_note']})")
    print(f"     wiki: {wtxt}")
    print(f"     news: {nh}")
print("=== YT totals from today's report ===")
for k, v in d["yt_from_report"].items():
    print(f"  {k}: {v}")
