#!/usr/bin/env python3
"""Verify Ford competitor count from competitor-cache.json (theme-level cross-check)."""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
c = json.load(open(BASE / 'agent-meta' / 'competitor-cache.json'))
print('top-level keys:', list(c.keys()))
print('timestamp:', c.get('timestamp'))
for block in ('kiz', 'moto'):
    b = c.get(block)
    if not b:
        continue
    vids = b.get('videos', [])
    subs = b.get('subs')
    print(f'\n=== {block}: {len(vids)} videos, subs={subs}')
    tags = {}
    for v in vids:
        blob = json.dumps(v, ensure_ascii=False).lower()
        for kw in ('ford', 'gt40', 'gt41', 'hypercar', 'le mans', 'lemans', 'endurance',
                   'nissan', 'gtr', 'skyline', 'toyota', 'supra', 'honda', 'nsx',
                   'military', 'tank', 'humvee', 'm3', 'bmw'):
            if kw in blob:
                tags.setdefault(kw, []).append(v)
    for kw in ('ford', 'gt40', 'gt41', 'hypercar', 'le mans', 'lemans', 'military',
               'tank', 'humvee'):
        if kw in tags:
            print(f'   {kw}: {len(tags[kw])}')
    # Ford detail
    ford = tags.get('ford', [])
    if ford:
        print('   --- Ford-tagged videos ---')
        for v in ford[:10]:
            title = v.get('title') or v.get('snippet') or json.dumps(v)[:100]
            views = v.get('views') or v.get('viewCount') or v.get('view_count') or '?'
            print(f'      {str(title)[:100]} | views={views}')
