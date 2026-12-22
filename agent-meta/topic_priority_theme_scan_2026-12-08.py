#!/usr/bin/env python3
"""Final summary + theme blue-ocean scan for 2026-12-08 topic priority."""
import json
import re
from collections import defaultdict
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
audit = json.loads((BASE / "agent-meta/topic_priority_audit_2026-12-08.json").read_text(encoding="utf-8"))
cache = json.loads((BASE / "agent-meta/competitor-cache.json").read_text(encoding="utf-8"))

# ── theme scan on competitor cache ──────────────────────────────────────
THEMES = {
    "military": ["military", "army", "tank", "armored", "armoured", "war", "wwii", "ww1",
                 "world war", "soldier", "navy", "marine", "troop"],
    "truck": ["truck", "lorry", "van", "pickup", "semi"],
    "muscle": ["muscle", "dodge", "challenger", "camaro", "mustang", "chevelle"],
    "hypercar": ["hypercar", "supercar", "hyper"],
    "electric": ["electric", "ev ", "tesla", "byd", "electric"],
    "nascar": ["nascar", "stock car", "race car"],
    "suv": ["suv", "offroad", "off-road", "4x4"],
}
theme_count = defaultdict(int)
theme_examples = defaultdict(list)
total_shorts = 0
zero_view_titles = 0
for ch, blk in cache.items():
    if not isinstance(blk, dict) or "videos" not in blk:
        continue
    for v in blk["videos"]:
        total_shorts += 1
        title = v.get("title") or ""
        tl = title.lower()
        if not (v.get("viewCount") or 0):
            zero_view_titles += 1
        for theme, kws in THEMES.items():
            if any(k in tl for k in kws):
                theme_count[theme] += 1
                if len(theme_examples[theme]) < 6:
                    theme_examples[theme].append(title)

print("=== COMPETITOR CACHE THEME SCAN ===")
print(f"total shorts in cache: {total_shorts} | titles with viewCount=0: {zero_view_titles}")
for t, c in sorted(theme_count.items(), key=lambda x: -x[1]):
    print(f"\n  {t}: {c} shorts")
    for e in theme_examples[t]:
        print("     -", e[:100])

# ── wiki coverage for the theme brands ──────────────────────────────────
print("\n=== WIKI COVERAGE for theme brands ===")
for b in ["ford", "dodge", "chevrolet", "hummer", "jeep", "land-rover", "gmc",
          "volvo", "scania", "iveco", "mack", "subaru", "mercedes-amg", "tesla"]:
    d = BASE / "wiki/series" / b
    files = list(d.rglob("*.md")) if d.exists() else []
    withnodes = 0
    for f in files:
        t = f.read_text(encoding="utf-8", errors="replace")
        if max(len(re.findall(r"Node\s+\d+\s*:", t)), len(re.findall(r"#\d+\s*:", t)),
               len(re.findall(r"^\|\s*\d+\s*\|", t, re.M))) > 0:
            withnodes += 1
    print(f"  {b:14s} files={len(files):2d} pages_with_nodes={withnodes}")

# ── corrected top 20 detail ─────────────────────────────────────────────
print("\n=== CORRECTED TOP 20 (full detail) ===")
rows = audit["corrected_top_12"]
for i, r in enumerate(rows, 1):
    print(f"{i:2}. {r['brand']:12s} {r['model']:16s} {r['total']:5.1f} | "
          f"trend {r['trend']:4.1f} ({r['trend_src']}/{r['trend_kind']}) | "
          f"yt {r['yt']:4.1f} ({r['yt_total']}) | news {r['news']:4.1f} | "
          f"blue {r['blue']:4.1f} ({r['blue_count']}, {r['blue_src']}) | "
          f"wiki {r['wiki_page']} n={r['wiki_nodes']} hp={r['wiki_hp_count']}")

print("\n=== SCRIPT-READY SUMMARY ===")
print("usable HP:", audit.get("D7_script_ready_usable_hp"))
print("nodes but HP all ?:", audit.get("D7_script_ready_nodes_only"))
probe = audit.get("D7_generator_probe_pool", [])
reach = [g for g in probe if g["reachable"]]
print(f"generator reachable: {len(reach)}/{len(probe)} in full pool")
for g in reach:
    print("   ", g["model"], "nodes=", g["nodes"], "hp=", g["nodes_with_hp"])
