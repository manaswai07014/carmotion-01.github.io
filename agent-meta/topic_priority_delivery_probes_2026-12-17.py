#!/usr/bin/env python3
"""Final 2026-12-17 delivery probes: invisible-story wiki coverage, competitor
saturation for those brands, generations write-back layout, and JDM mapping."""
import json
import re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki'
META = BASE / 'agent-meta'

print('=== WIKI COVERAGE FOR INVISIBLE-STORY BRANDS ===')
for b in ['rivian', 'citroen', 'citroën', 'bmw', 'reo', 'microverdi', 'ford', 'tesla',
          'mclaren', 'aston-martin', 'aston_martin', 'bugatti', 'ferrari']:
    d = WIKI / 'series' / b
    n = len(list(d.rglob('*.md'))) if d.is_dir() else 0
    bd = WIKI / 'brands' / b
    bn = len(list(bd.rglob('*.md'))) if bd.is_dir() else 0
    flat = WIKI / 'brands' / f'{b}.md'
    print(f'  {b}: series={"MISSING" if n == 0 else str(n) + " files"} | '
          f'brands_dir={bn} | brands_flat={"yes" if flat.exists() else "no"}')

print()
print('=== COMPETITOR CACHE SATURATION FOR INVISIBLE-STORY BRANDS ===')
cdata = json.loads((META / 'competitor-cache.json').read_text(encoding='utf-8'))
vids = []
for block in cdata.values():
    if isinstance(block, dict) and isinstance(block.get('videos'), list):
        vids.extend(block['videos'])
shorts = [v for v in vids if v.get('is_short')]
print(f'  cache timestamp={cdata.get("timestamp")} shorts={len(shorts)}')
for b in ['rivian', 'tesla', 'citroen', 'citroën', '2cv', 'bmw', 'mclaren', 'aston martin',
          'bugatti', 'ferrari', 'ktm', 'x-bow', 'reo']:
    rx = re.compile(r'(?<![a-z0-9])' + re.escape(b) + r'(?![a-z0-9])', re.I)
    hits = [v for v in shorts if rx.search(v.get('title') or '')]
    viral = [v for v in hits if (v.get('view_count') or 0) > 1_000_000]
    print(f'  {b}: {len(hits)} shorts, {len(viral)} viral, top='
          f'{max([v.get("view_count") or 0 for v in hits] or [0]):,}')

print()
print('=== GENERATIONS WRITE-BACK TARGET LAYOUT ===')
gen = WIKI / 'generations'
folders = sorted(d.name for d in gen.iterdir() if d.is_dir())
roots = sorted(f.name for f in gen.glob('*.md'))
print(f'  brand folders ({len(folders)}): {folders}')
print(f'  root-level flat files ({len(roots)}): {roots}')
print(f'  total md files: {len(list(gen.rglob("*.md")))}')
for b in ['tesla', 'mclaren', 'aston-martin', 'ferrari', 'bugatti', 'bmw', 'rivian', 'ktm']:
    print(f'    generations/{b}: {"EXISTS" if (gen / b).is_dir() else "MISSING (would create new folder)"}')

print()
print('=== JDM KEYWORD MAPPING CHECK ===')
trend_txt = (META / 'trend-report.md').read_text(encoding='utf-8')
main = trend_txt.split('## All Keywords', 1)[1].split('## RSS v3 Read-only Audit', 1)[0]
for line in main.split('\n'):
    if line.startswith('- JDM'):
        print('  pytrends All Keywords:', line)
rss = json.loads((META / 'topic_priority_rss_probe_2026-12-17.json').read_text(encoding='utf-8'))
for r in rss['keywords']:
    if r['keyword'] == 'JDM':
        print(f"  RSS v3 probe: score={r['score']} vel={r['velocity']}x src={r['sources']} articles={r['articles']}")
