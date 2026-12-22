#!/usr/bin/env python3
"""Theme-level cross-check: Ford/GT40 blue ocean + military/utility theme (skill doctrine 2026-11-30)."""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
c = json.load(open(BASE / 'agent-meta' / 'competitor-cache.json'))

def views_of(v):
    for k in ('views', 'viewCount', 'view_count'):
        if k in v:
            try: return int(v['views'] if k == 'views' else v[k])
            except Exception: return 0
    return 0

def title_of(v):
    return v.get('title') or v.get('snippet') or ''

allv = []
for block in ('kiz', 'moto'):
    for v in c.get(block, {}).get('videos', []):
        allv.append((block, v))

print('=== FORD / GT40 / GT41 / LE MANS coverage (blue-ocean check)')
for kw in ('ford', 'gt40', 'gt41', 'hypercar', 'le mans', 'lemans'):
    hits = [(b, v) for b, v in allv if kw in json.dumps(v, ensure_ascii=False).lower()]
    tot = sum(views_of(v) for _, v in hits)
    print(f'   {kw}: {len(hits)} shorts, total views={tot:,}')
    for b, v in hits[:3]:
        print(f'      [{b}] {title_of(v)[:85]} | {views_of(v):,} views')

print()
print('=== MILITARY / UTILITY THEME (skill doctrine: prior finding = blue ocean)')
mil_kw = ('military', 'tank', 'humvee', 'army', 'troop', 'defense', 'defence', 'war', 'ww2', 'wwii', 'dunkirk', 'sherman')
hits = [(b, v) for b, v in allv if any(k in json.dumps(v, ensure_ascii=False).lower() for k in mil_kw)]
viral = [(b, v) for b, v in hits if views_of(v) >= 1_000_000]
print(f'   total shorts: {len(hits)} | viral (>=1M views): {len(viral)} | total views={sum(views_of(v) for _,v in hits):,}')
for b, v in sorted(hits, key=lambda x: -views_of(x[1]))[:8]:
    print(f'      [{b}] {title_of(v)[:80]} | {views_of(v):,} views')

print()
print('=== WIKI COVERAGE for military theme brands')
W = BASE / 'wiki' / 'series'
for br in ('ford', 'chevrolet', 'dodge', 'hummer', 'jeep', 'land rover', 'mercedes-amg', 'nissan'):
    d = W / br
    n = len(list(d.rglob('*.md'))) if d.is_dir() else 0
    print(f'   wiki/series/{br}: {"EXISTS" if d.is_dir() else "MISSING"} ({n} files)')
