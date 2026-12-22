#!/usr/bin/env python3
"""Topic Priority V2 — invisible-story + readiness census — 2026-12-11.

Read-only. Produces:
 (1) full pool rows that have >=1 strict model-level news hit
 (2) per-brand wiki/generations readiness
 (3) BRAND_SERIES coverage check against today's real news headlines
"""
import json, re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
WIKI = BASE / "wiki" / "series"

final = json.loads((AGENT / "topic_priority_final_2026-12-11.json").read_text(encoding="utf-8"))
audit = json.loads((AGENT / "topic_priority_audit_2026-12-11.json").read_text(encoding="utf-8"))

# ---------- (1) all rows with news hits ----------
print("=== FULL POOL: rows with >=1 strict model-level news hit ===")
for r in final["top"]:
    if r["news_count"]:
        hits = ", ".join(f"#{h['n']} [{h['source']}] {h['title'][:70]}" for h in r["news_hits"])
        print(f"  {r['brand']} {r['model']} | total={r['total']} | news={r['news_count']} | {hits}")

# ---------- (2) generations readiness per brand of interest ----------
print("\n=== wiki/generations readiness ===")
gen = BASE / "wiki" / "generations"
for brand in ["tesla", "porsche", "aston-martin", "aston_martin", "bmw", "mercedes-amg",
              "mercedes", "lamborghini", "ferrari", "bugatti", "mclaren"]:
    d = gen / brand
    if d.exists():
        files = sorted(d.rglob("*.md"))
        print(f"  {brand}: {len(files)} files")
    else:
        print(f"  {brand}: NO FOLDER")

# ---------- (3) BRAND_SERIES coverage vs today's headlines ----------
src = (BASE / "scripts" / "topic_priority_v2.py").read_text(encoding="utf-8", errors="replace")
bs = re.search(r"BRAND_SERIES\s*=\s*\{(.*?)\n\}", src, re.S).group(1)
brand_series = {}
for m in re.finditer(r"'([^']+)'\s*:\s*\[([^\]]*)\]", bs):
    brand_series[m.group(1)] = re.findall(r"'([^']+)'", m.group(2))

all_models = [(b, m) for b, ms in brand_series.items() for m in ms]
print("\n=== BRAND_SERIES coverage check ===")
for it in audit["news_titles"]:
    t = it["title"].lower()
    url = ""
    covered = []
    for b, m in all_models:
        mm = m.lower()
        if mm and mm in t:
            covered.append(f"{b} {m}")
    if covered:
        print(f"  brief #{it['n']:>2} [{it['source']}] {it['title'][:62]} -> IN TABLE: {covered}")
    else:
        print(f"  brief #{it['n']:>2} [{it['source']}] {it['title'][:62]} -> NOT IN TABLE")

# ---------- (4) brand-level signals in headlines without a model match ----------
print("\n=== brand-level mentions (no model match) ===")
for it in audit["news_titles"]:
    t = it["title"].lower()
    brands = [b for b in brand_series if b.lower() in t]
    if brands:
        print(f"  brief #{it['n']:>2} [{it['source']}] {it['title'][:62]} -> brands: {brands}")
