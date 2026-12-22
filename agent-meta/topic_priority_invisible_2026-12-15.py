#!/usr/bin/env python3
"""Wikipedia existence check for 2026-12-15's structurally-invisible stories.
Read-only public API reads.
"""
import json, ssl, urllib.parse, urllib.request
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
AGENT = BASE / 'agent-meta'

CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py / scripts/topic_priority_v2.py. Read-only public
# Wikipedia API reads; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = 'CarEvolutionAudit/1.0 (read-only verification)'

PAGES = [
    'Mercedes-AMG C53', 'Rivian R2', 'Rivian R2 (2027)', 'Lucid Gravity', 'Lucid Cosmos',
    'Cupra Leon', 'Maserati Tridente', 'GMC Sierra', 'Subaru Trailseeker',
    'Mitsubishi i-MiEV', 'Mazda CX-50', 'Ford Bronco Sport', 'Chevrolet Blazer EV',
    'Maserati MC20', 'Rolls-Royce Spectre', 'McLaren 750S', 'Mercedes-AMG G 63',
]


def exists(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&titles='
           + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
            data = json.loads(r.read())
    except Exception as e:
        return {'title': title, 'error': f'{type(e).__name__}: {e}'}
    for _, p in data.get('query', {}).get('pages', {}).items():
        if p.get('missing'):
            return {'title': title, 'exists': False, 'resolved': p.get('title')}
        return {'title': title, 'exists': True, 'resolved': p.get('title')}
    return {'title': title, 'exists': None}


res = []
for t in PAGES:
    r = exists(t)
    res.append(r)
    flag = 'EXISTS' if r.get('exists') else ('MISSING' if r.get('exists') is False else 'ERR')
    print(f"{flag:<8} {t:<28} -> {r.get('resolved') or r.get('error')}")

(AGENT / 'topic_priority_invisible_2026-12-15.json').write_text(
    json.dumps(res, indent=1, ensure_ascii=False), encoding='utf-8')
print('\nsaved:', AGENT / 'topic_priority_invisible_2026-12-15.json')
