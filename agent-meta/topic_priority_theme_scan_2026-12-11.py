#!/usr/bin/env python3
"""Topic Priority V2 — competitor cache theme scan — 2026-12-11.

Read-only: scans agent-meta/competitor-cache.json video titles for themes and
prints per-brand / per-theme shorts counts. Also reports whether viewCount data
is usable (today's cache may have zeros).
"""
import json, re
from collections import Counter
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
cache = json.loads((BASE / "agent-meta" / "competitor-cache.json").read_text(encoding="utf-8"))

THEMES = {
    "military": ["military", "army", "tank", "armored", "armour", "wwii", "world war",
                 "soviet", "german army", "battlefield", "artillery", "troops", "war"],
    "truck": ["truck", "lorry", "hauler", "semi", "pickup"],
    "motorcycle": ["motorcycle", "bike", "moto", "dirt bike", "scooter"],
    "hypercar": ["hypercar", "supercar", "gt3", "gt2", "lemans", "wec", "gt1"],
    "record-holders": ["record holder", "record-breaking", "longest", "fastest", "biggest"],
}

brand_counts = Counter()
theme_counts = Counter()
theme_videos = {k: [] for k in THEMES}
total_shorts = 0
zero_view = 0
view_present = 0

for ch, block in cache.items():
    if not isinstance(block, dict):
        continue
    for v in block.get("videos", []) or []:
        total_shorts += 1
        title = (v.get("title") or "")
        tl = title.lower()
        vc = v.get("viewCount")
        if vc in (0, None, "0"):
            zero_view += 1
        else:
            view_present += 1
        for b in ["bugatti", "mclaren", "aston martin", "maserati", "bentley", "rolls royce",
                  "ferrari", "porsche", "lamborghini", "bmw", "mercedes", "nissan", "toyota",
                  "honda", "audi", "tesla", "ford", "chevrolet", "dodge", "jeep", "subaru",
                  "mazda", "volkswagen", "range rover", "ktm", "scania", "volvo", "iveco",
                  "gmc", "hummer", "land rover"]:
            if b in tl:
                brand_counts[b] += 1
        for theme, kws in THEMES.items():
            if any(k in tl for k in kws):
                theme_counts[theme] += 1
                if len(theme_videos[theme]) < 6:
                    theme_videos[theme].append({"channel": ch, "title": title,
                                                 "views": vc, "published": v.get("publishedAt")})

print(f"cache timestamp: {cache.get('timestamp')}")
print(f"total shorts in cache: {total_shorts} | with viewCount>0: {view_present} | zero/None: {zero_view}")
print("\n=== theme shorts counts ===")
for t, c in theme_counts.most_common():
    print(f"  {t}: {c}")
print("\n=== brand shorts counts (top 20) ===")
for b, c in brand_counts.most_common(20):
    print(f"  {b}: {c}")
print("\n=== sample titles per theme ===")
for t, vs in theme_videos.items():
    print(f"  -- {t} --")
    for v in vs:
        print(f"     [{v['channel']}] {v['title'][:80]} | views={v['views']} | {v['published']}")

# wiki coverage for the theme brands
WIKI = BASE / "wiki" / "series"
print("\n=== wiki/series coverage for theme brands ===")
for b in ["scania", "volvo", "iveco", "gmc", "hummer", "jeep", "land-rover", "land_rover",
          "ford", "dodge", "chevrolet", "mercedes-amg", "range-rover", "mack", "volkswagen"]:
    d = WIKI / b
    n = len(list(d.rglob("*.md"))) if d.exists() else 0
    print(f"  wiki/series/{b}: {'MISSING' if n == 0 else str(n) + ' files'}")
