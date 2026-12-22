#!/usr/bin/env python3
"""Final checks: rich vs stub page for Ferrari 458, generator reach, generations layer."""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg

for p in sorted((BASE / "wiki/series/ferrari").glob("ferrari-458*.md")):
    t = p.read_text()
    n1 = len(re.findall(r"Node\s+\d+\s*:", t))
    n2 = len(re.findall(r"#\d+\s*:", t))
    tbl = len(re.findall(r"^\|\s*\d+\s*\|", t, re.M))
    print(f"{p.name}: {len(t)}B Node-N={n1} #-N={n2} table={tbl}")

print("\ngenerator read_series_page for Ferrari 458 Italia:")
r = sg.read_series_page("Ferrari", "458 Italia")
print("  nodes:", len(r.get("nodes", [])) if r else "NO_PAGE")
if r:
    print("  keys:", {k: (str(v)[:120]) for k, v in r.items() if k != "nodes"})

print("\ngenerator read_series_page for Ferrari 458:")
r2 = sg.read_series_page("Ferrari", "458")
print("  nodes:", len(r2.get("nodes", [])) if r2 else "NO_PAGE")

print("\nwiki/generations for porsche/mclaren/tesla/bugatti/ferrari:")
for b in ["porsche", "mclaren", "tesla", "bugatti", "ferrari"]:
    d = BASE / "wiki/generations" / b
    files = sorted(str(p.relative_to(BASE)) for p in d.rglob("*.md")) if d.exists() else []
    print(f"  {b}: {len(files)}")
    for f in files:
        print(f"     {f}")
