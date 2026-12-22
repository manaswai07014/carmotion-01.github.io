#!/usr/bin/env python3
"""Topic Priority V2 — check a few specific candidates' scores + raw brief lines. Read-only."""
import json
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
final = json.loads((BASE / "agent-meta" / "topic_priority_final_2026-12-11.json").read_text(encoding="utf-8"))
audit = json.loads((BASE / "agent-meta" / "topic_priority_audit_2026-12-11.json").read_text(encoding="utf-8"))

targets = ["Nissan GT-R R34", "Nissan GT-R R35", "Dodge Challenger", "Honda NSX",
           "Mercedes AMG GT", "Mazda RX-7", "Toyota Supra", "KTM X-Bow", "Bugatti Veyron"]
print("=== scores for selected candidates (in top-20 pool) ===")
for r in final["top"]:
    if f"{r['brand']} {r['model']}" in targets:
        wiki = r["wiki"]
        w = (f"{wiki['path'].split('wiki/series/')[-1]} nodes={wiki['nodes']} hp={wiki['hp']} flat={wiki['generator_flat']}"
             if wiki else "NONE")
        print(f"  {r['brand']} {r['model']:<16} total={r['total']} trend={r['trend_pts']}({r['trend_src']}) "
              f"news={r['news_count']} blue={r['blue_total']}({r['blue_src']}) gen={r['gen_reachable']}/{r['gen_nodes']} | {w}")

print("\n=== brief lines 3, 6, 9, 15 ===")
for t in audit["news_titles"]:
    if t["n"] in (3, 6, 9, 15):
        print(f"  #{t['n']} [{t['source']}] {t['title']}")
