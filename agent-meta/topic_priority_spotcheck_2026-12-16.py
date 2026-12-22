#!/usr/bin/env python3
"""Spot-check specific candidates in the v8 audit JSON (read-only)."""
import json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
d = json.loads((BASE/'agent-meta'/'topic_priority_audit_2026-12-16.json').read_text(encoding='utf-8'))

want = ['Tesla Model 3','Tesla Model S','Toyota Supra','Nissan GT-R R35','Honda NSX',
        'Porsche 911','Ferrari 458 Italia','BMW M4','BMW M5','BMW M8','Mercedes AMG A45']
allc = d['corrected_top16']
print('yt_unknown count:', d['yt_unknown_count'])
print('in unknown list?', {w: (w in d['yt_unknown']) for w in want})
print()
for w in want:
    hit = [c for c in allc if f"{c['brand']} {c['model']}" == w]
    if hit:
        c = hit[0]
        print(f"{w}: total={c['total']} trend={c['trend']}({c['trend_src']}) yt={c['yt']}({c['yt_src']}) "
              f"news={c['news_hits']} gap={c['gap']}({c['gap_src']}) gen_found={c['gen_found']} gen_nodes={c['gen_nodes']} "
              f"gen_file={c['gen_file']} pages={[p['file'] for p in c['pages']]}")
    else:
        print(f"{w}: NOT IN TOP16 (likely yt unknown)")
print()
print('tie band (45.0):', d['tie_band_45'])
print()
print('live competitor:', json.dumps(d['live_competitor'], ensure_ascii=False))
