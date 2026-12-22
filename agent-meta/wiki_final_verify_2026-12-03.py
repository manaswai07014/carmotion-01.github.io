#!/usr/bin/env python3
"""1) Exact 720S/570S/600LT power figures. 2) Are today's news models real production models?"""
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

def search_titles(q, limit=3):
    api = ("https://en.wikipedia.org/w/api.php?action=query&format=json&generator=search"
           "&gsrsearch=" + urllib.parse.quote(q) + f"&gsrlimit={limit}&gsrnamespace=0")
    req = urllib.request.Request(api, headers={'User-Agent': 'CarMotionAudit/1.0 (read-only)'})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        d = json.loads(r.read())
    pages = d.get('query', {}).get('pages', {})
    return [(p.get('title'), p.get('index', 99)) for p in pages.values()]

print('=== 1. POWER FIGURES (raw wikitext scan) ===')
for page in ['McLaren 720S', 'McLaren 570S', 'McLaren 600LT']:
    data = wikitext([page])
    for pid, p in data.get('query', {}).get('pages', {}).items():
        try:
            txt = p['revisions'][0]['slots']['main']['*']
        except Exception:
            continue
        print(f'\n--- {p.get("title")} ---')
        # search anywhere for power expressions like "710 hp" / "530 kW" / "720 PS"
        for pat in [r'([\d,]{3,4})\s*hp\b', r'([\d,]{3,4})\s*PS\b', r'([\d,]{3,4})\s*kW\b',
                    r'Power[^\n]{0,120}']:
            hits = re.findall(pat, txt[:30000], re.I)
            if hits:
                print(f'   {pat[:24]:<26} -> {hits[:8]}')

print('\n=== 2. DO TODAY\'S NEWS MODELS EXIST ON WIKIPEDIA? ===')
for q in ['Audi SQ9', 'Audi Q9', 'Infiniti QX65', 'Chevrolet Corvette Grand Sport',
          'Mitsubishi Lancer Evolution', 'Nissan Skyline', 'Honda Alpha SUV',
          'BMW M2 CS', 'Ferrari 296 Speciale', 'Novitec Ferrari 296']:
    res = search_titles(q, 3)
    print(f'  {q:34} -> {res if res else "NO RESULTS"}')
