#!/usr/bin/env python3
"""Probe read_series_page() return structure + generator end-to-end reachability."""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg

NODE_RE = re.compile(r"Node\s+\d+\s*:", re.IGNORECASE)

TARGETS = [
    ("Porsche", "911"), ("Porsche", "Boxster"), ("Porsche", "Panamera"),
    ("Porsche", "Taycan"), ("Porsche", "718 Cayman"),
    ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"),
    ("Bugatti", "Chiron"), ("Bugatti", "Veyron"), ("Bugatti", "Divo"),
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"),
    ("BMW", "M3"), ("Tesla", "Model S"), ("Tesla", "Roadster"), ("Tesla", "Model 3"),
    ("Mercedes", "AMG GT"), ("Honda", "NSX"), ("Nissan", "GT-R R35"),
    ("Toyota", "Supra"), ("Ford", "GT41"),
]

print("=" * 100)
print("read_series_page() STRUCTURE PROBE")
print("=" * 100)
for brand, model in TARGETS:
    try:
        res = sg.read_series_page(brand, model)
    except Exception as e:
        print(f"{brand} {model:14s} -> EXCEPTION {type(e).__name__}: {e}")
        continue
    if res is None:
        print(f"{brand} {model:14s} -> None (NO PAGE)")
        continue
    keys = list(res.keys()) if isinstance(res, dict) else [type(res).__name__]
    nodes = res.get("nodes") if isinstance(res, dict) else None
    n_count = len(nodes) if isinstance(nodes, list) else 0
    # HP availability
    hp_unknown = 0
    if isinstance(nodes, list):
        for n in nodes:
            if isinstance(n, dict):
                vals = " ".join(str(v) for v in n.values())
                if "?" in vals:
                    hp_unknown += 1
    print(f"{brand} {model:14s} -> keys={keys}")
    print(f"{'':22s} nodes={n_count} (hp '?' in {hp_unknown}/{n_count})")
    for k in ("production_years", "engine", "overview", "title", "source"):
        if isinstance(res, dict) and k in res:
            v = str(res[k])
            print(f"{'':22s} {k}: {v[:150]}")

print()
print("=" * 100)
print("WIKI LAYER MATURITY AUDIT (wiki/series)")
print("=" * 100)
root = BASE / "wiki" / "series"
files = sorted(root.rglob("*.md"))
total = len(files)
stub = 0
withnodes = 0
withhp = 0
sizes = []
for p in files:
    txt = p.read_text(encoding="utf-8", errors="replace")
    sizes.append(len(txt))
    n = len(NODE_RE.findall(txt))
    if n > 0:
        withnodes += 1
    if len(txt) < 900:
        stub += 1
    # hp-like numeric present?
    if re.search(r"(?:hp|horsepower|馬力)\D{0,12}\d{3,4}", txt, re.IGNORECASE):
        withhp += 1
print(f"total .md files        : {total}")
print(f"stub (<900 bytes)      : {stub} ({stub*100//max(total,1)}%)")
print(f"with real nodes        : {withnodes} ({withnodes*100//max(total,1)}%)")
print(f"with numeric HP field  : {withhp} ({withhp*100//max(total,1)}%)")
sizes.sort()
print(f"median size            : {sizes[len(sizes)//2] if sizes else 0} B")
print(f"files >= 900 B         : {sum(1 for s in sizes if s >= 900)}")
print(f"files >= 1500 B        : {sum(1 for s in sizes if s >= 1500)}")
print()
print("TOP 20 LARGEST series pages (most likely script-ready):")
for p in sorted(files, key=lambda q: -q.stat().st_size)[:20]:
    txt = p.read_text(encoding="utf-8", errors="replace")
    n = len(NODE_RE.findall(txt))
    print(f"   {p.stat().st_size:6d} B  {n:2d} nodes  {p.relative_to(BASE)}")
