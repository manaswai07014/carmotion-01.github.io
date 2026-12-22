#!/usr/bin/env python3
"""Topic Priority V2 — final census snapshot for the 2026-12-11 delivery. Read-only."""
import sqlite3
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
WIKI = BASE / "wiki" / "series"
BRANDS = BASE / "wiki" / "brands"
GEN = BASE / "wiki" / "generations"

series = sorted(WIKI.rglob("*.md"))
brand_files = sorted(BRANDS.rglob("*.md"))
gen_files = sorted(GEN.rglob("*.md")) if GEN.exists() else []

print(f"wiki/series files: {len(series)}")
print(f"wiki/brands files: {len(brand_files)}")
print(f"wiki/generations files: {len(gen_files)}")
print("\nwiki/brands brand dirs:")
for d in sorted(p for p in BRANDS.iterdir() if p.is_dir()):
    print(f"  {d.name}/ ({len(list(d.rglob('*.md')))} md)")
print("\nwiki/brands single-file:")
for f in sorted(p for p in BRANDS.iterdir() if p.is_file()):
    print(f"  {f.name}")

c = sqlite3.connect(BASE / "data" / "cars.db")
print("\nDB counts:")
for t in ("brands", "series", "generations"):
    try:
        print(f"  {t}: {c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
    except Exception as e:
        print(f"  {t}: ERROR {e}")
try:
    print("  published:", c.execute("SELECT COUNT(*) FROM generations WHERE status='published'").fetchone()[0])
    print("  draft:", c.execute("SELECT COUNT(*) FROM generations WHERE status='draft'").fetchone()[0])
except Exception as e:
    print("  status split: ERROR", e)
c.close()
