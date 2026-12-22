#!/usr/bin/env python3
"""Count LIVE runs + completion lines in wiki/log-ingestion.md (read-only)."""
import re
from pathlib import Path

p = Path('/home/hermes/car-evolution-project/wiki/log-ingestion.md')
lines = p.read_text(encoding='utf-8').splitlines()
live = 0
completions = []
for i, ln in enumerate(lines, 1):
    if 'AUTO WIKI INGESTION' in ln and 'LIVE' in ln:
        live += 1
    if re.search(r'✓\s*Brand .* ingested', ln):
        completions.append((i, ln.strip()))
print("total lines:", len(lines))
print("LIVE run headers:", live)
print("completion lines (✓ Brand X ingested):", len(completions))
for i, ln in completions[-6:]:
    print("  line %d: %s" % (i, ln))
print()
print("last 6 header lines:")
for ln in lines[-8:]:
    print("  ", ln[:150])
