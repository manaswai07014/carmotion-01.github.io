#!/usr/bin/env python3
"""Trace BUG #5 pollution source lines for each brand (read-only)."""
import re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import auto_wiki_ingestion as awi

content = (BASE / 'agent-meta' / 'trend-report.md').read_text(encoding='utf-8')
lines = content.split('\n')

for brand in awi.BRAND_MODELS:
    hits = []
    for i, ln in enumerate(lines, 1):
        if brand in ln and re.search(r'\d+', ln):
            m = re.search(r'(\d+)', ln)
            hits.append((i, int(m.group(1)), ln.strip()[:120]))
    if not hits:
        continue
    last = hits[-1]
    print("brand=%-14s final=%-6d (line %d)" % (brand, last[1], last[0]))
    for i, v, txt in hits:
        flag = "  <== LAST (wins)" if i == last[0] else ""
        print("      L%-4d raw=%-6d %s%s" % (i, v, txt, flag))
    print()
