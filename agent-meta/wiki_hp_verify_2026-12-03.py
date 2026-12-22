#!/usr/bin/env python3
"""Verify official HP figures for Top candidates via Wikipedia API (web_search backend
returned 403, so use the documented Wikipedia action=query&prop=extracts workaround)."""
import urllib.request, urllib.parse, json, ssl, re

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def wiki_extract(pages):
    titles = '|'.join(pages)
    api = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=extracts"
           "&explaintext=1&exintro=1&redirects=1&titles=" + urllib.parse.quote(titles))
    req = urllib.request.Request(api, headers={'User-Agent': 'CarMotionAudit/1.0 (read-only)'})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        return json.loads(r.read())

pages = ['McLaren 720S', 'Bugatti Chiron', 'Bugatti Veyron', 'Porsche 911', 'Tesla Model 3',
         'McLaren 570S', 'McLaren 600LT', 'Ferrari F40', 'Ferrari 458', 'Ferrari 488',
         'BMW M3', 'Mazda RX-7', 'Honda NSX']
data = wiki_extract(pages)
q = data.get('query', {})
print('=== WIKIPEDIA EXTRACTS (official power/production lines) ===')
for pid, p in q.get('pages', {}).items():
    title = p.get('title', '?')
    ex = p.get('extract', '') or ''
    # pull power + production lines
    lines = [l.strip() for l in ex.split('\n') if l.strip()]
    keep = [l for l in lines if re.search(r'(hp|PS|kW|produced|production|engine|0–60|0-60)', l, re.I)]
    print(f'\n--- {title} ---')
    for l in keep[:4]:
        print('   ', l[:300])
    if not keep:
        print('    (no matching line in extract; extract len=%d)' % len(ex))
