#!/usr/bin/env python3
"""Debug YT recovery map keys from prior topic-priority reports (read-only)."""
import re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
recovered = {}
files = sorted((BASE/'exports'/'topic-priority').glob('priority-*.md')) + [BASE/'exports'/'topic-priority'/'latest-report.md']
for rp in files:
    if not rp.exists(): continue
    txt = rp.read_text(encoding='utf-8')
    cur = None
    for line in txt.split('\n'):
        h = re.match(r'###\s+\S+\s+(.+)$', line.strip())
        if h:
            cur = h.group(1).strip()
        y = re.search(r'\*\*YT Search:\*\*\s*([\d,]+)\s*results', line)
        if y and cur:
            try: val = int(y.group(1).replace(',',''))
            except ValueError: continue
            k = cur.lower()
            if k not in recovered or val > recovered[k][0]:
                recovered[k] = (val, rp.name)

print('recovered keys:', len(recovered))
for k in sorted(recovered):
    print(' ', repr(k), recovered[k])
