#!/usr/bin/env python3
"""Audit v7 — invisible-story existence checks + military/utility theme census.
Read-only. Uses Wikipedia API (action=query) for existence checks.
"""
import json, re, ssl, urllib.parse, urllib.request
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
META = BASE / 'agent-meta'
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE

def wiki_exists(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&redirects=1&titles='
           + urllib.parse.quote(title))
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (car-evolution audit)'})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            d = json.loads(r.read())
            pages = d.get('query',{}).get('pages',{})
            for pid, p in pages.items():
                if pid == '-1' or 'missing' in p:
                    return False, None
                return True, p.get('title')
    except Exception as e:
        return None, f'{type(e).__name__}: {str(e)[:80]}'

print('=== WIKIPEDIA EXISTENCE CHECK (invisible stories) ===')
for t in ['Mercedes-AMG C53', 'Rivian R2', 'Rivian D2', 'Lexus ES', 'Genesis Magma GT',
          'McLaren McL 820', 'Toyota Hilux', 'Ford GT', 'Audi SQ9', 'Audi Q9']:
    ok, info = wiki_exists(t)
    print(f'  {t}: exists={ok} ({info})')

print()
print('=== MILITARY / UTILITY THEME CENSUS (competitor-cache) ===')
cp = META/'competitor-cache.json'
if cp.exists():
    cdata = json.loads(cp.read_text(encoding='utf-8'))
    vids=[]
    for ch, block in cdata.items():
        if isinstance(block, dict) and isinstance(block.get('videos'), list):
            vids.extend(block['videos'])
    print('  total shorts in cache:', len(vids))
    themes = {
      'military': r'\b(military|armored|armour|tank|wwii|world war|soldier|army)\b',
      'truck': r'\b(truck|pickup|lorry|hauler)\b',
      'motorcycle': r'\b(motorcycle|motorbike|bike)\b',
      'hypercar': r'\b(hypercar|super ?car|hyper ?car)\b',
    }
    for name, pat in themes.items():
        rx = re.compile(pat, re.I)
        hits = [v for v in vids if rx.search(v.get('title') or '')]
        print(f'  {name}: {len(hits)} shorts')
        for v in hits[:6]:
            print('     -', (v.get('title') or '')[:90])
    # wiki coverage for military theme brands
    print()
    print('  wiki/series coverage for military-theme brands:')
    for b in ['ford','dodge','chevrolet','jeep','land rover','hummer','gmc','volvo','scania','iveco','mack','mercedes-amg','volkswagen','bmw']:
        d = BASE/'wiki'/'series'/b
        n = len(list(d.rglob('*.md'))) if d.is_dir() else 0
        print(f'    {b}: {"MISSING" if n==0 else str(n)+" files"}')
else:
    print('  cache missing')

print()
print('=== CACHE TIMESTAMP ===')
if cp.exists():
    cdata = json.loads(cp.read_text(encoding='utf-8'))
    print('  timestamp:', cdata.get('timestamp'))
