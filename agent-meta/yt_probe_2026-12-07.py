#!/usr/bin/env python3
"""YouTube API quota probe for corrected ranking (2026-12-07). Read-only."""
import json
import os
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv

CANDIDATES = [
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
    ("Porsche", "Panamera"), ("Porsche", "Taycan"),
    ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"),
    ("BMW", "M3"), ("Tesla", "Model 3"), ("Tesla", "Model S"),
    ("Bugatti", "Chiron"), ("Nissan", "GT-R R35"), ("Honda", "NSX"),
    ("Toyota", "Supra"), ("Mazda", "RX-7"),
]

# recover prior-report YT values
prior = {}
for p in sorted((BASE / "exports/topic-priority").glob("priority-*.md")):
    txt = p.read_text(errors="ignore")
    for m in re.finditer(r"###\s*\d*\s*[^\n]*?([A-Za-z][A-Za-z\- ]+?)\n\*\*Score.*?\*\*YT Search:\*\*\s*(\d+)\s*results", txt):
        prior[(m.group(1).strip(), p.name)] = int(m.group(2))

out = {}
print("LIVE PROBE:")
for brand, model in CANDIDATES:
    q = f"{brand} {model} evolution"
    r = tpv.yt_keyword_search(q)
    out[f"{brand} {model}"] = r
    print(f"  {brand} {model:<14} -> {r}")

print("\nPRIOR REPORT VALUES (for recovery):")
for k, v in sorted(prior.items())[-40:]:
    print(f"  {k} = {v}")
