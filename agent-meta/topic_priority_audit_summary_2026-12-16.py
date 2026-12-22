#!/usr/bin/env python3
"""Summarise audit v3 JSON -> readable text."""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
d = json.loads((BASE/'agent-meta'/'topic_priority_audit_2026-12-16.json').read_text(encoding='utf-8'))
L = []
A = L.append

A('=== GENERATOR PROBE (3-layer readiness) ===')
for k, v in d['generator_probe'].items():
    if 'error' in v:
        A(f'{k}: ERROR {v["error"]}')
    else:
        files = v.get('files_read') or []
        f0 = files[0].split('wiki/')[-1] if files else 'none'
        A(f'{k}: page_found={v["page_found"]} nodes={v["nodes"]} prod={v.get("production")} eng={v.get("engine")} file={f0}')
A('')
A('=== CORRECTED TOP 16 ===')
A('rank | brand model | total | trend(src) | yt(src) | model-news | gap(src) | wiki pages')
for i, c in enumerate(d['corrected_top16'], 1):
    pages = '; '.join(f'{x["file"]} [{x["bytes"]}B nodes={x["nodes"]} hp={x["hp"]}] {x["prod"] or ""}' for x in c['pages']) or '-'
    A(f'{i}. {c["brand"]} {c["model"]} | {c["total"]} | {c["trend"]} ({c["trend_src"]}) | {c["yt"]} ({c["yt_src"]}) | '
      f'{c["news_model_hits"]} | {c["gap"]} ({c["gap_src"]}) | {pages}')
    for t in c['news_model_titles']:
        A(f'      NEWS: {t}')
A('')
A('=== YT FINAL PROBE ===')
for q in d.get('yt_probe_final', []):
    A(str(q))
A(f"recovered_from_prior_reports: {d.get('yt_recovered_count')}")
A(f"yt_unknown_candidates: {len(d.get('yt_unknown_candidates') or [])}")
for u in (d.get('yt_unknown_candidates') or [])[:20]:
    A('  unknown-yt: ' + u)
A('')
A('=== BRAND EXISTS / COOLDOWN ===')
for k, v in (d.get('brand_exists') or {}).items():
    A(f'  {k}: brand_exists={v}')
A('  cooldown: %s' % (d.get('cooldown_ok') or 'n/a'))
A('')
A('=== WIKI CENSUS ===')
A('  ' + str(d['wiki_census']))
A('')
A('=== RECENT UPLOADS (recency scope) ===')
for t in d['recent_upload_titles']:
    A('  - ' + t)
A('')
A('=== CACHE COUNTS (shorts count only; has_views=%s) ===' % d['cache_has_views'])
for k, v in sorted(d['cache_counts'].items(), key=lambda x: -x[1]):
    A(f'  {k}: {v}')
A('')
A('=== LIVE COMPETITOR ===')
comp = (BASE/'agent-meta'/'competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
for line in comp.split('\n'):
    m = re.match(r'\|\s*([A-Za-z][A-Za-z .\-]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        A(f"  {m.group(1).strip()}: total={int(m.group(2))+int(m.group(3))} (k={m.group(2)} m={m.group(3)})")
A('')
A('=== TREND ALL KEYWORDS ===')
for k, v in d['trend_all_keywords'].items():
    A(f'  {k}: {v}')
A('')
A('=== NEWS ITEMS PARSED: %s ===' % d['news_items_parsed'])

out = '\n'.join(L)
(BASE/'agent-meta'/'topic_priority_audit_2026-12-16.txt').write_text(out, encoding='utf-8')
print(out)
