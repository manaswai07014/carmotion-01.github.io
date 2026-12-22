#!/usr/bin/env python3
"""Final spot-check: Porsche 718 Cayman wiki existence + append audit entry to wiki/log.md."""
import re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
root = BASE / "wiki" / "series"

print("=== Porsche 718 Cayman — direct filesystem check ===")
for p in sorted(root.rglob("*.md")):
    rel = str(p.relative_to(root)).lower()
    if "porsche" in rel and ("cayman" in rel or "718" in rel):
        txt = p.read_text(encoding="utf-8", errors="replace")
        n = len(re.findall(r"Node\s+\d+\s*:", txt, re.IGNORECASE))
        prod = ""
        for line in txt.splitlines():
            if "Production" in line:
                prod = line.strip()
                break
        print(f"   {p.relative_to(BASE)}  {p.stat().st_size} B  {n} nodes  | {prod}")

print()
print("=== Ferrari / Bugatti flat stubs (generator reachable but 0 nodes) ===")
for p in sorted(root.rglob("*.md")):
    rel = str(p.relative_to(root)).lower()
    if any(k in rel for k in ("ferrari-458", "ferrari-f40", "ferrari-laferrari", "ferrari-812", "ferrari-308", "bugatti-chiron", "bugatti-veyron")):
        txt = p.read_text(encoding="utf-8", errors="replace")
        n = len(re.findall(r"Node\s+\d+\s*:", txt, re.IGNORECASE))
        prod = ""
        for line in txt.splitlines():
            if "Production" in line:
                prod = line.strip()
                break
        print(f"   {p.relative_to(BASE)}  {p.stat().st_size} B  {n} nodes  | {prod}")

print()
print("=== synthetic 'Hypercar Generic' candidate check ===")
import sys
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv
prod_trend = {}
txt = (BASE / "agent-meta/trend-report.md").read_text(encoding="utf-8")
for line in txt.splitlines():
    m = re.search(r"\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)", line)
    if m:
        prod_trend[m.group(1).strip()] = int(m.group(2))
cands = tpv.expand_candidates(prod_trend)
for b, m, t in cands:
    if m == "Generic" or b.lower() in ("hypercar", "ford"):
        print(f"   candidate: brand={b!r} model={m!r} trend={t}")
print(f"   Ford GT41 present in candidate table? {any('GT41' in str(c) for c in cands)}")
print(f"   BRAND_SERIES['Ford'] = {tpv.BRAND_SERIES.get('Ford')}")
