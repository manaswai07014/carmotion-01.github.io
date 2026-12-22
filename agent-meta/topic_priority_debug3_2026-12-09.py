#!/usr/bin/env python3
"""Focus debug: Tesla/targeted rows + Wikipedia infobox verification of wiki page claims.
Read-only.
"""
import re, sys, json, ssl, urllib.request, urllib.parse
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
EXPORT = BASE / 'exports' / 'topic-priority'

print('=' * 90)
print('A) YT totals recovered from priority-*.md (key -> max total)')
print('=' * 90)
yt_hist = {}
for p in sorted(EXPORT.glob('priority-*.md')):
    cur = None
    for line in p.read_text().splitlines():
        h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
        if h: cur = h.group(1).strip().lower()
        y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
        if y and cur:
            yt_hist.setdefault(cur, []).append((p.name, int(y.group(1))))
for k in sorted(yt_hist):
    vals = yt_hist[k]
    print(f'  {k:28s} max={max(v for _,v in vals):>8}  files={len(vals)}  latest={vals[-1]}')

print()
print('=' * 90)
print('B) Specific target rows (component trace)')
print('=' * 90)
sys.path.insert(0, str(BASE / 'scripts'))
import topic_priority_v2 as tp
print('production yt_keyword_search("Tesla Model 3 evolution") ->',
      tp.yt_keyword_search('Tesla Model 3 evolution', max_results=3))
for q in ['Tesla Model S evolution', 'Bugatti Chiron evolution', 'McLaren 570S evolution']:
    print(f'production yt_keyword_search("{q}") ->', tp.yt_keyword_search(q, max_results=3))

print()
print('=' * 90)
print('C) Wikipedia infobox verification of wiki page claims')
print('=' * 90)
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def wikitext(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions'
           '&rvslots=main&rvprop=content&titles=' + urllib.parse.quote(title))
    rq = urllib.request.Request(url, headers={'User-Agent': 'CarEvolutionAudit/1.0 (read-only)'})
    with urllib.request.urlopen(rq, timeout=25, context=CTX) as rr:
        d = json.loads(rr.read())
    pages = d.get('query', {}).get('pages', {})
    for pid, p in pages.items():
        if pid == '-1' or 'missing' in p:
            return None
        try:
            return p['revisions'][0]['slots']['main']['*']
        except Exception:
            return None
    return None

def field(txt, name):
    if not txt: return None
    m = re.search(r'\|\s*' + re.escape(name) + r'\s*=\s*([^\n|]+)', txt)
    return m.group(1).strip() if m else None

CHECKS = [
    ('Ferrari 458',        ['Ferrari_458']),
    ('Ferrari 488 GTB',    ['Ferrari_488_GTB']),
    ('Ferrari F40',        ['Ferrari_F40']),
    ('Ferrari LaFerrari',  ['Ferrari_LaFerrari']),
    ('Ferrari 812 SF',     ['Ferrari_812_Superfast']),
    ('Ferrari 308 GTB',    ['Ferrari_308_GTB']),
    ('Mercedes-AMG GT',    ['Mercedes-AMG_GT']),
    ('Mercedes-AMG C63',   ['Mercedes-AMG_C63']),
    ('Mercedes-AMG E63',   ['Mercedes-AMG_E63']),
    ('McLaren 720S',       ['McLaren_720S']),
    ('McLaren 570S',       ['McLaren_570S']),
    ('McLaren 600LT',      ['McLaren_600LT']),
    ('Bugatti Chiron',     ['Bugatti_Chiron']),
    ('Bugatti Veyron',     ['Bugatti_Veyron']),
    ('Tesla Model S',      ['Tesla_Model_S']),
    ('Porsche 911',        ['Porsche_911']),
]
for label, titles in CHECKS:
    txt = None
    for t in titles:
        txt = wikitext(t)
        if txt: break
    if not txt:
        print(f'  {label:20s} -> WIKIPEDIA PAGE MISSING for {titles}')
        continue
    prod = field(txt, 'production')
    eng = field(txt, 'engine')
    hp = field(txt, 'power')
    print(f'  {label:20s} [{titles[0]}]')
    print(f'      production = {prod}')
    print(f'      engine     = {eng}')
    print(f'      power      = {hp}')
