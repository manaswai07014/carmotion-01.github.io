#!/usr/bin/env python3
"""Grab the engine-spec table rows from Wikipedia for 720S / 570S / 600LT / Tesla Model 3."""
import urllib.request, urllib.parse, json, ssl, re

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

def wikitext(pages):
    titles = '|'.join(pages)
    api = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
           "&rvprop=content&rvslots=main&redirects=1&titles=" + urllib.parse.quote(titles))
    req = urllib.request.Request(api, headers={'User-Agent': 'CarMotionAudit/1.0 (read-only)'})
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        return json.loads(r.read())

for page in ['McLaren 720S', 'McLaren 570S', 'McLaren 600LT', 'Tesla Model 3']:
    data = wikitext([page])
    for pid, p in data.get('query', {}).get('pages', {}).items():
        title = p.get('title', page)
        try:
            txt = p['revisions'][0]['slots']['main']['*']
        except Exception:
            print(f'--- {title}: no wikitext'); continue
        print(f'\n=== {title} ===')
        # infobox power / engine spec rows
        for m in re.finditer(r'\|\s*(power|engine|torque|acceleration|top speed)\s*=\s*([^\n]*)', txt, re.I):
            val = re.sub(r'<[^>]+>', '', m.group(2)).strip()
            val = re.sub(r'\{\{cite[^}]*\}\}', '', val).strip()
            if val and val not in ('N/A',):
                print(f'  [{m.group(1)}] {val[:240]}')
        # engine spec table rows with hp
        rows = [l for l in txt.split('\n') if re.search(r'\|\s*[\d,]{3,4}\s*\|\s*[\d,]{3,4}', l)]
        for l in rows[:6]:
            clean = re.sub(r'<[^>]+>', '', l)
            clean = re.sub(r'\[\d+\]', '', clean)
            print('  row:', ' '.join(clean.split())[:230])
