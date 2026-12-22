#!/usr/bin/env python3
"""Read-only census probe for auto-wiki-ingestion idle run (2026-12-04)."""
import sqlite3
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
wiki = BASE / 'wiki'

brand_idx = sorted(wiki.glob('brands/*/index.md'))
brand_flat = sorted(wiki.glob('brands/*.md'))
series = sorted(wiki.glob('series/**/*.md'))
gens = sorted(wiki.glob('generations/**/*.md'))

print('=== WIKI CENSUS ===')
print(f'brand folders w/ index.md : {len(brand_idx)}')
print(f'brand single-file .md     : {len(brand_flat)}  {[p.name for p in brand_flat]}')
print(f'series pages              : {len(series)}')
print(f'generation pages          : {len(gens)}')

# STALE brand pages > 30 days
import time
now = time.time()
stale = []
for p in brand_idx + brand_flat:
    age = (now - p.stat().st_mtime) / 86400
    if age > 30:
        stale.append((age, p))
stale.sort(reverse=True)
print(f'\nSTALE brand pages (>30d)  : {len(stale)}/{len(brand_idx)+len(brand_flat)}')
for age, p in stale[:6]:
    print(f'   {age:6.1f}d  {p.relative_to(BASE)}')
if not stale:
    print('   (none)')

# series maturity: how many have real node content
stub = 0
real = 0
node_pages = []
for p in series:
    txt = p.read_text(encoding='utf-8', errors='ignore')
    n = txt.count('🅿️')
    if p.stat().st_size < 600:
        stub += 1
    else:
        real += 1
    if n > 0:
        node_pages.append((n, p.stat().st_size, str(p.relative_to(BASE))))
print(f'\n=== SERIES MATURITY ===')
print(f'stub (<600B)              : {stub}  ({stub/max(len(series),1)*100:.1f}%)')
print(f'non-stub                 : {real}')
print(f'pages containing 🅿️ nodes : {len(node_pages)}')
node_pages.sort(reverse=True)
for n, sz, path in node_pages[:12]:
    print(f'   {n:3d} nodes  {sz:6d}B  {path}')

# DB counts
db = sqlite3.connect(BASE / 'data' / 'cars.db')
c = db.cursor()
print('\n=== DB COUNTS ===')
for table in ('brands', 'series', 'generations'):
    try:
        n = c.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
        print(f'{table:12s}: {n}')
    except Exception as e:
        print(f'{table:12s}: ERROR {e}')
try:
    rows = c.execute("SELECT status, COUNT(*) FROM generations GROUP BY status").fetchall()
    print('gen status  :', rows)
    rows = c.execute("SELECT brand, COUNT(*) FROM generations GROUP BY brand").fetchall()
    print('gen by brand:', rows)
except Exception as e:
    print('gen detail ERROR', e)

# queue
q = BASE / 'tasks' / 'queue.jsonl'
if q.exists():
    lines = [l for l in q.read_text(encoding='utf-8').split('\n') if l.strip()]
    print(f'\n=== QUEUE ===\nitems: {len(lines)}  mtime: {q.stat().st_mtime}')
    for l in lines:
        print('   ', l[:160])
