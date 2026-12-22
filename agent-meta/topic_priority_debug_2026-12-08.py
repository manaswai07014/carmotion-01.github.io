#!/usr/bin/env python3
"""Debug: candidate pool composition + Tesla wiki page contents."""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv  # noqa: E402

trends = tpv.load_trend_report()
cands = tpv.expand_candidates(trends)
print("=== PRODUCTION CANDIDATE POOL (%d) ===" % len(cands))
for i, (b, m, t) in enumerate(cands):
    print(f"{i:3}. {b:16s} {m:18s} trend={t}")

# Tesla brand series actually present
print("\n=== BRAND_SERIES['Tesla'] ===")
print(tpv.BRAND_SERIES["Tesla"])

# Which trend keyword seeds which brand
print("\n=== TREND KEYWORD -> BRAND MAPPING ===")
for brand, score in sorted(trends.items(), key=lambda x: -x[1]):
    hit = None
    for bkey in tpv.BRAND_SERIES:
        if bkey.lower() in brand.strip().lower() or brand.strip().lower() in bkey.lower():
            hit = bkey
            break
    print(f"{brand:20s} {score:4d} -> {hit}")

# Tesla wiki pages
tesla_dir = BASE / "wiki/series/tesla"
print("\n=== wiki/series/tesla/ contents ===")
for f in sorted(tesla_dir.rglob("*.md")):
    txt = f.read_text(encoding="utf-8", errors="replace")
    n1 = len(re.findall(r"Node\s+\d+\s*:", txt))
    n2 = len(re.findall(r"#\d+\s*:", txt))
    n3 = len(re.findall(r"^\|\s*\d+\s*\|", txt, re.M))
    print(f"{f.relative_to(BASE)}  {f.stat().st_size}B  nodes(3 formats)={max(n1,n2,n3)}")

# Tesla node headers
p = tesla_dir / "tesla-models.md"
if p.exists():
    txt = p.read_text(encoding="utf-8", errors="replace")
    hdrs = re.findall(r"^.*?#\d+\s*:.*$", txt, re.M)
    print("\n=== tesla-models.md node headers (%d) ===" % len(hdrs))
    for h in hdrs[:30]:
        print("  ", h.strip()[:110])
    # lines mentioning Model S / Model 3
    print("\n=== Model S / Model 3 lines ===")
    for line in txt.split("\n"):
        if re.search(r"Model\s*[SX3Y]\b", line):
            print("  ", line.strip()[:130])

# generator reach for tesla models
try:
    import script_generator as sg
    for m in ["Model S", "Model 3", "Model X", "Model Y", "Roadster"]:
        r = sg.read_series_page("Tesla", m)
        print(f"generator read_series_page('Tesla','{m}') -> nodes={len(r.get('nodes',[])) if r else 0}")
except Exception as e:
    print("generator err:", type(e).__name__, e)
