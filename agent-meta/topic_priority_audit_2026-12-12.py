#!/usr/bin/env python3
"""Read-only audit for topic_priority_v2 — 2026-12-12.
Does NOT modify production code, does NOT write history, does NOT send Telegram.
"""
import json, re, sys, asyncio
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))

out = {}

# ── 1. Production parser reproduction (what the script actually saw) ─────────
import topic_priority_v2 as tpv

prod_trends = tpv.load_trend_report()
out['production_trends_seen'] = prod_trends
out['production_competitor_gaps'] = tpv.load_competitor_gaps()
out['production_wiki_coverage_count'] = len(tpv.get_wiki_coverage())
out['production_recent_topics'] = tpv.get_recent_topics()
out['phantom_recent_path_exists'] = (BASE / 'exports/competitor/latest-report.md').exists()

news_items = tpv.load_daily_news()
out['production_news_items_count'] = len(news_items)

# ── 2. LIVE competitor table (sum both channels) ────────────────────────────
comp = (BASE / 'agent-meta/competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
live_brand = {}
for line in comp.split('\n'):
    m = re.match(r'^\|\s*([A-Za-z][A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        live_brand[m.group(1).strip().lower()] = int(m.group(2)) + int(m.group(3))
out['live_competitor_totals'] = live_brand

# ── 3. competitor-cache.json fallback counts (titles scan) ───────────────────
cache_path = BASE / 'agent-meta/competitor-cache.json'
cache_brand = {}
if cache_path.exists():
    data = json.loads(cache_path.read_text(encoding='utf-8'))
    titles = []
    for ch in ('kiz', 'moto'):
        blk = data.get(ch) or {}
        for v in (blk.get('videos') or []):
            t = (v.get('title') or '')
            if t:
                titles.append(t)
    brand_pats = ['Ferrari','Lamborghini','Porsche','McLaren','Bugatti','BMW','Mercedes','Audi',
                  'Nissan','Toyota','Honda','Ford','Maserati','Bentley','Rolls-Royce','Aston Martin',
                  'Koenigsegg','Tesla','Range Rover','KTM','Dodge','Chevrolet','Jeep','Volvo','Scania']
    for b in brand_pats:
        n = sum(1 for t in titles if re.search(r'(?<![A-Za-z])' + re.escape(b) + r'(?![A-Za-z])', t, re.I))
        if n:
            cache_brand[b.lower()] = n
out['cache_brand_counts'] = cache_brand
out['cache_total_shorts'] = len(titles)

# ── 4. Strict model-level news match (word boundary + distinctive token) ─────
GENERIC = {'model','models','series','car','cars','the','and','gt','amg','r','s','one','ev'}
def strict_hit(brand, model, text):
    t = text.lower()
    bl = brand.lower()
    ml = model.lower()
    # full phrase match
    if bl in t and ml in t:
        return True
    tokens = [w for w in re.split(r'[^a-z0-9]+', ml) if w and w not in GENERIC]
    if not tokens:
        return False
    if bl not in t:
        return False
    for tok in tokens:
        if re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', t):
            return True
    return False

cands = []
for brand, models in tpv.BRAND_SERIES.items():
    for m in models:
        cands.append((brand, m))
out['candidate_pool_size'] = len(cands)

# model news hits over today's 20 titles
strict_news = defaultdict(list)
for brand, model in cands:
    hits = [it for it in news_items if strict_hit(brand, model, it)]
    if hits:
        strict_news[(brand, model)] = hits
out['strict_model_news_hits'] = {f'{k[0]}|{k[1]}': v for k, v in strict_news.items()}

# ── 5. Wiki three-layer readiness (rglob + node count + generator reach) ────
import script_generator as sg

def count_nodes(text):
    n = len(re.findall(r'Node\s+\d+\s*:', text))
    n += len(re.findall(r'(?<![A-Za-z])#\d+\s*:', text))
    n += len(re.findall(r'^\|\s*\d+\s*\|', text, re.M))
    return n

def hp_fields(text):
    return len(re.findall(r'\d+\s*(?:hp|PS\b)', text, re.I))

SERIES = BASE / 'wiki/series'
all_series = list(SERIES.rglob('*.md'))
node_pages = []
for p in all_series:
    t = p.read_text(encoding='utf-8', errors='ignore')
    c = count_nodes(t)
    if c:
        node_pages.append((str(p.relative_to(SERIES)), c, hp_fields(t), p.stat().st_size))
out['wiki_series_total_md'] = len(all_series)
out['wiki_series_with_nodes'] = len(node_pages)
out['wiki_series_stub_count'] = len(all_series) - len(node_pages)

def find_page(brand, model):
    """rglob search: token match on filename/dir, excluding shared-code traps."""
    bl = brand.lower().replace(' ', '-')
    ml = model.lower()
    toks = [w for w in re.split(r'[^a-z0-9]+', ml) if w and w not in GENERIC]
    hits = []
    for p in all_series:
        rel = str(p.relative_to(SERIES)).lower()
        if not rel.startswith(bl + '/') and not rel.startswith(bl.replace('-', '_') + '/'):
            continue
        if not toks:
            continue
        if any(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', rel) for t in toks):
            hits.append(p)
    return hits

# ── 6. Generator probe (traced reads) ───────────────────────────────────────
reads = []
_orig_read = Path.read_text
def traced(self, *a, **k):
    try:
        reads.append(str(self))
    except Exception:
        pass
    return _orig_read(self, *a, **k)

# ── 7. Recency scope from real report Early Warning ─────────────────────────
recent_scope = []
for line in comp.split('\n'):
    m = re.match(r'\s*•\s*(.+?)\s*\((\d{4}-\d{2}-\d{2})\)', line)
    if m:
        recent_scope.append((m.group(1), m.group(2)))
out['early_warning_recent_uploads'] = recent_scope

# ── 8. RSS v3 read-only probe (never save_today_to_history) ─────────────────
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
            'articles': r.get('article_count', r.get('count', 0)),
        }
    out['rss_v3_source'] = rss_source
except Exception as e:
    out['rss_v3_error'] = f'{type(e).__name__}: {e}'
out['rss_v3'] = rss

# ── 9. Recompute corrected Top 8 ───────────────────────────────────────────
# Trend: RSS v3 model-keyword when available, else pytrends; brand-level propagates.
def trend_for(brand, model):
    ml = model.lower()
    # model-specific RSS keyword
    for kw, d in rss.items():
        if kw.lower() == ml:
            return d['score'], 'rss-v3 model'
    # brand-level RSS keyword
    bl = brand.lower()
    for kw, d in rss.items():
        if kw.lower() == bl or (bl in kw.lower() and kw.lower() not in ('hypercar',)):
            return d['score'], 'rss-v3 brand'
    # pytrends fallback
    for kw, v in prod_trends.items():
        if kw.lower() == bl:
            return v, 'pytrends brand'
    return 0, 'none'

def blue_for(brand):
    bl = brand.lower()
    if bl in live_brand:
        n = live_brand[bl]
        src = 'LIVE'
    elif bl in cache_brand:
        n = cache_brand[bl]
        src = 'cache'
    else:
        return None, 'unknown'
    if n <= 2: return 20, src
    if n <= 5: return 15, src
    if n <= 15: return 10, src
    return 3, src

def recency_for(brand, model):
    bl = brand.lower()
    ml = model.lower()
    for title, date in recent_scope:
        tl = title.lower()
        if re.search(r'(?<![a-z0-9])' + re.escape(bl) + r'(?![a-z0-9])', tl):
            return -10, title
        if len(ml) > 3 and re.search(r'(?<![a-z0-9])' + re.escape(ml) + r'(?![a-z0-9])', tl):
            return -10, title
    return 0, None

YT = {  # recovered from the script's own report (all HTTP 200 today)
    ('Lamborghini','Huracan'):1000000, ('Lamborghini','Aventador'):1000000,
    ('Lamborghini','Gallardo'):675800, ('Lamborghini','Murcielago'):970478,
    ('Lamborghini','Diablo'):832609, ('Ferrari','458 Italia'):555417,
    ('Ferrari','488 GTB'):902714, ('Ferrari','F40'):1000000,
}

scored = []
for brand, model in cands:
    tv, tsrc = trend_for(brand, model)
    yt = YT.get((brand, model))
    if yt is None:
        yt = 1250  # scoring cap reached at 1250; conservative saturated floor
    news_hits = strict_news.get((brand, model), [])
    news_pts = min(len(news_hits) * 7, 20)
    bo, bosrc = blue_for(brand)
    if bo is None:
        bo, bosrc = 10, 'unknown->mid'
    rec, rec_title = recency_for(brand, model)
    total = min(tv * 0.35, 35) + min(yt * 0.02, 25) + news_pts + bo + rec
    scored.append({
        'brand': brand, 'model': model, 'total': round(total, 1),
        'trend': tv, 'trend_src': tsrc,
        'yt': yt, 'yt_sat': yt >= 1250,
        'news': len(news_hits), 'news_titles': news_hits,
        'blue': bo, 'blue_src': bosrc,
        'recency': rec, 'rec_title': rec_title,
    })
scored.sort(key=lambda x: (-x['total'], x['brand'], x['model']))
out['corrected_top12'] = scored[:12]
out['corrected_top8'] = scored[:8]

# ── 10. Three-layer readiness for corrected Top 8 ───────────────────────────
readiness = []
for r in scored[:8]:
    brand, model = r['brand'], r['model']
    pages = find_page(brand, model)
    page_info = []
    for p in pages:
        t = p.read_text(encoding='utf-8', errors='ignore')
        page_info.append({
            'path': str(p.relative_to(BASE)),
            'bytes': p.stat().st_size,
            'nodes': count_nodes(t),
            'hp_fields': hp_fields(t),
        })
    # generator probe
    reads.clear()
    Path.read_text = traced
    try:
        res = sg.read_series_page(brand.lower(), model)
    except Exception as e:
        res = {'error': str(e)}
    finally:
        Path.read_text = _orig_read
    gen_nodes = len(res.get('nodes', []) or []) if isinstance(res, dict) else 0
    gen_file = None
    for rr in reads:
        if 'wiki/series' in rr:
            gen_file = rr.replace(str(BASE) + '/', '')
            break
    readiness.append({
        'brand': brand, 'model': model,
        'rglob_pages': page_info,
        'generator_file_read': gen_file,
        'generator_nodes': gen_nodes,
        'generator_production': (res.get('production') if isinstance(res, dict) else None),
        'generator_engine': (res.get('engine') if isinstance(res, dict) else None),
    })
out['corrected_top8_readiness'] = readiness

# ── 11. brand_exists probe (does --brand ingestion actually run?) ───────────
try:
    import auto_wiki_ingestion as awi
    be = {}
    for b in ['Lamborghini','Ferrari','Porsche','McLaren','BMW','Mercedes','Dodge','Rivian','Ford']:
        try:
            be[b] = bool(awi.brand_exists(b))
        except Exception as e:
            be[b] = f'ERR {e}'
    out['brand_exists'] = be
except Exception as e:
    out['brand_exists_error'] = f'{type(e).__name__}: {e}'

# ── 12. generations layer census ────────────────────────────────────────────
GEN = BASE / 'wiki/generations'
gens = list(GEN.rglob('*.md')) if GEN.exists() else []
gen_nodes = 0
for p in gens:
    t = p.read_text(encoding='utf-8', errors='ignore')
    if count_nodes(t):
        gen_nodes += 1
out['wiki_generations_total_md'] = len(gens)
out['wiki_generations_with_nodes'] = gen_nodes
out['wiki_generations_brand_folders'] = sorted([p.name for p in GEN.iterdir() if p.is_dir()]) if GEN.exists() else []

print(json.dumps(out, indent=2, ensure_ascii=False))
