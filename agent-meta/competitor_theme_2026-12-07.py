#!/usr/bin/env python3
"""Competitor cache theme analysis 2026-12-07 (military / utility / JDM blue ocean)."""
import json
import re
from collections import defaultdict
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
d = json.loads((BASE / "agent-meta/competitor-cache.json").read_text())
print("cache timestamp:", d.get("timestamp"))

videos = []
for chan, block in d.items():
    if isinstance(block, dict):
        for v in block.get("videos", []) or []:
            videos.append((chan, v))
print("total cached videos:", len(videos))

THEMES = {
    "military": ["military", "army", "tank", "armored", "armour", "troop", "war", "ww1", "ww2",
                 "soldier", "navy", "warplane", "jeep", "hummer", "g-wagon", "g wagon"],
    "truck": ["truck", "lorry", "pickup", "semi", "hauler", "tractor"],
    "supercar": ["ferrari", "lamborghini", "mclaren", "bugatti", "porsche", "hypercar",
                 "supercar", "gt3", "gt2", "le mans", "lemans"],
    "jdm": ["nissan", "toyota", "honda", "mazda", "skyline", "gt-r", "gtr", "supra", "rx-7",
            "rx7", "evo", "civic", "corolla", "s13", "s14", "r34", "r33", "jdm"],
    "muscle": ["muscle", "dodge", "challenger", "charger", "camaro", "mustang", "corvette",
               "camaro", "pony", "hem"],
}
counts = defaultdict(lambda: {"shorts": 0, "viral": 0, "views": 0, "top": []})
for chan, v in videos:
    t = (v.get("title") or "").lower()
    views = v.get("viewCount") or 0
    try:
        views = int(views)
    except Exception:
        views = 0
    viral = views >= 1_000_000
    for theme, kws in THEMES.items():
        if any(k in t for k in kws):
            c = counts[theme]
            c["shorts"] += 1
            c["views"] += views
            if viral:
                c["viral"] += 1
            c["top"].append((views, chan, v.get("title") or ""))

print("\n=== THEME COUNTS (competitor cache, both channels) ===")
for theme, c in sorted(counts.items(), key=lambda x: -x[1]["views"]):
    print(f"  {theme:<10} shorts={c['shorts']:<4} viral(>=1M)={c['viral']:<4} views={c['views']:,}")
    for views, chan, title in sorted(c["top"], reverse=True)[:4]:
        print(f"       {views:>10,} views [{chan}] {title[:80]}")

print("\n=== MILITARY / TRUCK top 12 ===")
mt = counts["military"]["top"] + counts["truck"]["top"]
for views, chan, title in sorted(mt, reverse=True)[:12]:
    print(f"  {views:>10,} views [{chan}] {title[:90]}")

print("\n=== wiki coverage for military theme brands ===")
for b in ["ford", "dodge", "hummer", "jeep", "land rover", "chevrolet", "mercedes-amg",
          "gmc", "mack", "volvo", "scania", "iveco"]:
    d1 = BASE / "wiki/series" / b
    n = len(list(d1.rglob("*.md"))) if d1.exists() else 0
    print(f"  wiki/series/{b:<14} {'MISSING' if n == 0 else str(n) + ' files'}")
