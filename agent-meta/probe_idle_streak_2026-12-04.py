#!/usr/bin/env python3
"""Read-only recount: idle LIVE run streak, last real ingestion, lint status, artifact ages."""
import re
from datetime import datetime
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
ing_log = BASE / 'wiki' / 'log-ingestion.md'
text = ing_log.read_text(encoding='utf-8')
lines = text.split('\n')

live_starts = 0
completions = []
cur_date = None
cur_header = None
for i, line in enumerate(lines):
    m = re.match(r'^\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\]', line)
    if 'AUTO WIKI INGESTION' in line and m:
        live_starts += 1
        cur_date = m.group(1)
        cur_header = i
        # look ahead for completion marker within next 12 lines
        for j in range(i, min(i + 14, len(lines))):
            if '[INGEST] brand=' in lines[j] or '✓ Brand' in lines[j] or 'COMPLETE' in lines[j]:
                completions.append((cur_date, lines[j].strip()[:150]))
                break

print('=== AUTO WIKI INGESTION LIVE RUN COUNT ===')
print(f'LIVE headers in log-ingestion.md : {live_starts}')
print(f'completion lines detected        : {len(completions)}')
if completions:
    print('last 5 completions:')
    for d, c in completions[-5:]:
        print(f'   {d}  {c}')

# wiki/log.md [INGEST] completion lines
wlog = (BASE / 'wiki' / 'log.md').read_text(encoding='utf-8')
brand_lines = [l for l in wlog.split('\n') if '[INGEST] brand=' in l]
print(f'\nwiki/log.md [INGEST] brand= lines : {len(brand_lines)}')
for l in brand_lines[-5:]:
    print('   ', l[:200])

# last real ingestion by completion + mtime dual probe
print('\n=== LAST REAL INGESTION (dual probe) ===')
last_completion = completions[-1] if completions else None
print('completion line :', last_completion)
brand_files = list((BASE / 'wiki' / 'brands').rglob('*.md'))
newest = max(brand_files, key=lambda p: p.stat().st_mtime)
print(f'newest wiki/brands file : {newest.relative_to(BASE)}  mtime={datetime.fromtimestamp(newest.stat().st_mtime)}')
series_files = list((BASE / 'wiki' / 'series').rglob('*.md'))
newest_s = max(series_files, key=lambda p: p.stat().st_mtime)
print(f'newest wiki/series file : {newest_s.relative_to(BASE)}  mtime={datetime.fromtimestamp(newest_s.stat().st_mtime)}')

# artifact ages
print('\n=== ARTIFACT AGES (days) ===')
now = datetime.now()
for rel in ['data/cars.db', 'wiki/index.md', 'memory/triples.jsonl', 'memory/hot-cache.json',
            'tasks/queue.jsonl', 'agent-meta/lint-report.md', 'agent-meta/trend-report.md',
            'agent-meta/competitor-report.md']:
    p = BASE / rel
    if p.exists():
        age = (now - datetime.fromtimestamp(p.stat().st_mtime)).days
        print(f'{rel:40s} {age:5d}d  ({datetime.fromtimestamp(p.stat().st_mtime):%Y-%m-%d %H:%M})')
    else:
        print(f'{rel:40s} MISSING')

# lint report head
lr = BASE / 'agent-meta' / 'lint-report.md'
if lr.exists():
    print('\n=== LINT REPORT (head 20) ===')
    for l in lr.read_text(encoding='utf-8').split('\n')[:20]:
        print('   ', l)
