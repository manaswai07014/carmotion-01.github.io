#!/usr/bin/env python3
"""Audit v6 — targeted verification for the 2026-12-16 report.

Checks:
  1) auto_wiki_ingestion.brand_exists() implementation + actual result for each recommended brand
  2) mercedes-racing-top10.md content: does it contain C63 / E63 / SLS AMG nodes?
  3) amg_gt page content (nodes, HP, production) — false-negative evidence
  4) BMW: wiki/brands/bmw.md vs wiki/series/bmw/ (true gap?)
  5) wiki/generations layout for write-back targets of the Top 8
Read-only.
"""
import re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki'
sys.path.insert(0, str(BASE/'scripts'))

print('=== 1) brand_exists implementation ===')
import auto_wiki_ingestion as awi
import inspect
try:
    src = inspect.getsource(awi.brand_exists)
    print(src)
except Exception as e:
    print('source unavailable:', e)
for b in ['BMW','Mercedes','Mercedes-AMG','Porsche','Tesla','Toyota','Nissan','Honda','Ferrari',
          'Lamborghini','McLaren','Bugatti','Dodge','Ford','Mitsubishi']:
    print(f'  brand_exists({b}) = {awi.brand_exists(b)}')

print()
print('=== 2) mercedes-racing-top10.md model coverage ===')
f = WIKI/'series'/'mercedes-amg'/'mercedes-racing-top10.md'
txt = f.read_text(encoding='utf-8')
print('bytes', f.stat().st_size)
nodes = re.findall(r'^\s*(?:#+\s*)?(?:\U0001F17F️?\s*)?(?:Node\s+)?#?\d+\s*[::][^\n]*', txt, re.M)
for n in nodes[:30]:
    print('  NODE:', n.strip()[:120])
for kw in ['C63','E63','SLS','GT','A45','One']:
    hits = re.findall(r'[^\n]*' + kw + r'[^\n]*', txt)
    print(f'  {kw}: {len(hits)} lines; first -> {hits[0].strip()[:110] if hits else "-"}')

print()
print('=== 3) amg_gt page (false-negative evidence) ===')
p = WIKI/'series'/'mercedes-amg'/'amg_gt'/'amg_gt.md'
t = p.read_text(encoding='utf-8')
print('bytes', p.stat().st_size)
for line in t.split('\n'):
    if re.search(r'(Production|Engine|HP|Mileage|Node|#\d+)', line, re.I):
        print('  ', line.strip()[:130])

print()
print('=== 4) BMW wiki status ===')
print('  wiki/brands/bmw.md exists:', (WIKI/'brands'/'bmw.md').exists(),
      '| bytes', (WIKI/'brands'/'bmw.md').stat().st_size if (WIKI/'brands'/'bmw.md').exists() else '-')
print('  wiki/brands/bmw/ dir exists:', (WIKI/'brands'/'bmw').is_dir())
print('  wiki/series/bmw/ dir exists:', (WIKI/'series'/'bmw').is_dir())
print('  any bmw series file:', list((WIKI/'series').rglob('*bmw*'))[:5] or 'NONE')

print()
print('=== 5) wiki/generations write-back targets ===')
gen = WIKI/'generations'
for target in ['bmw','mercedes','mercedes-amg','bugatti','mclaren','tesla','porsche','lamborghini']:
    d = gen/target
    files = sorted(p.name for p in d.glob('*.md')) if d.is_dir() else []
    root = sorted(p.name for p in gen.glob(f'{target}*.md'))
    print(f'  {target}: folder={"yes" if d.is_dir() else "NO"} files={files} root_matching={root}')
