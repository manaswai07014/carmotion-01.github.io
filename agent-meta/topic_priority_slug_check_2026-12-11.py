#!/usr/bin/env python3
"""Topic Priority V2 — slug-mismatch check for the generator + DBS page content. Read-only."""
import json, re, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg  # noqa: E402

read_paths = []
orig = Path.read_text


def traced(self, *a, **kw):
    p = str(self)
    if "/wiki/" in p:
        read_paths.append(p)
    return orig(self, *a, **kw)


Path.read_text = traced
print("=== brand key forms: 'aston martin' vs 'aston-martin' ===")
for b in ["aston martin", "aston-martin"]:
    read_paths.clear()
    res = sg.read_series_page(b, "DBS")
    f = read_paths[0].split("car-evolution-project/")[-1] if read_paths else None
    nodes = res.get("nodes") if isinstance(res, dict) else None
    print(f"  brand='{b}' -> file={f} nodes={len(nodes) if isinstance(nodes, list) else None}")
    if isinstance(nodes, list):
        for n in nodes[:3]:
            print(f"      {str(n)[:100]}")
Path.read_text = orig

p = BASE / "wiki" / "series" / "aston-martin" / "aston-martin-dbs.md"
print(f"\n=== {p.relative_to(BASE)} ===")
print(p.read_text(encoding='utf-8')[:1600])
