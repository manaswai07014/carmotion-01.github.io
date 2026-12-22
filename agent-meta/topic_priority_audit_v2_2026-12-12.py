#!/usr/bin/env python3
"""Audit v2 — corrected recompute for topic_priority_v2 (2026-12-12).
Fixes v1 bugs: (a) model-specific trend keyword must NOT boost sibling models,
(b) shared numeric model-code must not cross-match sibling news,
(c) wiki page search broadened (brand aggregate files + token overlap).
Adds: live YouTube API probe with 429 detection, military/utility theme scan.
Read-only: no production code change, no history write, no Telegram send.
"""
import json, re, sys, asyncio, ssl, urllib.request, urllib.parse
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
out = {}

import topic_priority_v2 as tpv
prod_trends = tpv.load_trend_report()
news_items = tpv.load_daily_news()

# ── RSS v3 read-only (never save_today_to_history) ──────────────────────────
rss = {}
try:
    import trend_monitor_v3 as tmv
    async def probe():
        return await tmv.fetch_all_rss(tmv.KEYWORDS)
    rss_results, rss_source = asyncio.run(probe())
    history = tmv.load_history()
    scored = [tmv.score_keyword(r, history) for r in rss_results]
    for r in sorted(scored, key=lambda x: -x.get('score', 0)):
        rss[r['keyword']] = {
            'score': r.get('score'),
            'velocity': round(r.get('velocity', 1.0), 2),
            'sources': len(r.get('sources', []) or []),
        }
    out['rss_v3_source'] = rss_source
except Exception as e:
    out['rss_v3_error'] = f'{type(e).__name__}: {e}'
out['rss_v3'] = rss

# ── LIVE competitor + cache counts ──────────────────────────────────────────
comp = (BASE / 'agent-meta/competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
live_brand = {}
for line in comp.split('\n'):
    m = re.match(r'^\|\s*([A-Za-z][A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        live_brand[m.group(1).strip().lower()] = int(m.group(2)) + int(m.group(3))

cache_titles = []
cp = BASE / 'agent-meta/competitor-cache.json'
if cp.exists():
    data = json.loads(cp.read_text(encoding='utf-8'))
    for ch in ('kiz', 'moto'):
        for v in ((data.get(ch) or {}).get('videos') or []):
            t = (v.get('title') or '')
            if t:
                cache_titles.append(t)
BRANDS = ['Ferrari','Lamborghini','Porsche','McLaren','Bugatti','BMW','Mercedes','Audi','Nissan',
          'Toyota','Honda','Ford','Maserati','Bentley','Rolls-Royce','Aston Martin','Koenigsegg',
          'Tesla','Range Rover','KTM','Dodge','Chevrolet','Jeep','Volvo','Scania','Mitsubishi']
cache_brand = {}
for b in BRANDS:
    n = sum(1 for t in cache_titles if re.search(r'(?<![A-Za-z])' + re.escape(b) + r'(?![A-Za-z])', t, re.I))
    if n:
        cache_brand[b.lower()] = n
out['live_competitor_totals'] = live_brand
out['cache_brand_counts'] = cache_brand
out['cache_total_shorts'] = len(cache_titles)

# ── Military / utility theme scan ──────────────────────────────────────────
MIL_PAT = re.compile(r'\b(military|armou?red|tank|army|war|ww2|wwii|soviet|army truck|truck|trailer|'
                      r'fire truck|ambulance|bulldozer|battlefield|nascar|off-road|jeep|hummer)\b', re.I)
mil_titles = [t for t in cache_titles if MIL_PAT.search(t)]
out['military_utility_theme'] = {
    'shorts_matched': len(mil_titles),
    'sample': mil_titles[:12],
}
# wiki coverage for military/utility brands
SERIES = BASE / 'wiki/series'
mil_brands = ['ford','dodge','chevrolet','jeep','hummer','land-rover','gmc','mack','volvo','scania','iveco','ram','mercedes-amg']
mil_cov = {}
for b in mil_brands:
    d = SERIES / b
    files = list(d.rglob('*.md')) if d.is_dir() else []
    withnodes = 0
    for p in files:
        t = p.read_text(encoding='utf-8', errors='ignore')
        if re.search(r'Node\s+\d+\s*:|(?<![A-Za-z])#\d+\s*:', t):
            withnodes += 1
    mil_cov[b] = {'files': len(files), 'with_nodes': withnodes, 'exists': d.is_dir()}
out['military_wiki_coverage'] = mil_cov

# ── Trend mapping: model-specific vs brand-level ────────────────────────────
# RSS keywords and their scope. "pure brand" = propagates to all models of brand.
# Anything with a model token inside = model-specific (do NOT boost siblings).
RSS_SCOPE = {
    'Porsche 911': ('model', {'911'}),
    'Tesla Model 3': ('model', {'model 3'}),
    'BMW M3': ('model', {'m3'}),
    'Honda NSX': ('model', {'nsx'}),
    'Toyota Supra': ('series', {'supra', 'gr supra'}),
    'Nissan GT-R': ('series', {'gt-r', 'gtr'}),
    'Mercedes AMG': ('brand', {'amg'}),
    'Ferrari': ('brand', None),
    'JDM': ('brand', None),
}
def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()

def trend_for(brand, model):
    bl = norm(brand); ml = norm(model)
    for kw, d in rss.items():
        scope, toks = RSS_SCOPE.get(kw, ('brand', None))
        if scope == 'model':
            if norm(kw) == ml or norm(kw) == norm(brand + ' ' + model):
                return d['score'], 'rss-v3 model'
            continue
        if scope == 'series':
            if norm(kw).split()[-1] in ml.split() and norm(brand).split()[0] in norm(kw):
                return d['score'], 'rss-v3 series'
            continue
        # brand-level: only when the keyword is exactly a brand word
        if norm(kw) == bl or (bl in norm(kw) and norm(kw).split()[-1] in ml.split()):
            return d['score'], 'rss-v3 brand'
    # pytrends fallback (brand-level only)
    for kw, v in prod_trends.items():
        if norm(kw) == bl:
            return v, 'pytrends brand'
    return 0, 'none'

# ── Strict model-level news match with shared-code exclusion ────────────────
GENERIC = {'model','models','series','car','cars','the','and','gt','amg','r','s','one','ev','st'}
# shared numeric codes: token owned by a sibling model -> must not cross-match
SHARED_CODES = {'718': 'boxster', '911': None, 'r35': None}
def strict_hit(brand, model, text):
    t = norm(text); bl = norm(brand); ml = norm(model)
    if bl and ml and bl in t and ml in t:
        return True
    tokens = [w for w in ml.split() if w not in GENERIC]
    if not tokens or bl not in t:
        return False
    for tok in tokens:
        if tok in SHARED_CODES and SHARED_CODES[tok]:
            continue  # shared code belongs to a sibling model
        if re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', t):
            return True
    return False

cands = [(b, m) for b, ms in tpv.BRAND_SERIES.items() for m in ms]
strict_news = {}
for brand, model in cands:
    hits = [it for it in news_items if strict_hit(brand, model, it)]
    if hits:
        strict_news[f'{brand}|{model}'] = hits
out['strict_model_news_hits'] = strict_news

# ── blue ocean ──────────────────────────────────────────────────────────────
def blue_for(brand):
    bl = brand.lower()
    if bl in live_brand:
        n, src = live_brand[bl], 'LIVE'
    elif bl in cache_brand:
        n, src = cache_brand[bl], 'cache'
    else:
        return None, 'unknown'
    if n <= 2: return 20, src
    if n <= 5: return 15, src
    if n <= 15: return 10, src
    return 3, src

# ── recency (Early Warning scoped) ─────────────────────────────────────────
recent_scope = []
for line in comp.split('\n'):
    m = re.match(r'\s*•\s*(.+?)\s*\((\d{4}-\d{2}-\d{2})\)', line)
    if m:
        recent_scope.append((m.group(1), m.group(2)))
def recency_for(brand, model):
    bl = norm(brand); ml = norm(model)
    for title, date in recent_scope:
        tl = norm(title)
        if bl and re.search(r'(?<![a-z0-9])' + re.escape(bl) + r'(?![a-z0-9])', tl):
            return -10, title
        if len(ml) > 3 and re.search(r'(?<![a-z0-9])' + re.escape(ml) + r'(?![a-z0-9])', tl):
            return -10, title
    return 0, None

# ── Live YouTube probe (bounded, 429-aware) ─────────────────────────────────
api_key = tpv.load_api_key()
def yt_probe(q):
    if not api_key:
        return {'q': q, 'error': 'no key'}
    url = ('https://www.googleapis.com/youtube/v3/search?part=snippet&q='
           + urllib.parse.quote(q) + '&type=video&order=viewCount&maxResults=1&key=' + api_key)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15, context=tpv.CTX) as r:
            d = json.loads(r.read())
            return {'q': q, 'status': 200, 'total': d.get('pageInfo', {}).get('totalResults', 0)}
    except urllib.error.HTTPError as e:
        return {'q': q, 'status': e.code, 'error': 'QUOTA_429' if e.code == 429 else str(e)}
    except Exception as e:
        return {'q': q, 'error': f'{type(e).__name__}: {e}'}

PROBE_TARGETS = [('Porsche','911'), ('Porsche','718 Cayman'), ('Porsche','Boxster'),
                 ('Toyota','Supra'), ('Toyota','GR Supra'), ('Nissan','GT-R R35'),
                 ('Honda','NSX'), ('BMW','M3'), ('BMW','M5'), ('Mercedes','AMG GT'),
                 ('Mercedes','C63 AMG'), ('Ferrari','458 Italia'), ('Ferrari','488 GTB'),
                 ('Ferrari','F40'), ('Lamborghini','Huracan'), ('Lamborghini','Aventador'),
                 ('Lamborghini','Gallardo'), ('Lamborghini','Murcielago'), ('Lamborghini','Diablo'),
                 ('Tesla','Model 3'), ('Tesla','Model S'), ('Tesla','Cybertruck'),
                 ('McLaren','720S'), ('McLaren','570S'), ('Bugatti','Chiron'),
                 ('Aston Martin','DB11'), ('Maserati','MC20')]
yt_res = {}
for b, m in PROBE_TARGETS:
    yt_res[f'{b}|{m}'] = yt_probe(f'{b} {m} evolution')
out['youtube_probe'] = yt_res
out['youtube_429_count'] = sum(1 for v in yt_res.values() if v.get('status') == 429 or v.get('error') == 'QUOTA_429')

# ── Recompute ───────────────────────────────────────────────────────────────
scored = []
for brand, model in cands:
    tv, tsrc = trend_for(brand, model)
    yt = yt_res.get(f'{brand}|{model}', {})
    yt_total = yt.get('total', 0) if yt.get('status') == 200 else 0
    news_hits = strict_news.get(f'{brand}|{model}', [])
    news_pts = min(len(news_hits) * 7, 20)
    bo, bosrc = blue_for(brand)
    if bo is None:
        bo, bosrc = 10, 'unknown->mid'
    rec, rec_title = recency_for(brand, model)
    total = min(tv * 0.35, 35) + min(yt_total * 0.02, 25) + news_pts + bo + rec
    scored.append({
        'brand': brand, 'model': model, 'total': round(total, 1),
        'trend': tv, 'trend_src': tsrc,
        'yt': yt_total, 'yt_status': yt.get('status', yt.get('error')),
        'news': len(news_hits), 'news_titles': news_hits,
        'blue': bo, 'blue_src': bosrc,
        'recency': rec, 'rec_title': rec_title,
    })
scored.sort(key=lambda x: (-x['total'], x['brand'], x['model']))
out['corrected_top12'] = scored[:12]
out['corrected_top8'] = scored[:8]

# ── Three-layer wiki readiness for corrected Top 8 ─────────────────────────
import script_generator as sg
def count_nodes(text):
    n = len(re.findall(r'Node\s+\d+\s*:', text))
    n += len(re.findall(r'(?<![A-Za-z])#\d+\s*:', text))
    n += len(re.findall(r'^\|\s*\d+\s*\|', text, re.M))
    return n
def hp_count(text):
    return len(re.findall(r'\d+\s*(?:hp|PS\b)', text, re.I))

all_series = list(SERIES.rglob('*.md'))
def brand_dir_for(brand):
    for cand in (brand.lower().replace(' ', '-'), brand.lower().replace(' ', '_'), brand.lower()):
        d = SERIES / cand
        if d.is_dir():
            return d
    return None

readiness = []
for r in scored[:8]:
    brand, model = r['brand'], r['model']
    d = brand_dir_for(brand)
    pages = []
    if d:
        toks = [w for w in norm(model).split() if w not in GENERIC and len(w) > 2]
        for p in sorted(d.rglob('*.md')):
            t = p.read_text(encoding='utf-8', errors='ignore')
            n = count_nodes(t)
            if n:
                pages.append({'path': str(p.relative_to(BASE)), 'bytes': p.stat().st_size,
                              'nodes': n, 'hp': hp_count(t)})
        # also list stub pages matching model tokens
        stubs = []
        for p in sorted(d.rglob('*.md')):
            rel = str(p.relative_to(d)).lower()
            if any(re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', rel)
                   for tok in toks) and not any(x['path'].endswith(str(p.relative_to(BASE))) for x in pages):
                t = p.read_text(encoding='utf-8', errors='ignore')
                if count_nodes(t) == 0:
                    stubs.append({'path': str(p.relative_to(BASE)), 'bytes': p.stat().st_size})
        pages += stubs
    reads = []
    orig = Path.read_text
    def traced(self, *a, **k):
        reads.append(str(self))
        return orig(self, *a, **k)
    Path.read_text = traced
    try:
        res = sg.read_series_page(brand.lower(), model)
        res2 = sg.read_series_page(brand.lower().replace(' ', '-'), model)
    except Exception as e:
        res = res2 = {'error': str(e)}
    finally:
        Path.read_text = orig
    gf = next((rr.replace(str(BASE) + '/', '') for rr in reads if 'wiki/series' in rr), None)
    gn = len(res.get('nodes', []) or []) if isinstance(res, dict) else 0
    readiness.append({
        'brand': brand, 'model': model,
        'wiki_pages': pages,
        'generator_file_read': gf,
        'generator_nodes': gn,
        'generator_production': res.get('production') if isinstance(res, dict) else None,
        'generator_engine': res.get('engine') if isinstance(res, dict) else None,
        'generator_alt_slug_nodes': len(res2.get('nodes', []) or []) if isinstance(res2, dict) else 0,
    })
out['corrected_top8_readiness'] = readiness

# ── Generator pool-wide readiness ──────────────────────────────────────────
pool_ready = []
for brand, model in cands:
    try:
        res = sg.read_series_page(brand.lower(), model)
    except Exception:
        res = None
    n = len(res.get('nodes', []) or []) if isinstance(res, dict) else 0
    if n:
        pool_ready.append({'brand': brand, 'model': model, 'nodes': n,
                           'production': res.get('production'), 'engine': res.get('engine')})
out['pool_script_ready'] = pool_ready
out['pool_script_ready_count'] = len(pool_ready)

print(json.dumps(out, indent=2, ensure_ascii=False))
