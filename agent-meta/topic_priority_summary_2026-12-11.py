#!/usr/bin/env python3
"""Summarise the 2026-12-11 topic priority audit JSON into a compact operator view."""
import json
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
d = json.loads((BASE / "agent-meta" / "topic_priority_audit_2026-12-11.json").read_text(encoding="utf-8"))

print("=== TREND RSS v3 (all keywords) ===")
for k, v in sorted(d["trend_rss_v3"].items(), key=lambda kv: -kv[1]["score"]):
    print(f"  {k}: {v['score']} vel={v['vel']}x src={v['src']} recent={v['recent']}")

print("\n=== Data Source section ===")
print(d.get("trend_data_source_section", "NOT FOUND"))

print("\n=== pytrends-parsed (production basis) ===")
print(d.get("trend_pytrends_parsed"))

print("\n=== News items ===")
for t in d["news_titles"]:
    print(f"  {t['n']:>2}. [{t['source']}] {t['title']}")

print("\n=== Competitor LIVE ===")
for b, v in sorted(d["competitor_live"].items(), key=lambda kv: kv[1]["total"]):
    print(f"  {b}: {v['total']} (kiz {v['kizzombie']} / moto {v['motomorfosis']})")
print("=== Competitor CACHE fallback ===")
print({k: v for k, v in sorted(d["competitor_cache_counts"].items(), key=lambda kv: -kv[1])})

print("\n=== Wiki layers ===")
print(f"  series files: {d['wiki_series_total']}, node-bearing: {d['wiki_node_bearing']}, stubs: {d['wiki_stub_count']}")
print(f"  generations: {d['wiki_generations']}")
print(f"  generator-flat reachable with nodes: {len(d['generator_flat_with_nodes'])} / {d['generator_flat_total']} flat files")
for k, v in d["generator_flat_with_nodes"].items():
    print(f"    {k}: nodes={v['nodes']} hp={v['hp']}")

print("\n=== Corrected Top 12 ===")
for i, r in enumerate(d["corrected_top"][:12], 1):
    wiki = r["wiki"]
    wtxt = "NONE"
    if wiki:
        wtxt = f"{wiki['path'].split('wiki/series/')[-1]} nodes={wiki['nodes']} hp={wiki['hp']} flat={wiki['generator_flat']}"
    print(f"  {i}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_pts']}({r['trend_src']}) | "
          f"news={r['news_count']}({r['news_pts']}) [{r['news_pts'] and ','.join(str(h['n']) for h in r['news_hits']) or '-'}] | "
          f"blue={r['blue_total']}({r['blue_src']},{r['blue_pts']},{r['blue_note']}) | gen={r['gen_reachable']}/{r['gen_nodes']} | wiki: {wtxt}")

print("\n=== brand_exists (ingestion no-op check) ===")
print(d.get("brand_exists"))

print("\n=== YT totals from today's report ===")
print(d.get("yt_from_report"))
