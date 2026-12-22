#!/usr/bin/env python3
"""Second-pass read-only audit: exact wiki path mapping + generator match target + page data errors."""
import re, importlib.util
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
NODE_RE = re.compile(r'Node\s+\d+:')

print('=== FULL wiki/series/porsche TREE')
for f in sorted((WIKI / 'porsche').rglob('*.md')):
    rel = f.relative_to(WIKI / 'porsche')
    txt = f.read_text(encoding='utf-8', errors='replace')
    nodes = len(NODE_RE.findall(txt))
    print(f'   {str(rel):45s} {f.stat().st_size:6d}B nodes={nodes}')

print()
print('=== FULL wiki/series/ferrari TREE')
for f in sorted((WIKI / 'ferrari').rglob('*.md')):
    rel = f.relative_to(WIKI / 'ferrari')
    txt = f.read_text(encoding='utf-8', errors='replace')
    nodes = len(NODE_RE.findall(txt))
    print(f'   {str(rel):45s} {f.stat().st_size:6d}B nodes={nodes}')

print()
print('=== GENERATOR MATCH TARGET (which file does read_series_page actually load?)')
spec = importlib.util.spec_from_file_location('sg', BASE / 'scripts' / 'script_generator.py')
sg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sg)

# monkeypatch to trace file reads
orig_open = Path.read_text
TRACE = []
def traced_read_text(self, *a, **k):
    TRACE.append(str(self))
    return orig_open(self, *a, **k)
Path.read_text = traced_read_text

for brand, model in [('Porsche', '911'), ('Porsche', '718 Cayman'), ('Porsche', 'Boxster'),
                     ('Porsche', 'Panamera'), ('Porsche', 'Taycan'), ('Ferrari', '458 Italia'),
                     ('Ferrari', '488 GTB'), ('Ferrari', 'F40'), ('Ferrari', 'LaFerrari'),
                     ('Ferrari', '812 Superfast'), ('BMW', 'M3'), ('McLaren', '720S'),
                     ('Lamborghini', 'Huracan'), ('Lamborghini', 'Aventador'),
                     ('Honda', 'NSX'), ('Nissan', 'GT-R R35'), ('Toyota', 'Supra'),
                     ('Tesla', 'Model 3')]:
    TRACE.clear()
    try:
        r = sg.read_series_page(brand, model)
    except Exception as e:
        print(f'   {brand} {model}: EXCEPTION {e}')
        continue
    wiki_reads = [t for t in TRACE if '/wiki/series/' in t]
    if r is None:
        print(f'   {brand} {model}: NO_PAGE   reads={wiki_reads}')
    else:
        d = r if isinstance(r, dict) else {}
        print(f'   {brand} {model}: PAGE nodes={len(d.get("nodes", [])) if isinstance(d.get("nodes"), list) else "?"} '
              f'production={d.get("production")!r} engine={d.get("engine")!r} hp={d.get("hp")!r}')
        print(f'        read: {[Path(x).name for x in wiki_reads]}')
Path.read_text = orig_open

print()
print('=== PAGE OVERVIEW DATA (checking known bad data) ===')
for rel in ['ferrari/ferrari-laferrari.md', 'ferrari/ferrari-f40.md', 'ferrari/ferrari-458.md',
            'porsche/911/911.md', 'porsche/boxster/boxster.md', 'porsche/taycan/taycan.md',
            'porsche/panamera/panamera.md', 'mclaren/mclaren-720s.md', 'honda/nsx/nsx.md',
            'nissan/gt-r/gt-r.md']:
    p = WIKI / rel
    if not p.exists():
        print(f'   {rel}: MISSING')
        continue
    txt = p.read_text(encoding='utf-8', errors='replace')
    lines = [l for l in txt.split('\n') if any(k in l.lower() for k in
            ('production', 'engine', 'source', 'wikipedia', 'year'))]
    print(f'   --- {rel} ({p.stat().st_size}B)')
    for l in lines[:8]:
        print('       ', l.strip()[:150])

print()
print('=== FORD GT41 IN DAILY BRIEF (structurally unsupported story check) ===')
brief = (BASE / 'agent-meta' / 'daily-brief.md').read_text(encoding='utf-8')
items = re.findall(r'\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)', brief)
for i, it in enumerate(items, 1):
    if re.search(r'(?<![a-z0-9])(gt41|hypercar|ford)(?![a-z0-9])', it.lower()):
        print(f'   #{i}: {it[:130]}')
print('   wiki/series/ford exists =', (WIKI / 'ford').is_dir())
