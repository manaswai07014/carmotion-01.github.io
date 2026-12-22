#!/usr/bin/env python3
"""Attribute each corrupted trend value to the exact source line in trend-report.md,
and recompute the TRUE brand ranking (corrected) vs the script's ranking."""
import re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
report = (BASE / 'agent-meta' / 'trend-report.md').read_text(encoding='utf-8')
lines = report.split('\n')

BRAND_MODELS = ['Porsche', 'Ferrari', 'Lamborghini', 'Bugatti', 'McLaren',
                 'Aston Martin', 'Bentley', 'Maserati', 'Rolls-Royce', 'Jaguar',
                 'BMW', 'Mercedes', 'Mercedes-AMG', 'Audi', 'Toyota', 'Nissan',
                 'Honda', 'Mazda', 'Ford', 'Chevrolet', 'Tesla', 'Subaru',
                 'Mitsubishi']

print('=== LINE ATTRIBUTION: last (overwriting) line per brand ===')
attrib = {}
for idx, line in enumerate(lines, 1):
    for brand in BRAND_MODELS:
        if brand in line and re.search(r'\d+', line):
            m = re.search(r'(\d+)', line)
            attrib.setdefault(brand, []).append((idx, m.group(1), line[:110]))

for brand in BRAND_MODELS:
    rows = attrib.get(brand, [])
    if not rows:
        continue
    last = rows[-1]
    print(f'\n{brand}: final value={last[1]}  (line {last[0]})')
    print(f'   "{last[2]}"')
    for r in rows[:-1]:
        print(f'   overwritten earlier: value={r[1]} line {r[0]} "{r[2]}"')

# True brand trend = max score among keywords whose name contains the brand
true_all = {}
in_all = False
for line in lines:
    if line.startswith('## All Keywords'):
        in_all = True
        continue
    if in_all and line.startswith('## '):
        break
    if in_all:
        m = re.match(r'^- (.+?): (\d+)\s', line)
        if m:
            true_all[m.group(1).strip()] = int(m.group(2))

print('\n\n=== CORRECTED brand ranking (true trend score) ===')
rows = []
for brand in BRAND_MODELS:
    hits = {kw: sc for kw, sc in true_all.items()
            if brand.lower() in kw.lower() or kw.lower() in brand.lower()}
    best_kw = max(hits, key=hits.get) if hits else None
    rows.append((hits.get(best_kw, 0) if hits else 0, brand, best_kw))
rows.sort(reverse=True)
for sc, brand, kw in rows:
    print(f'{sc:3d}  {brand:16s} via "{kw}"')
