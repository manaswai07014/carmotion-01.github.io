#!/usr/bin/env python3
"""Inspect previous-day audit JSON (2026-12-15) for recoverable YT totals per candidate."""
import json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
for day in ['2026-12-15','2026-12-11','2026-12-08']:
    p = BASE/'agent-meta'/f'topic_priority_audit_{day}.json'
    if not p.exists():
        print(day, 'MISSING'); continue
    d = json.loads(p.read_text(encoding='utf-8'))
    print('===', day, 'keys:', list(d.keys())[:12])
    for key in ('corrected_top8','corrected_top12','corrected_top16','corrected'):
        if key in d:
            rows = d[key]
            print(f'  [{key}] {len(rows)} rows')
            for r in rows[:14]:
                if isinstance(r, dict):
                    print('   ', r.get('brand'), r.get('model'), '| total=', r.get('total'),
                          '| yt=', r.get('yt'), r.get('yt_src'), '| trend=', r.get('trend'), r.get('trend_src'),
                          '| news=', r.get('news_hits') or r.get('news_model_hits'), '| gap=', r.get('gap'))
            break
    print()
