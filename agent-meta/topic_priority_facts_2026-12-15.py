#!/usr/bin/env python3
"""Final fact-check bundle for the 2026-12-15 topic priority delivery.
Read-only: no wiki / DB / report mutation.
"""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
AGENT = BASE / 'agent-meta'
audit = json.loads((AGENT / 'topic_priority_audit_2026-12-15.json').read_text(encoding='utf-8'))

print('=== WIKI CENSUS ===')
print('  series .md total :', audit['wiki_series_total_md'])
print('  series with nodes:', audit['wiki_series_with_nodes'])
print('  stubs            :', audit['wiki_series_stub_count'])
print('  generations .md  :', audit['wiki_generations_total_md'],
      '| with nodes:', audit['wiki_generations_with_nodes'],
      '| folders:', audit['wiki_generations_brand_folders'])
print('  production flat-glob wiki_covered:', audit['production_wiki_coverage_count'])
print('  generator-ready pool:', audit['generator_ready_pool_size'])
for g in audit['generator_ready_pool']:
    print('    -', g['brand'], g['model'], 'nodes=', g['nodes'], g['file_read'])

print('\n=== SCRIPT RAW TOP-8 WIKI FLAGS (verify false negatives) ===')
SERIES = BASE / 'wiki/series'
for brand, models in [('Ferrari', ['458 Italia', '488 GTB', 'F40', 'LaFerrari', '812 Superfast']),
                      ('Lamborghini', ['Huracan', 'Aventador', 'Gallardo', 'Murcielago'])]:
    bl = brand.lower()
    for m in models:
        bdir = SERIES / bl
        if not bdir.exists():
            print(f'  {brand} {m}: BRAND FOLDER MISSING ({bdir})')
            continue
        found = []
        for p in bdir.rglob('*.md'):
            stem = p.stem.lower()
            ptoks = re.split(r'[^a-z0-9]+', m.lower())
            ptoks = [t for t in ptoks if t and t not in {'italia', 'superfast'}]
            if any(t in stem or t in p.parent.name.lower() for t in ptoks):
                t = p.read_text(encoding='utf-8', errors='ignore')
                n = len(re.findall(r'Node\s+\d+\s*:', t)) + len(re.findall(r'(?<![A-Za-z])#\d+\s*:', t))
                hp = len(re.findall(r'\d+\s*(?:hp|PS\b)', t, re.I))
                found.append(f"{p.relative_to(BASE)}({p.stat().st_size}B,n={n},hp={hp})")
        print(f'  {brand} {m}: ' + ('; '.join(found) if found else 'NO PAGE (true gap)'))

print('\n=== PRODUCTION NEWS HIT SOURCE (why Ferrari got +7) ===')
for i, t in enumerate(audit['news_titles'], 1):
    if 'ferrari' in t['title'].lower():
        print(f'  #{i} {t["title"][:140]}')

print('\n=== YT 429 ===')
print('  probes:', audit['yt_probe_count'], '| 429:', audit['yt_429_count'],
      '| non-200 entries:', len(audit['yt_non200']))

print('\n=== COMPETITOR LIVE TOTALS (sum both channels) ===')
for k, v in sorted(audit['live_competitor_totals'].items(), key=lambda kv: kv[1]):
    print(f'  {k:<16} {v}')

print('\n=== EARLY WARNING (recency scope) ===')
for t, d in audit['early_warning_recent_uploads']:
    print(f'  {t} ({d})')
