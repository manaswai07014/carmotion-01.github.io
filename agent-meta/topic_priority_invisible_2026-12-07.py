#!/usr/bin/env python3
"""Structurally-invisible story probe + wiki layer detail for 2026-12-07."""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv

BS = tpv.BRAND_SERIES
print("=" * 90)
print("STRUCTURAL VISIBILITY (BRAND_SERIES check)")
print("=" * 90)
CHECK = [("McLaren", "McL 820"), ("McLaren", "750S"), ("McLaren", "Artura"),
         ("Ford", "Bronco Sport"), ("Ford", "Escape"), ("Honda", "NSX"),
         ("Honda", "Prelude"), ("Tesla", "Cybercab"), ("Bentley", "Continental GT"),
         ("Porsche", "911"), ("Nissan", "GT-R"), ("Toyota", "Supra")]
for brand, model in CHECK:
    models = BS.get(brand, [])
    hit = any(model.lower() in str(m).lower() for m in models)
    print(f"  {brand:<13} {model:<18} -> {'IN table' if hit else 'NOT IN TABLE'}")

print("\n" + "=" * 90)
print("WIKI LAYER DETAIL for corrected Top 8 models")
print("=" * 90)
for brand, model in [("Porsche", "911"), ("Tesla", "Model 3"), ("Bugatti", "Chiron"),
                     ("McLaren", "570S"), ("McLaren", "600LT"), ("McLaren", "720S"),
                     ("Tesla", "Model S"), ("Ferrari", "458 Italia"),
                     ("Honda", "NSX"), ("Porsche", "718 Cayman")]:
    sb, sm = brand.lower().replace(" ", "-"), model.lower().replace(" ", "-")
    found = []
    for root in [BASE / "wiki/series", BASE / "wiki/generations"]:
        if not root.exists():
            continue
        for f in root.rglob("*.md"):
            rel = str(f.relative_to(BASE)).lower()
            if not any(sb == p or sb.replace("-", "") == p.replace("-", "") for p in rel.split("/")):
                continue
            st = f.stem.lower()
            if sm in st or sm.replace("-", "") in st.replace("-", ""):
                t = f.read_text(errors="ignore")
                hpm = re.search(r"[^\n]*[Hh]orsepower[^\n]*", t)
                found.append((str(f.relative_to(BASE)), len(t),
                              len(re.findall(r"Node\s+\d+\s*:", t)),
                              len(re.findall(r"#\d+\s*:", t)),
                              hpm.group(0).strip() if hpm else "none"))
    print(f"\n  {brand} {model}: {len(found)} page(s)")
    for rel, size, n1, n2, hp in found:
        print(f"     {rel} | {size}B | Node-N:{n1} | #-N:{n2} | HP-line: {hp[:70]}")

print("\n" + "=" * 90)
print("FORD / MCL 820 / NSX wiki coverage")
print("=" * 90)
for b in ["ford", "mclaren", "honda", "tesla", "bugatti"]:
    d = BASE / "wiki/series" / b
    files = sorted(str(p.relative_to(BASE)) for p in d.rglob("*.md")) if d.exists() else []
    print(f"  wiki/series/{b}: {'MISSING' if not d.exists() else f'{len(files)} files'}")
    for f in files:
        print(f"     {f}")
    gd = BASE / "wiki/generations" / b
    if gd.exists():
        gf = sorted(str(p.relative_to(BASE)) for p in gd.rglob("*.md"))
        print(f"  wiki/generations/{b}: {len(gf)} files")
        for f in gf:
            print(f"     {f}")
