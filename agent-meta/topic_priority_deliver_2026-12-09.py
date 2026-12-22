#!/usr/bin/env python3
"""Topic Priority V2 — deliverability probe (2026-12-09).
1) Which candidates can actually yield a script (generator reachable + node format + HP present)?
2) Flat wiki pages reachable by brand-slug (nested dirs are unreachable -> known defect)
3) wiki/generations layer census
4) Military/utility blue-ocean theme: competitor proof + our wiki coverage
Read-only.
"""
import re, sys, json
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
GENS = BASE / 'wiki' / 'generations'
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt)); c += len(re.findall(r'#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M)); return c

def hp_values(txt):
    vals = re.findall(r'(\d{3,4})\s*(?:hp|PS|bhp|horsepower)', txt, re.I)
    return vals

print('=' * 96)
print('1) WIKI/series — pages with nodes: reachable-by-generator? HP present?')
print('=' * 96)
allf = list(WIKI.rglob('*.md'))
# build brand slug -> flat files (generator only sees these)
flat = {}
for d in WIKI.iterdir():
    if d.is_dir():
        flat[d.name] = [p for p in d.glob('*.md')]

rowsout = []
for f in allf:
    txt = f.read_text(); n = node_count(txt)
    if n == 0: continue
    brand_dir = f.relative_to(WIKI).parts[0]
    is_flat = f.parent == WIKI / brand_dir
    hp = hp_values(txt)
    rowsout.append((f.relative_to(WIKI), f.stat().st_size, n, is_flat, len(hp), hp[:3]))

for rel, size, n, is_flat, nhp, hps in sorted(rowsout, key=lambda x: (-x[2], str(x[0]))):
    flag = 'REACHABLE(flat)' if is_flat else 'UNREACHABLE(nested)'
    print(f'  {str(rel):48s} {size:6d}B nodes={n:3d} hp_fields={nhp:2d} {hps}  <- {flag}')

print()
print('=' * 96)
print('2) GENERATOR READINESS for corrected Top 8 candidates (brand as BRAND_SERIES key)')
print('=' * 96)
CAND8 = [
    ('Tesla','Model 3'), ('Mercedes','C63 AMG'), ('Aston Martin','DB11'),
    ('Bugatti','Chiron'), ('Bugatti','Divo'), ('Bugatti','Veyron'),
    ('McLaren','570S'), ('McLaren','600LT'), ('McLaren','720S'), ('Tesla','Model S'),
    ('Mercedes','AMG GT'), ('Mercedes','E63 AMG'), ('Mercedes','SLS AMG'),
    ('Porsche','911'), ('Lamborghini','Aventador'), ('Lamborghini','Huracan'),
    ('Ferrari','458 Italia'), ('Ferrari','488 GTB'), ('Ferrari','F40'),
    ('Ferrari','LaFerrari'), ('Ferrari','812 Superfast'), ('Honda','NSX'),
]
for b, m in CAND8:
    r = sg.read_series_page(b, m)
    if r is None:
        print(f'  {b} {m}: NO PAGE (generator)')
    else:
        nodes = r.get('nodes') or []
        txt = (r.get('source_url') or '')
        print(f'  {b} {m}: nodes={len(nodes)} prod={r.get("production")} eng={r.get("engine")} hp={r.get("hp")} src={txt[:60]}')

print()
print('=' * 96)
print('3) BRAND-SLUG ALTERNATIVE probe (does a nested dir have a flat sibling the generator can use?)')
print('=' * 96)
for b in ['porsche','mercedes-amg','mclaren','tesla','bugatti','ferrari','lamborghini','aston-martin','aston_martin','honda','nissan','mazda','subaru','chevrolet','ktm']:
    files = flat.get(b, [])
    withnodes = [(p.name, node_count(p.read_text()), len(hp_values(p.read_text()))) for p in files if node_count(p.read_text()) > 0]
    print(f'  {b:14s} flat_files={len(files):2d} flat_with_nodes={withnodes}')

print()
print('=' * 96)
print('4) wiki/generations layer census')
print('=' * 96)
gfiles = list(GENS.rglob('*.md')) if GENS.exists() else []
print('  total .md =', len(gfiles))
withn = [f for f in gfiles if node_count(f.read_text()) > 0]
print('  with nodes =', len(withn))
for f in sorted(withn, key=lambda x: -x.stat().st_size)[:25]:
    txt = f.read_text()
    print(f'    {f.relative_to(GENS)}  {f.stat().st_size}B nodes={node_count(txt)} hp_fields={len(hp_values(txt))}')

print()
print('=' * 96)
print('5) MILITARY / UTILITY THEME — competitor proof + our wiki coverage')
print('=' * 96)
cd = json.loads((BASE/'agent-meta/competitor-cache.json').read_text())
print('  cache timestamp:', cd.get('timestamp'))
theme_kw = ['military','tank','armour','armor','truck','war','ww1','ww2','soviet','ussr','wehrmacht','german army','army','invasion','troops','jeep','hummer','dodge']
hits = []
for ch, block in cd.items():
    if not isinstance(block, dict): continue
    for v in block.get('videos', []):
        t = (v.get('title') or '')
        tl = t.lower()
        if any(k in tl for k in theme_kw):
            hits.append((ch, t, v.get('viewCount'), v.get('publishedAt') or v.get('publishedTime')))
print('  theme-matching shorts:', len(hits))
agg = defaultdict(int)
for ch, t, vc, pa in hits: agg[ch] += 1
print('  per channel:', dict(agg))
withviews = [(t, vc) for ch, t, vc, pa in hits if vc]
print('  entries WITH viewCount:', len(withviews))
for t, vc in sorted(withviews, key=lambda x: -(x[1] or 0))[:12]:
    print(f'    {vc:>12,}  {t[:90]}')
print('  top titles (no view data):')
for ch, t, vc, pa in sorted(hits, key=lambda x: -(x[2] or 0))[:15]:
    print(f'    [{ch}] views={vc} {t[:88]}')

# our wiki coverage for the theme
print()
print('  OUR WIKI coverage for theme keywords (all 3 layers):')
kwpat = re.compile(r'(scania|mack|iveco|volvo truck|man truck|gmc|hummer|jeep|land ?rover|military|tank|armou?red|wehrmacht|soviet|wwi|wwii|half-?track)', re.I)
for layer, p in [('brands', BASE/'wiki/brands'), ('series', BASE/'wiki/series'), ('generations', GENS)]:
    found = []
    for f in p.rglob('*.md'):
        try: txt = f.read_text()
        except Exception: continue
        hits2 = set(m.group(0).lower() for m in kwpat.finditer(txt))
        if hits2: found.append((str(f.relative_to(p)), sorted(hits2)[:4], f.stat().st_size))
    print(f'    {layer}: {len(found)} files with theme keywords')
    for x in found[:8]: print('       ', x)

# BRAND_SERIES coverage for theme brands
tsrc = (BASE/'scripts/topic_priority_v2.py').read_text()
print()
print('  BRAND_SERIES entries for theme brands:')
for b in ['Scania','Mack','Iveco','Volvo','GMC','Hummer','Jeep','Land Rover','Dodge','Chevrolet','Ford']:
    has = f"'{b}'" in tsrc
    print(f'    {b:12s} in_BRAND_SERIES={has}  wiki/series/{b.lower().replace(" ","-")}_exists={(WIKI/b.lower().replace(" ","-")).is_dir()}')
