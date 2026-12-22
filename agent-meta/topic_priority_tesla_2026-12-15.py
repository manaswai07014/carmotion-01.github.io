#!/usr/bin/env python3
"""Verify the Tesla / Model 3 + Model S Plaid wiki page content (node formats, HP)
and confirm the generator's degraded output for Tesla. Read-only.
"""
import re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

p = BASE / 'wiki/series/tesla/tesla-models.md'
txt = p.read_text(encoding='utf-8')
print('file:', p.relative_to(BASE), p.stat().st_size, 'B')
n_emoji = len(re.findall(r'\U0001F17F\uFE0F\s*#\d+\s*:', txt))
n_hash = len(re.findall(r'(?<![A-Za-z])#\d+\s*:', txt))
n_node = len(re.findall(r'Node\s+\d+\s*:', txt))
n_row = len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
print(f'nodes: emoji=#N {n_emoji} | plain #N {n_hash} | "Node N:" {n_node} | table rows {n_row}')

for label, pat in [('Model 3', r'Model 3[^§\n]*'), ('Model S Plaid', r'Model S Plaid[^§\n]*')]:
    for m in re.finditer(pat, txt):
        print('  ->', m.group(0).strip())

print('\n-- generator reach --')
for tok in ['Model 3', 'Model S', 'Plaid']:
    res = sg.read_series_page('tesla', tok)
    nodes = res.get('nodes', []) if isinstance(res, dict) else []
    print(f"  tesla '{tok}': nodes={len(nodes)} prod={res.get('production') if isinstance(res,dict) else None}")

print('\n-- HP lines in page --')
for line in txt.split('\n'):
    if 'hp' in line.lower() and ('Model 3' in line or 'Model S' in line or '馬力' in line):
        print('  ', line.strip()[:110])
