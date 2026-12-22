#!/usr/bin/env python3
"""Read-only trend + news cross-check for the invisible-story shortlist."""
import json
import re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
META = BASE / 'agent-meta'

rss = json.loads((META / 'topic_priority_rss_probe_2026-12-17.json').read_text(encoding='utf-8'))
print('=== RSS v3 FULL TABLE (read-only probe) ===')
for r in rss['keywords']:
    print(f"  {r['keyword']:<20} score={r['score']:>3} vel={r['velocity']}x src={r['sources']} articles={r['articles']}")

print()
print('=== BRIEF — brief items relevant to shortlist candidates ===')
brief = (META / 'daily-brief.md').read_text(encoding='utf-8')
items = []
for line in brief.split('\n'):
    line = line.strip()
    m = re.match(r'\*\*\d+\.\*?\s*(?:\[(.*?)\])?\s*(.+)', line)
    if m and len(m.group(2)) > 10:
        items.append((len(items) + 1, (m.group(1) or '').strip(), m.group(2).strip().rstrip('*')))

for key in ['Rivian', 'R2', 'D2', 'BMW iX4', 'iX4', '2CV', 'REO', 'Microverdi', 'KTM', 'X-Bow',
            'Model 3', 'Model S', 'Roadster', 'McLaren 720S', 'Porsche 911', 'BMW M3']:
    hits = [(n, s, t) for n, s, t in items if key.lower() in t.lower()]
    print(f'  {key}: {len(hits)}')
    for n, s, t in hits:
        print(f'     #{n} [{s}] {t[:105]}')
