#!/usr/bin/env python3
"""Wikipedia infobox verification for the 2026-12-15 corrected Top 8 candidates.
Read-only public API reads. No writes.
"""
import json, re, ssl, urllib.parse, urllib.request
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

PAGES = {
    'BMW M3': 'BMW M3',
    'Tesla Model 3': 'Tesla Model 3',
    'Aston Martin DB11': 'Aston Martin DB11',
    'Aston Martin DB9': 'Aston Martin DB9',
    'Aston Martin DBS': 'Aston Martin DBS',
    'Aston Martin One-77': 'Aston Martin One-77',
    'Aston Martin Valkyrie': 'Aston Martin Valkyrie',
    'Aston Martin Vantage': 'Aston Martin Vantage (2018)',
    'Bugatti Chiron': 'Bugatti Chiron',
    'Bugatti Veyron': 'Bugatti Veyron',
    'McLaren 720S': 'McLaren 720S',
    'Bugatti Divo': 'Bugatti Divo',
    'Bugatti Bolide': 'Bugatti Bolide',
    'Bugatti Tourbillon': 'Bugatti Tourbillon',
}


def fetch(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions'
           '&rvslots=main&rvprop=content&titles=' + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        data = json.loads(r.read())
    for _, p in data.get('query', {}).get('pages', {}).items():
        if p.get('missing'):
            return None
        revs = p.get('revisions') or []
        if not revs:
            return None
        return p.get('title'), revs[0].get('slots', {}).get('main', {}).get('*', '')
    return None


def infobox(txt):
    i = txt.find('{{Infobox')
    if i < 0:
        return ''
    depth = 0
    for j in range(i, len(txt) - 1):
        if txt[j:j + 2] == '{{':
            depth += 1
        elif txt[j:j + 2] == '}}':
            depth -= 1
            if depth == 0:
                return txt[i:j + 2]
    return txt[i:i + 4000]


def field(box, name):
    m = re.search(r'\|\s*' + name + r'\s*=\s*', box, re.I)
    if not m:
        return None
    start = m.end()
    depth = 0
    out = []
    k = start
    while k < len(box):
        if box[k:k + 2] == '{{':
            depth += 1
        elif box[k:k + 2] == '}}':
            if depth == 0:
                break
            depth -= 1
        if box[k] == '\n' and depth == 0:
            nxt = box[k + 1:k + 8]
            if re.match(r'\|\s*\w+\s*=', nxt):
                break
        out.append(box[k])
        k += 1
    v = ''.join(out).strip()
    v = re.sub(r'<ref[^>]*>.*?</ref>', '', v, flags=re.S)
    v = re.sub(r'<[^>]+>', '', v)
    v = v.replace('&nbsp;', ' ').replace('&', '&')
    v = re.sub(r'\s+', ' ', v).strip()
    return v[:280] or None


res = {}
for label, title in PAGES.items():
    try:
        got = fetch(title)
        if not got:
            print(f'{label:<22} -> Wikipedia page MISSING for "{title}"')
            res[label] = {'missing': True}
            continue
        page, wt = got
        box = infobox(wt)
        f = {k: field(box, k) for k in ('production', 'engine', 'engine_make', 'power',
                                       'horsepower', 'torque', 'layout', 'weight')}
        res[label] = {'page': page, **f}
        print(f'{label:<22} page={page}')
        for k in ('production', 'engine', 'power', 'horsepower', 'torque', 'layout'):
            if f[k]:
                print(f'{"":<22} {k:<11}= {f[k]}')
    except Exception as e:
        print(f'{label:<22} -> ERROR {type(e).__name__}: {e}')
        res[label] = {'error': str(e)}

(AGENT / 'topic_priority_wikipedia_2026-12-15.json').write_text(
    json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
print('\nsaved:', AGENT / 'topic_priority_wikipedia_2026-12-15.json')
