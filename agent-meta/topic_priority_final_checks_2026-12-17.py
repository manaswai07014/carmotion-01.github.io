#!/usr/bin/env python3
"""Read-only final checks for 2026-12-17 topic-priority delivery.

1) Three-layer readiness for the raw production Top 8 (page / nodes / generator).
2) Check whether the shared Tesla series page actually contains Roadster / Model S content.
3) Wikipedia existence checks for structurally invisible news stories.
4) Military / utility theme census from today's competitor cache.
5) Wiki series-layer census (files, node-bearing, stubs).
"""
import json
import re
import ssl
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki'
META = BASE / 'agent-meta'

sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

RAW_TOP8 = [
    ('Tesla', 'Model S'),
    ('Tesla', 'Roadster'),
    ('Ferrari', '458 Italia'),
    ('Ferrari', '488 GTB'),
    ('Ferrari', 'F40'),
    ('Ferrari', 'LaFerrari'),
    ('Ferrari', '812 Superfast'),
    ('BMW', 'M3'),
]
ALT_TOKENS = {
    ('Ferrari', '458 Italia'): [('Ferrari', '458'), ('Ferrari', '458 Italia')],
    ('Tesla', 'Model S'): [('Tesla', 'Model S'), ('Tesla', 'Model 3')],
}


def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt))
    c += len(re.findall(r'(?<!\w)#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
    return c


def hp_count(txt):
    return len(re.findall(r'\d{3,4}\s*(?:hp|PS\b)', txt, re.I))


def prod_line(txt):
    m = re.search(r'^\s*\*?\*?Production\*?\*?[:\s]*([^\n]{1,60})', txt, re.M | re.I)
    return m.group(1).strip() if m else None


print('=== RAW TOP 8 — THREE-LAYER READINESS ===')
for brand, model in RAW_TOP8:
    print(f'-- {brand} {model}')
    for b, m in ALT_TOKENS.get((brand, model), [(brand, model)]):
        try:
            r = sg.read_series_page(b, m)
            n = len(r.get('nodes', [])) if isinstance(r, dict) else 0
            prod = r.get('production') if isinstance(r, dict) else None
            eng = r.get('engine') if isinstance(r, dict) else None
            print(f'   generator({b} {m}): page={r is not None} nodes={n} prod={prod} eng={eng}')
        except Exception as e:
            print(f'   generator({b} {m}): ERROR {type(e).__name__}: {e}')

print()
print('=== WIKI PAGE DETAIL — RAW TOP 8 ===')
paths = [
    'wiki/series/tesla/tesla-models.md',
    'wiki/series/ferrari/ferrari-458.md',
    'wiki/series/ferrari/ferrari-458-italia.md',
    'wiki/series/ferrari/ferrari-488-gtb.md',
    'wiki/series/ferrari/ferrari-f40.md',
    'wiki/series/ferrari/ferrari-laferrari.md',
    'wiki/series/ferrari/ferrari-812-superfast.md',
    'wiki/series/bmw/m3.md',
    'wiki/series/bmw/bmw-m3.md',
]
for rel in paths:
    p = BASE / rel
    if not p.exists():
        print(f'  MISSING {rel}')
        continue
    t = p.read_text(encoding='utf-8', errors='ignore')
    print(f'  {rel}: {p.stat().st_size}B nodes={node_count(t)} hp={hp_count(t)} prod={prod_line(t)}')
    for token in ['Roadster', 'Model S', 'Model 3']:
        if token in t:
            print(f'      contains "{token}"')

print()
print('=== TESLA PAGE HEADERS ===')
tp = BASE / 'wiki/series/tesla/tesla-models.md'
if tp.exists():
    for line in tp.read_text(encoding='utf-8', errors='ignore').split('\n'):
        if re.search(r'(?<!\w)#\d+\s*:', line) or re.match(r'^#{2,3}\s', line):
            print('   ' + line.strip()[:110])

print()
print('=== WIKI SERIES CENSUS ===')
series = WIKI / 'series'
files = list(series.rglob('*.md'))
node_bearing = 0
stubs = 0
for f in files:
    t = f.read_text(encoding='utf-8', errors='ignore')
    if node_count(t) > 0:
        node_bearing += 1
    if f.stat().st_size < 900:
        stubs += 1
print(f'  total files={len(files)} node-bearing={node_bearing} stub(<900B)={stubs}')

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def wiki_exists(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&titles='
           + urllib.parse.quote(title))
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (car-evolution audit)'})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            d = json.loads(r.read())
            pages = d.get('query', {}).get('pages', {})
            for pid, p in pages.items():
                if pid == '-1' or 'missing' in p:
                    return False, None
                return True, p.get('title')
    except Exception as e:
        return None, f'{type(e).__name__}: {str(e)[:80]}'


print()
print('=== WIKIPEDIA EXISTENCE CHECK — STRUCTURALLY INVISIBLE STORIES ===')
for title in ['Rivian R2', 'Rivian D2', 'BMW iX4', 'Citroën 2CV', 'Mazda CX-50',
              'REO Truck', 'Microverdi', 'Ford Mustang (Seventh generation)']:
    ok, info = wiki_exists(title)
    print(f'  {title}: exists={ok} ({info})')

print()
print('=== MILITARY / UTILITY THEME — TODAY CACHE ===')
cp = META / 'competitor-cache.json'
if cp.exists():
    cdata = json.loads(cp.read_text(encoding='utf-8'))
    vids = []
    for ch, block in cdata.items():
        if isinstance(block, dict) and isinstance(block.get('videos'), list):
            vids.extend(block['videos'])
    shorts = [v for v in vids if v.get('is_short')]
    print(f'  timestamp={cdata.get("timestamp")} shorts={len(shorts)} views_positive='
          f'{sum(1 for v in shorts if (v.get("view_count") or 0) > 0)}')
    themes = {
        'military': r'\b(military|armored|armour|tank|wwii|world war|soldier|army)\b',
        'truck': r'\b(truck|pickup|lorry|hauler)\b',
        'motorcycle': r'\b(motorcycle|motorbike)\b',
        'hypercar': r'\b(hypercar|super ?car)\b',
    }
    for name, pat in themes.items():
        rx = re.compile(pat, re.I)
        hits = [v for v in shorts if rx.search(v.get('title') or '')]
        viral = [v for v in hits if (v.get('view_count') or 0) > 1_000_000]
        top = max([v.get('view_count') or 0 for v in hits] or [0])
        print(f'  {name}: {len(hits)} shorts, {len(viral)} viral, top={top:,}')
    for b in ['ford', 'dodge', 'chevrolet', 'jeep', 'land rover', 'hummer', 'gmc',
              'volvo', 'scania', 'iveco', 'mack', 'mercedes-amg', 'volkswagen', 'bmw']:
        d = WIKI / 'series' / b
        n = len(list(d.rglob('*.md'))) if d.is_dir() else 0
        print(f'    wiki {b}: {"MISSING" if n == 0 else str(n) + " files"}')
