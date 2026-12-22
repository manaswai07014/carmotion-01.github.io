#!/usr/bin/env python3
"""Date arithmetic + stale census for 2026-12-05 ingestion report (read-only)."""
import datetime
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
now = datetime.datetime.now()

last_completion = datetime.datetime(2026, 6, 16, 10, 1)
print("last real completion 2026-06-16 10:01 -> %.1f days ago" % ((now - last_completion).total_seconds() / 86400))

print()
print("=== STALE (>30d) counts per layer ===")
for rel in ['wiki/brands', 'wiki/series', 'wiki/generations']:
    d = BASE / rel
    files = list(d.rglob('*.md')) if d.exists() else []
    stale = [p for p in files if (now - datetime.datetime.fromtimestamp(p.stat().st_mtime)).days > 30]
    print("%-20s total=%-4d stale>30d=%-4d (%.0f%%)" % (rel, len(files), len(stale), 100.0 * len(stale) / len(files) if files else 0))

print()
print("=== Brand pages: newest mtime + all brands ===")
bdir = BASE / 'wiki' / 'brands'
entries = []
for p in sorted(bdir.iterdir()):
    if p.is_dir():
        idx = p / 'index.md'
        if idx.exists():
            entries.append((p.name, datetime.datetime.fromtimestamp(idx.stat().st_mtime).strftime('%Y-%m-%d')))
    elif p.suffix == '.md':
        entries.append((p.name, datetime.datetime.fromtimestamp(p.stat().st_mtime).strftime('%Y-%m-%d')))
entries.sort(key=lambda x: x[1], reverse=True)
print("total brand pages:", len(entries))
for n, d in entries:
    print("  %-18s %s" % (n, d))

print()
print("=== wiki/index.md count vs DB ===")
idx = (BASE / 'wiki' / 'index.md').read_text(encoding='utf-8')
print("index says:", [ln.strip() for ln in idx.splitlines() if 'Total' in ln or 'Last Ingest' in ln])
import sqlite3
conn = sqlite3.connect(str(BASE / 'data' / 'cars.db'))
print("DB gens:", conn.execute('SELECT COUNT(*) FROM generations').fetchone()[0],
      "| brands:", conn.execute('SELECT COUNT(*) FROM brands').fetchone()[0])
conn.close()
