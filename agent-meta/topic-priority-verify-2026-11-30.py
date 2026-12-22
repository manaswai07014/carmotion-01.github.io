#!/usr/bin/env python3
"""Final manual-verification of the 5 'No Wiki' entries in the script's Top 8."""
from pathlib import Path
import re
NODE_RE = re.compile(r'Node\s+\d+:')
W = Path('/home/hermes/car-evolution-project/wiki/series')

# (label, expected files to look for under porsche/)
CHECKS = [
    ('Porsche 911',        ['911/911.md']),
    ('Porsche 718 Cayman', ['cayman/cayman.md', 'cayman_gt4/cayman_gt4.md']),
    ('Porsche Boxster',    ['boxster/boxster.md']),
    ('Porsche Panamera',   ['panamera/panamera.md']),
    ('Porsche Taycan',     ['taycan/taycan.md']),
]
print('=== SCRIPT TOP-8 "No Wiki" ENTRIES — MANUAL rglob VERIFICATION')
for label, rels in CHECKS:
    found = []
    for rel in rels:
        p = W / 'porsche' / rel
        if p.exists():
            t = p.read_text(encoding='utf-8', errors='replace')
            found.append((rel, p.stat().st_size, len(NODE_RE.findall(t))))
    if found:
        print(f'   {label}: FALSE NEGATIVE (script said No Wiki)')
        for rel, size, nodes in found:
            print(f'        wiki/series/porsche/{rel}  {size}B  nodes={nodes}')
    else:
        print(f'   {label}: TRUE GAP')

print()
print('=== FERRARI 488 GTB — TRUE GAP?')
hits = list((W / 'ferrari').rglob('*488*'))
print('   files matching *488* under wiki/series/ferrari:', [h.name for h in hits] or 'NONE -> TRUE GAP')
print('   generator mis-match target for "Ferrari 488 GTB": ferrari-308-gtb.md (prod 1973-1994, 3.0L turbo)')

print()
print('=== SCRIPT TOP-8 "Wiki Ready" ENTRIES — ARE THEY REALLY USABLE?')
for rel, truth in [('ferrari/ferrari-458-italia.md', 'Ferrari 458 Italia'),
                   ('ferrari/ferrari-f40.md', 'Ferrari F40')]:
    p = W / rel
    t = p.read_text(encoding='utf-8', errors='replace')
    prod = re.search(r'\*\*Production\*\*:\s*(.+)', t)
    eng = re.search(r'\*\*Engine\*\*:\s*(.+)', t)
    print(f'   {truth}: {rel} {p.stat().st_size}B nodes={len(NODE_RE.findall(t))} '
          f'prod={prod.group(1).strip() if prod else "?"} eng={eng.group(1).strip() if eng else "?"}')
p = W / 'ferrari/ferrari-458.md'
t = p.read_text(encoding='utf-8', errors='replace')
print(f'   Ferrari 458 Italia (richer file): ferrari/ferrari-458.md {p.stat().st_size}B nodes={len(NODE_RE.findall(t))} '
      f'-- but generator reads the EMPTY STUB ferrari-458-italia.md instead')

print()
print('=== ARSTECHNICA URL NOTE (title-only parser vs URL signal)')
print('   Item #8 URL slug contains "real-911-dna" -> a 911 signal that the TITLE-only parser cannot see.')
