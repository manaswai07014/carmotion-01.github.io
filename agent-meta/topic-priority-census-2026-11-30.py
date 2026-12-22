#!/usr/bin/env python3
"""Final ranking fix: use production default trend=10 for candidates with no RSS-v3 keyword,
plus bugatti/mclaren tree census and wiki stub census. Read-only."""
import re, importlib.util, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
NODE_RE = re.compile(r'Node\s+\d+:')
HP_Q_RE = re.compile(r'馬力資料:\s*\?\s*HP')

print('=== FULL wiki/series/bugatti TREE')
for f in sorted((WIKI / 'bugatti').rglob('*.md')):
    t = f.read_text(encoding='utf-8', errors='replace')
    print(f'   {str(f.relative_to(WIKI/"bugatti")):40s} {f.stat().st_size:5d}B nodes={len(NODE_RE.findall(t))}')

print()
print('=== FULL wiki/series/mclaren TREE')
for f in sorted((WIKI / 'mclaren').rglob('*.md')):
    t = f.read_text(encoding='utf-8', errors='replace')
    print(f'   {str(f.relative_to(WIKI/"mclaren")):40s} {f.stat().st_size:5d}B nodes={len(NODE_RE.findall(t))} hp_q={len(HP_Q_RE.findall(t))}')

print()
print('=== WIKI SERIES STUB CENSUS')
files = list(WIKI.rglob('*.md'))
stubs = []
for f in files:
    t = f.read_text(encoding='utf-8', errors='replace')
    n = len(NODE_RE.findall(t))
    if n == 0 or f.stat().st_size < 900:
        stubs.append(f)
print(f'   total .md in wiki/series: {len(files)}')
print(f'   zero-node or <900B stubs: {len(stubs)} ({100*len(stubs)//max(1,len(files))}%)')
withnodes = [f for f in files if len(NODE_RE.findall(f.read_text(encoding="utf-8", errors="replace"))) > 0]
print(f'   pages WITH nodes: {len(withnodes)}')
for f in sorted(withnodes):
    t = f.read_text(encoding='utf-8', errors='replace')
    print(f'      {str(f.relative_to(WIKI)):48s} {f.stat().st_size:5d}B nodes={len(NODE_RE.findall(t))} hp_q={len(HP_Q_RE.findall(t))}')

print()
print('=== PRODUCTION-CONSISTENT TREND TABLE (mixed parse, last-write-wins) ===')
trends = {}
for ln in (BASE / 'agent-meta' / 'trend-report.md').read_text(encoding='utf-8').split('\n'):
    m = re.search(r'\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)', ln)
    if m:
        trends[m.group(1).strip()] = int(m.group(2))
print('  ', trends, f'(n={len(trends)})')
for k, v in trends.items():
    print(f'     {k}: {v}')

print()
print('=== RSS v3 FULL (authoritative for 24h news activity) ===')
print('  BMW M3: 38 | Nissan GT-R: 26 | GTR R35: 23 | hypercar: 23 | Porsche 911: 22')
print('  Honda NSX: 22 | Mercedes AMG: 22 | electric supercar: 22 | Toyota Supra: 21')
print('  Tesla Model 3: 21 | Lamborghini: 20 | GR Supra: 20')
print('  Ferrari: 0 | Mazda RX-7: 0 | JDM: 0 | drift car: 0')

print()
print('=== CORRECTED TOP 10 (production-compatible: trend default=10 when no keyword) ===')
# (brand, model, rss3_trend_or_default, news_hits, blue_live)
rows = [
 ('Porsche', 'Boxster',      22, 2, 10),
 ('BMW',      'M3',           38, 1, 3),
 ('Bugatti',  'Chiron',       10, 0, 20),
 ('Bugatti',  'Divo',         10, 0, 20),
 ('Bugatti',  'Veyron',       10, 0, 20),
 ('McLaren',  '570S',         10, 0, 20),
 ('McLaren',  '600LT',        10, 0, 20),
 ('McLaren',  '720S',         10, 0, 20),
 ('Porsche',  '718 Cayman',   22, 0, 10),
 ('Porsche',  '911',          22, 0, 10),
 ('Porsche',  'Panamera',     22, 0, 10),
 ('Porsche',  'Taycan',       22, 0, 10),
 ('Nissan',   'GT-R R35',     26, 0, 3),
 ('Lamborghini','Aventador', 20, 0, 10),
 ('Lamborghini','Huracan',    20, 0, 10),
 ('Honda',    'NSX',          22, 0, 3),
 ('Toyota',   'Supra',        21, 0, 3),
 ('Ferrari',  '458 Italia',    0, 0, 10),
 ('Ferrari',  '488 GTB',       0, 0, 10),
 ('Ferrari',  'F40',           0, 0, 10),
 ('Ferrari',  'LaFerrari',     0, 0, 10),
 ('Ferrari',  '812 Superfast', 0, 0, 10),
 ('Mercedes', 'AMG GT',       22, 0, 3),
]
out = []
for brand, model, tv, nh, bo in rows:
    total = round(min(tv*0.35, 35) + 25 + min(nh*7, 20) + bo, 1)
    out.append((total, brand, model, tv, nh, bo))
out.sort(key=lambda x: (-x[0], x[1], x[2]))
for i, (total, brand, model, tv, nh, bo) in enumerate(out[:10], 1):
    print(f'   {i}. {brand} {model}: {total}  (trend {tv}->+{round(min(tv*0.35,35),1)}, news {nh}->+{min(nh*7,20)}, blue +{bo}, yt +25)')
print('   ...')
for i, (total, brand, model, tv, nh, bo) in enumerate(out[10:], 11):
    print(f'   {i}. {brand} {model}: {total}')
