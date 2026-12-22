#!/usr/bin/env python3
"""Confirm exact power figures from Wikipedia infobox for the key candidates."""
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

pages = ['McLaren 720S', 'McLaren 570S', 'McLaren 600LT', 'Bugatti Chiron', 'Bugatti Veyron',
         'Tesla Model 3', 'Ferrari LaFerrari', 'Ferrari 812']
data = wikitext(pages)
print('=== EXACT POWER FIGURES ===')
for pid, p in data.get('query', {}).get('pages', {}).items():
    title = p.get('title', '?')
    try:
        txt = p['revisions'][0]['slots']['main']['*']
    except Exception:
        continue
    print(f'\n--- {title} ---')
    # find the power= field with full template (may span lines)
    m = re.search(r'\|\s*power\s*=([^\n]*(?:\n(?!\s*\|)[^\n]*){0,3})', txt, re.I)
    if m:
        val = re.sub(r'<[^>]+>', '', m.group(1))
        val = re.sub(r'\{\{cite[^}]*\}\}', '', val)
        print('   power field:', ' '.join(val.split())[:300])
    m2 = re.search(r'\|\s*performance\s*=([^\n]*(?:\n(?!\s*\|)[^\n]*){0,2})', txt, re.I)
    if m2:
        print('   performance field:', ' '.join(re.sub(r'<[^>]+>','',m2.group(1)).split())[:200])
    # top power mentions
    hits = re.findall(r'([\d,]+(?:\.\d+)?)\s*(?:PS|hp\b|kW|bhp)', txt[:20000])
    if hits:
        print('   power tokens:', hits[:14])
