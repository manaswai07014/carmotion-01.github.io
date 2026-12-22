#!/usr/bin/env python3
"""Fetch infobox power figures (wikitext) for top candidates + verify LaFerrari/488 truths."""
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

pages = ['McLaren 720S', 'Bugatti Chiron', 'Bugatti Veyron', 'McLaren 570S', 'McLaren 600LT',
         'Tesla Model 3', 'Ferrari LaFerrari', 'Ferrari 488', 'Ferrari F40', 'Ferrari 458',
         'Porsche 911', 'BMW M3']
data = wikitext(pages)
print('=== WIKIPEDIA INFOBOX POWER / PRODUCTION (wikitext) ===')
for pid, p in data.get('query', {}).get('pages', {}).items():
    title = p.get('title', '?')
    try:
        txt = p['revisions'][0]['slots']['main']['*']
    except Exception:
        print(f'\n--- {title} --- (no wikitext)'); continue
    print(f'\n--- {title} ---')
    # infobox fields of interest
    for field in ['power', 'engine', 'production', 'manufacturer', 'hp', 'torque', 'acceleration']:
        m = re.search(r'\|\s*' + field + r'\s*=([^\n]*)', txt, re.I)
        if m:
            val = re.sub(r'<[^>]+>', '', m.group(1)).strip()
            val = re.sub(r'\[\d+\]', '', val).strip()
            if val:
                print(f'   {field}: {val[:220]}')
    # inline hp/PS mentions
    hp = re.findall(r'([\d,]+(?:\.\d+)?)\s*(?:PS|hp\b|kW)', txt[:14000])
    if hp:
        print(f'   hp/PS/kW tokens in lead+infobox: {hp[:12]}')
