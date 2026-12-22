#!/usr/bin/env python3
"""Read-only audit of topic_priority_v2.py 2026-11-30 run. Does NOT modify production code."""
import re, json, ssl, urllib.request, urllib.parse
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
BRIEF = BASE / 'agent-meta' / 'daily-brief.md'
COMP = BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md'
TREND = BASE / 'agent-meta' / 'trend-report.md'

NODE_RE = re.compile(r'Node\s+\d+:')

def load_news():
    """Same parse as production load_daily_news()."""
    content = BRIEF.read_text(encoding='utf-8')
    items = []
    for line in content.split('\n'):
        line = line.strip()
        m = re.match(r'\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)', line)
        if m and len(m.group(1)) > 10:
            items.append(m.group(1).strip())
    return items

def wb(text, token):
    """Word-boundary match, case-insensitive. token must appear as a whole word in text."""
    return re.search(r'(?<![a-z0-9])' + re.escape(token.lower()) + r'(?![a-z0-9])',
                     text.lower()) is not None

def strict_model_hits(items, brand, model):
    """Strict: model phrase must appear; brand-level hits counted separately."""
    ml = model.lower()
    bl = brand.lower()
    model_hits = []
    brand_only_hits = []
    for it in items:
        il = it.lower()
        if wb(it, ml):
            model_hits.append(it)
        elif wb(it, bl):
            brand_only_hits.append(it)
    return model_hits, brand_only_hits

def live_comp_counts():
    """Parse LIVE competitor table: sum both channel columns."""
    content = COMP.read_text(encoding='utf-8')
    counts = {}
    for line in content.split('\n'):
        if not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3:
            continue
        brand = cells[0]
        if brand.lower() in ('brand', '----', '---'):
            continue
        if not re.fullmatch(r'\d+', cells[1]) or not re.fullmatch(r'\d+', cells[2]):
            continue
        counts[brand.lower()] = int(cells[1]) + int(cells[2])
    return counts

def wiki_page_for(brand, model):
    """rglob search: any .md under wiki/series/<brand>/ whose path/stem mentions model tokens."""
    bdir = WIKI / brand.lower().replace(' ', '-')
    if not bdir.is_dir():
        bdir = WIKI / brand.lower().replace(' ', '_')
    if not bdir.is_dir():
        return None, 'no brand dir'
    model_l = model.lower()
    toks = [t for t in re.split(r'[\s\-]+', model_l) if t]
    hits = []
    for f in bdir.rglob('*.md'):
        stem = f.stem.lower()
        rel = str(f.relative_to(bdir)).lower()
        if model_l in stem or model_l in rel:
            hits.append(f)
    if not hits:
        # distinctive token match (e.g. '718' for 718 Cayman) but require brand dir
        for f in bdir.rglob('*.md'):
            stem = f.stem.lower()
            if all(t in stem for t in toks[:1]) and len(toks) >= 2:
                hits.append(f)
    if not hits:
        return None, 'no file'
    best = sorted(hits, key=lambda p: (len(p.stem), -p.stat().st_size))
    f = best[0]
    txt = f.read_text(encoding='utf-8', errors='replace')
    nodes = len(NODE_RE.findall(txt))
    return f, nodes

def generator_probe(brand, model):
    """Probe script_generator.read_series_page() the way production would."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('sg', BASE / 'scripts' / 'script_generator.py')
    sg = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(sg)
    except Exception as e:
        return ('IMPORT_ERROR', str(e))
    try:
        r = sg.read_series_page(brand, model)
    except Exception as e:
        return ('ERROR', str(e))
    if r is None:
        return ('NO_PAGE', None)
    if isinstance(r, dict):
        nodes = r.get('nodes') or r.get('data') or []
        return ('PAGE', f"nodes={len(nodes) if hasattr(nodes,'__len__') else '?'} keys={list(r.keys())[:6]}")
    return ('PAGE', f'type={type(r).__name__} len={len(r) if hasattr(r,"__len__") else "?"}')

def yt_probe():
    """Direct YouTube API probe, check for HTTP 429 specifically."""
    key = ''
    for line in (BASE / '.env').read_text().splitlines():
        if line.startswith('GOOGLE_API_KEY='):
            key = line.split('=', 1)[1].strip()
    if not key:
        return ('NOKEY', None)
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    out = {}
    for q in ['Porsche 911 evolution', 'BMW M3 evolution']:
        url = ('https://www.googleapis.com/youtube/v3/search?part=snippet&q='
               + urllib.parse.quote(q) + '&type=video&order=viewCount&maxResults=5&key=' + key)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                code = r.status
                data = json.loads(r.read())
                out[q] = (code, data.get('pageInfo', {}).get('totalResults', 0))
        except urllib.error.HTTPError as e:
            out[q] = ('HTTP_' + str(e.code), e.read()[:200].decode('utf-8', 'replace'))
        except Exception as e:
            out[q] = ('ERR', str(e))
    return ('OK', out)

news = load_news()
comp = live_comp_counts()
trend_txt = TREND.read_text(encoding='utf-8')

print('=== NEWS ITEMS PARSED:', len(news))
print('=== LIVE COMPETITOR COUNTS (sum both channels):')
for k, v in sorted(comp.items(), key=lambda x: x[1]):
    print(f'   {k}: {v}')
print()
print('=== PHANTOM PATH CHECK')
print('   exports/competitor/latest-report.md exists =', (BASE / 'exports' / 'competitor' / 'latest-report.md').exists())
print('   agent-meta/competitor-analysis-phase2-enhanced.md exists =', COMP.exists())
print()

CANDIDATES = [
    ('Porsche', '911'), ('Porsche', '718 Cayman'), ('Porsche', 'Boxster'),
    ('Porsche', 'Panamera'), ('Porsche', 'Taycan'), ('Ferrari', '458 Italia'),
    ('Ferrari', '488 GTB'), ('Ferrari', 'F40'), ('Ferrari', 'LaFerrari'),
    ('Ferrari', '812 Superfast'), ('BMW', 'M3'), ('McLaren', '720S'),
    ('Lamborghini', 'Huracan'), ('Lamborghini', 'Aventador'),
    ('Porsche', '918 Spyder'), ('Mercedes', 'AMG GT'), ('Tesla', 'Model 3'),
    ('Honda', 'NSX'), ('Nissan', 'GT-R R35'), ('Toyota', 'Supra'),
]

# live trend numbers from RSS v3 section (real 24h news activity)
RSS3 = {'BMW M3': 38, 'Nissan GT-R': 26, 'GTR R35': 23, 'hypercar': 23, 'Porsche 911': 22,
        'Honda NSX': 22, 'Mercedes AMG': 22, 'electric supercar': 22, 'Toyota Supra': 21,
        'Tesla Model 3': 21, 'Lamborghini': 20, 'GR Supra': 20, 'Ferrari': 0, 'Mazda RX-7': 0,
        'JDM': 0, 'drift car': 0}
# Trends API main table
TRENDS_API = {'JDM': 48, 'Mercedes AMG': 44, 'BMW M3': 38, 'Ferrari': 35, 'Lamborghini': 33,
              'Porsche 911': 20, 'Tesla Model 3': 18, 'GTR R35': 11, 'hypercar': 8,
              'Toyota Supra': 7, 'drift car': 7, 'GR Supra': 4, 'Honda NSX': 2,
              'Nissan GT-R': 0, 'Mazda RX-7': 0, 'electric supercar': 0}

def trend_for(brand, model):
    """Production applies BRAND-LEVEL keyword to all models of that brand."""
    for k, v in TRENDS_API.items():
        kl = k.lower()
        if kl in brand.lower() or brand.lower() in kl:
            return v, k, 'trends_api'
    # model-level match
    ml = model.lower()
    for k, v in TRENDS_API.items():
        if wb(k, ml) or wb(ml, k):
            return v, k, 'trends_api_model'
    return 10, 'none', 'default'

def blue_ocean(brand):
    g = comp.get(brand.lower())
    if g is None:
        return None, 'UNKNOWN (no live row)'
    if g <= 2: return 20, f'{g} shorts'
    if g <= 5: return 15, f'{g} shorts'
    if g <= 15: return 10, f'{g} shorts'
    return 3, f'{g}+ shorts'

rows = []
for brand, model in CANDIDATES:
    mh, bh = strict_model_hits(news, brand, model)
    # shared numeric code exclusion: 718 belongs to Boxster
    if model.lower().startswith('718'):
        mh = [h for h in mh if 'cayman' in h.lower()]
    news_pts = min(len(mh) * 7, 20)
    page, nodes = wiki_page_for(brand, model)
    bo_pts, bo_note = blue_ocean(brand)
    gen = generator_probe(brand, model)
    rows.append(dict(brand=brand, model=model, model_hits=mh, brand_only=bh,
                     news_pts=news_pts, page=str(page) if page else None, nodes=nodes,
                     bo=bo_pts, bo_note=bo_note, gen=gen))

print('=== STRICT MODEL-LEVEL NEWS RECOUNT (word boundary + shared-code exclusion)')
for r in rows:
    print(f"\n{r['brand']} {r['model']}")
    print(f"   model-level hits: {len(r['model_hits'])}  brand-only hits: {len(r['brand_only'])} -> News +{r['news_pts']}")
    for h in r['model_hits']:
        print(f"      MODEL: {h[:120]}")
    for h in r['brand_only'][:4]:
        print(f"      brand-only: {h[:110]}")
    print(f"   wiki(rglob): {r['page']}  nodes={r['nodes']}")
    print(f"   blue ocean: {r['bo']} ({r['bo_note']})")
    print(f"   generator probe: {r['gen']}")

print()
print('=== GENERATOR PROBE SUMMARY')
for r in rows:
    print(f"   {r['brand']} {r['model']}: {r['gen']}")

print()
print('=== YT API PROBE (429 check)')
print('  ', yt_probe())

print()
print('=== RSS v3 TOP KEYWORD -> CANDIDATE MAPPING')
print('   RSS v3 #1 BMW M3 = 38 -> BRAND_SERIES["BMW"] exists, top5 = M3/M4/M5/M8/i8')
print('   RSS v3 #2 Nissan GT-R = 26 -> BRAND_SERIES["Nissan"] exists, top5 = GT-R R35/R34/R33/R32/Skyline GT-R')
print('   RSS v3 #4 hypercar = 23 -> no brand key; synthetic ("Hypercar","Generic")')
print('   wiki/series/ford exists =', (WIKI / 'ford').is_dir())
