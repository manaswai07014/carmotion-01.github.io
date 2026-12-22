#!/usr/bin/env python3
"""Verify McLaren 720S HP fields + wiki data errors + competitor-cache theme analysis + YT quota."""
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg

print("=" * 100)
print("A. McLaren 720S — FULL NODE DUMP (the only script-ready candidate)")
print("=" * 100)
res = sg.read_series_page("McLaren", "720S")
print(f"production: {res.get('production')}")
print(f"engine    : {res.get('engine')}")
print(f"hp        : {res.get('hp')}")
print(f"layout    : {res.get('layout')}")
print(f"source_url: {res.get('source_url')}")
print()
for i, n in enumerate(res.get("nodes", []), 1):
    print(f"  node {i}: {n}")

print()
print("=" * 100)
print("B. WIKI PAGE DATA ERROR CHECK (Overview lines)")
print("=" * 100)
CHECK = [
    ("wiki/series/porsche/911/911.md", "Porsche 911"),
    ("wiki/series/porsche/boxster/boxster.md", "Porsche Boxster"),
    ("wiki/series/porsche/panamera/panamera.md", "Porsche Panamera"),
    ("wiki/series/porsche/taycan/taycan.md", "Porsche Taycan"),
    ("wiki/series/mclaren/mclaren-720s.md", "McLaren 720S"),
    ("wiki/series/bugatti/bugatti-chiron.md", "Bugatti Chiron"),
    ("wiki/series/bugatti/bugatti-veyron.md", "Bugatti Veyron"),
    ("wiki/series/ferrari/ferrari-458.md", "Ferrari 458"),
    ("wiki/series/ferrari/ferrari-laferrari.md", "Ferrari LaFerrari"),
    ("wiki/series/ferrari/ferrari-f40.md", "Ferrari F40"),
    ("wiki/series/honda/nsx/nsx.md", "Honda NSX"),
    ("wiki/series/nissan/gt-r/gt-r.md", "Nissan GT-R"),
    ("wiki/series/mercedes-amg/amg_gt/amg_gt.md", "Mercedes AMG GT"),
]
for rel, label in CHECK:
    p = BASE / rel
    if not p.exists():
        print(f"\n{label}: MISSING {rel}")
        continue
    txt = p.read_text(encoding="utf-8", errors="replace")
    print(f"\n{label}  [{rel}]  {p.stat().st_size} B")
    for line in txt.splitlines():
        low = line.lower()
        if any(k in low for k in ("production", "year", "engine", "overview", "source", "hp", "horsepower")):
            if line.strip():
                print(f"    {line.strip()[:160]}")

print()
print("=" * 100)
print("C. COMPETITOR CACHE THEME ANALYSIS")
print("=" * 100)
cache_p = BASE / "agent-meta/competitor-cache.json"
if not cache_p.exists():
    print("competitor-cache.json MISSING")
else:
    d = json.loads(cache_p.read_text(encoding="utf-8"))
    print(f"cache timestamp: {d.get('timestamp')}")
    themes = {
        "Military/Utility": ["military", "tank", "armor", "armored", "scania", "truck", "tractor", "volga", "deere", "jeep", "hummer"],
        "JDM": ["nissan", "gtr", "skyline", "supra", "honda", "toyota", "mazda", "rx-7", "sylvia", "impreza"],
        "German": ["bmw", "mercedes", "benz", "audi", "porsche", "vw", "volkswagen", "golf", "passat", "opel"],
        "Italian": ["ferrari", "lamborghini", "mclaren", "bugatti", "maserati", "alfa", "fiat", "lancia"],
        "British": ["aston", "bentley", "rolls", "jaguar", "land rover", "mini"],
        "American": ["ford", "chevrolet", "dodge", "tesla", "corvette", "mustang", "cadillac"],
        "Motorcycle": ["motorcycle", "bike", "yamaha", "honda", "harley", "ducati", "ktm", "suzuki", "royal enfield"],
    }
    wiki_root = BASE / "wiki" / "series"
    for ch, label in (("kiz", "@kizzombie"), ("moto", "@motomorfosis")):
        if ch not in d:
            print(f"[{label}] key '{ch}' missing in cache (keys={list(d.keys())})")
            continue
        shorts = [x for x in d[ch]["videos"] if x.get("is_short")]
        print(f"\n== {label}  shorts total={len(shorts)}  subs={d[ch].get('subs')}")
        for name, kws in themes.items():
            hits = [s for s in shorts if any(k in str(s.get("title", "")).lower() for k in kws)]
            viral = [s for s in hits if s.get("view_count", 0) > 1_000_000]
            top = max((s.get("view_count", 0) for s in hits), default=0)
            if hits:
                print(f"   {name:18s} {len(hits):3d} shorts, {len(viral):3d} viral, top {top:,}")

    # theme -> our wiki coverage
    print("\n== THEME -> OUR WIKI COVERAGE (rglob, content-aware)")
    theme_paths = {
        "Military/Utility": ["military", "tank", "armored", "armour", "scania", "truck", "tractor", "jeep", "hummer", "dodge"],
        "JDM": ["nissan", "honda", "toyota", "mazda", "subaru"],
        "German": ["bmw", "mercedes", "audi", "porsche", "volkswagen", "vw"],
        "Italian": ["ferrari", "lamborghini", "mclaren", "bugatti", "maserati", "aston"],
        "British": ["aston", "bentley", "rolls", "jaguar", "land-rover"],
        "American": ["ford", "chevrolet", "dodge", "tesla", "corvette"],
        "Motorcycle": ["motorcycle", "yamaha", "harley", "ducati", "ktm", "suzuki"],
    }
    files = list(wiki_root.rglob("*.md"))
    for name, keys in theme_paths.items():
        matched = [p for p in files if any(k in str(p).lower() for k in keys)]
        withnodes = 0
        for p in matched:
            t = p.read_text(encoding="utf-8", errors="replace")
            if len(re.findall(r"Node\s+\d+\s*:", t, re.IGNORECASE)) > 0:
                withnodes += 1
        print(f"   {name:18s} pages={len(matched):3d}  with-nodes={withnodes:3d}  "
              f"(stub rate {100 - (withnodes*100//max(len(matched),1))}%)")

    # 7-day early warning
    print("\n== 7-DAY EARLY WARNING")
    cut = datetime.utcnow() - timedelta(days=7)
    def pdt(s):
        try:
            return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        except Exception:
            return None
    for ch, label in (("kiz", "@kizzombie"), ("moto", "@motomorfosis")):
        if ch not in d:
            continue
        shorts = [x for x in d[ch]["videos"] if x.get("is_short")]
        r = [s for s in shorts if (pdt(s.get("published_at")) and pdt(s.get("published_at")).replace(tzinfo=None) >= cut)]
        r.sort(key=lambda x: x.get("published_at", ""), reverse=True)
        print(f"   {label}: {len(r)} shorts in last 7 days")
        for s in r[:6]:
            print(f"      {str(s.get('published_at',''))[:10]}  {s.get('view_count',0):>9,} views  {str(s.get('title',''))[:62]}")

print()
print("=" * 100)
print("D. YOUTUBE API QUOTA PROBE (2 queries only)")
print("=" * 100)
key = ""
env = BASE / ".env"
if env.exists():
    for line in env.read_text().splitlines():
        if line.startswith("GOOGLE_API_KEY="):
            key = line.split("=", 1)[1].strip()
# TLS verification disabled to MIRROR the project's existing production pattern
# (scripts/topic_priority_v2.py + scripts/script_generator.py both use the same
# ssl._create_unverified_context() for Google APIs). Same host, same API key,
# read-only probe — kept consistent so the audit reflects production behaviour.
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
for q in ("Porsche Boxster evolution", "McLaren 720S evolution"):
    url = ("https://www.googleapis.com/youtube/v3/search?part=snippet"
           f"&q={urllib.parse.quote(q)}&type=video&order=viewCount&maxResults=3&key={key}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            data = json.loads(r.read())
            print(f"   HTTP {r.status}  q='{q}'  totalResults={data.get('pageInfo',{}).get('totalResults')}")
    except urllib.error.HTTPError as e:
        print(f"   HTTP {e.code}  q='{q}'  -> {e.reason}  (429 = quota exhausted)")
    except Exception as e:
        print(f"   ERROR q='{q}': {type(e).__name__}: {e}")
