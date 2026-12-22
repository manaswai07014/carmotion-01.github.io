"""Structural-invisible-story + theme check for 2026-12-18 topic priority delivery."""
import json, re, pathlib, urllib.request, urllib.parse, ssl
BASE = pathlib.Path('/home/hermes/car-evolution-project')

audit = json.loads((BASE/'agent-meta/topic_priority_audit_2026-12-18.json').read_text(encoding='utf-8'))

# ---- 1. competitor cache: theme + brand counts (viewCount availability) ----
cache = json.loads((BASE/'agent-meta/competitor-cache.json').read_text(encoding='utf-8'))
print('=== cache timestamp:', cache.get('timestamp'))
theme_terms = {'military': ['military','army','tank','armored','armoured','wwii','world war','soviet','battle'],
               'truck': ['truck','lorry','pickup','van','hauler'],
               'motorcycle': ['motorcycle','motorbike','bike','riding'],
               'rivan': ['rivian','r2'], 'faraday': ['faraday'],
               'jaguar': ['jaguar','e-type'], 'honda': ['honda','s2000','nsx'],
               'toyota': ['toyota','supra','rav4'], 'porsche': ['porsche','boxster','911'],
               'tesla': ['tesla','model 3','model s','roadster'], 'bugatti': ['bugatti'],
               'mclaren': ['mclaren'], 'lamborghini': ['lamborghini'], 'ferrari': ['ferrari'],
               'audi': ['audi'], 'bmw': ['bmw'], 'mercedes': ['mercedes','mercedes-benz','amg']}
tot, views_present, zero_views = 0, 0, 0
theme = {k: 0 for k in theme_terms}
for chan, block in cache.items():
    if not isinstance(block, dict): continue
    for v in block.get('videos') or []:
        tot += 1
        vc = v.get('viewCount')
        if vc not in (None, ''): views_present += 1
        if vc in (0, '0'): zero_views += 1
        title = str(v.get('title', '')).lower()
        for k, terms in theme_terms.items():
            if any(t in title for t in terms): theme[k] += 1
print(f'  total shorts in cache: {tot} | viewCount present: {views_present} | viewCount==0: {zero_views}')
print('  theme / brand title-match counts:', json.dumps(theme, ensure_ascii=False))

# ---- 2. wiki coverage for invisible-story brands ----
SERIES = BASE/'wiki/series'
for slug in ['rivian','ford','dodge','jeep','land-rover','land_rover','hummer','gmc','volvo','scania','iveco','mack','volkswagen','bmw','mercedes','mercedes-amg','jaguar','honda','toyota','porsche','tesla']:
    d = SERIES/slug
    if d.exists():
        n = len(list(d.rglob('*.md')))
        print(f'  wiki/series/{slug}: EXISTS ({n} md)')
    else:
        print(f'  wiki/series/{slug}: MISSING')

# ---- 3. Wikipedia existence check for invisible stories (2+ independent sources) ----
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
def wiki_exists(title):
    url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&titles='
           + urllib.parse.quote(title) + '&redirects=1')
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 (car-evolution audit)'})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            d = json.loads(r.read())
            pages = d.get('query', {}).get('pages', {})
            for pid, p in pages.items():
                if pid == '-1' or 'missing' in p:
                    return False
                return p.get('title', title)
    except Exception as e:
        return f'ERR {type(e).__name__}'
for t in ['Rivian R2','Rivian R1T','Porsche Boxster','Jaguar E-Type','Faraday Future FF 91',
          'Mercedes-AMG GLC 63','Toyota RAV4 GR Sport','Honda S2000','Subaru WRX STI',
          'Peugeot 208','Alpine A290','Tesla Model 3','Tesla Roadster','Tesla Model S Plaid']:
    print(f'  Wikipedia "{t}": {wiki_exists(t)}')

# ---- 4. brief headline inventory for invisible-story counting ----
brief = (BASE/'agent-meta/daily-brief.md').read_text(encoding='utf-8')
items = audit['items']
def count(term):
    return [i['idx'] for i in items if term.lower() in (i['title']+' '+i['url']).lower()]
for term in ['rivian','faraday','porsche','mercedes','jaguar','honda','toyota','subaru','tesla','audi','stellantis','peugeot','alpine','lincoln']:
    h = count(term)
    if h: print(f'  brief headlines matching "{term}": {h}')
