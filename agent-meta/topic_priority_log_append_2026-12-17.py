#!/usr/bin/env python3
"""Append the 2026-12-17 topic-priority operator audit line to wiki/log.md.

Append-only. Dual race check before writing:
  1) log.md mtime must be older than 10 minutes (no sibling writer in flight)
  2) the last line must still be the 11:05 production [TOPIC-V2] line
If either check fails, it exits without writing and prints SKIP.
"""
from datetime import datetime
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
LOG = BASE / 'wiki' / 'log.md'
now = datetime.now()
mtime = datetime.fromtimestamp(LOG.stat().st_mtime)
last = LOG.read_text(encoding='utf-8').rstrip('\n').split('\n')[-1]

age_min = (now - mtime).total_seconds() / 60
if age_min < 10:
    print(f'SKIP: log.md modified {age_min:.1f} min ago (possible sibling write race)')
    raise SystemExit(0)
if '[TOPIC-V2]' not in last or 'priority-2026-12-17.md' not in last:
    print('SKIP: unexpected last line in wiki/log.md -> ' + last[:120])
    raise SystemExit(0)

line = (
    f"[{now.strftime('%Y-%m-%d %H:%M')}] [TOPIC-V2-AUDIT] "
    "raw_top8=Tesla Model S/Tesla Roadster/Ferrari 458 Italia/488 GTB/F40/LaFerrari/"
    "812 Superfast/BMW M3 score=58.4/58.4/52.6x5/52.5 | defects=trend-mixed+last-write-wins,"
    "news-brand-level(0/126 model-level hits),blue-ocean-hardcode,wiki-false-neg(Tesla Roadster),"
    "recency-phantom-path,generator-mismatch(488GTB->308GTB wrong car) | "
    "corrected_top8=Tesla Model 3 53.8/Tesla Model S 45.0/Tesla Model X 45.0/Tesla Model Y 45.0/"
    "Tesla Plaid 45.0/McLaren 720S 45.0/Aston Martin DBS 45.0/Bugatti Chiron 45.0 | "
    "yt_api=HTTP200 quota-live | script_ready_pool=2of126 | "
    "report=agent-meta/topic-priority-report-2026-12-17.md deliver=origin(Context B,no manual Telegram send)"
)
with open(LOG, 'a', encoding='utf-8') as f:
    f.write(line + '\n')
print('APPENDED:', line)
