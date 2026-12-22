#!/usr/bin/env python3
import json
d = json.load(open("/tmp/audit2_2026-12-10.json"))
print("=== NEWS ITEMS:", d["news_item_count"], "| WIKI series:", d["wiki_series_total"],
      "node-bearing:", d["wiki_node_bearing"], "stubs:", d["wiki_stub_count"])
print("=== generator flat-reachable with nodes:",
      len(d["generator_flat_with_nodes"]), "of", len(d["generator_flat_reachable"]))
print("=== wiki/generations:", d["wiki_generations"])
if "generator_probe_error" in d:
    print("!! generator probe error:", d["generator_probe_error"])
print()
print("=== CORRECTED TOP 20 (RSSv3 real trend + strict model news + LIVE/cache blue ocean) ===")
for i, r in enumerate(d["corrected_top"], 1):
    w = r["wiki"]
    wtxt = f"{w['path'].split('wiki/series/')[-1]} nodes={w['nodes']} hp={w['hp']} {w['bytes']}B" if w else "NO PAGE"
    nh = "; ".join(f"#{h['n']} {h['title'][:55]}" for h in r["news_hits"]) or "0 model-level hits"
    g = "GEN-OK" if r["gen_reachable"] else "GEN-NO"
    if r["gen_reachable"] and r["gen_nodes"]:
        g = f"GEN-OK/{r['gen_nodes']}n"
    print(f"{i:2}. {r['brand']} {r['model']:20} tot={r['total']:5} | trend {r['trend_pts']:4} ({r['trend_src']}) | news {r['news_pts']:2} | blue {r['blue_pts']:2} ({r['blue_total']}, {r['blue_src']}, {r['blue_note']}) | {g}")
    print(f"     wiki: {wtxt}")
    print(f"     news: {nh}")
print()
print("=== generator-reachable pages WITH nodes (flat only) ===")
for k, v in sorted(d["generator_flat_with_nodes"].items(), key=lambda x: -x[1]["nodes"]):
    print(f"  {k.split('wiki/series/')[-1]:52} nodes={v['nodes']:3} hp={v['hp']}")
print()
print("=== YT totals from today's live report ===")
for k, v in d["yt_from_report"].items():
    print(f"  {k}: {v}")
