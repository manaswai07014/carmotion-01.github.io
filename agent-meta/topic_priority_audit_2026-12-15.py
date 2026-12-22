#!/usr/bin/env python3
"""Topic Priority V2 — read-only audit for 2026-12-15.

Does NOT modify production code, does NOT write trend history, does NOT send Telegram.
Mirrors the delivery doctrine from references/topic-priority-ranking-defects-2026-11-20.md:
  1. RSS v3 read-only trend probe (because today's trend-report came from the
     pytrends branch -> velocity/src are placeholders)
  2. strict model-level news match (word boundary + distinctive token + brand)
  3. LIVE competitor table (sum both channels), competitor-cache.json fallback
  4. rglob wiki page lookup + node count + generator reachability
  5. YouTube API probe with explicit HTTP 429 detection
  6. brand_exists() probe so we never recommend a no-op --brand ingestion
"""
import json, re, sys, asyncio, ssl, urllib.parse, urllib.request
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
AGENT = BASE / 'agent-meta'

out = {}

import topic_priority_v2 as tpv

out['production_trends_seen'] = tpv.load_trend_report()
out['production_competitor_gaps'] = tpv.load_competitor_gaps()
out['production_wiki_coverage_count'] = len(tpv.get_wiki_coverage())
out['production_recent_topics'] = tpv.get_recent_topics()
out['phantom_recent_path_exists'] = (BASE / 'exports/competitor/latest-report.md').exists()

news_items = tpv.load_daily_news()
out['production_news_items_count'] = len(news_items)
out['news_titles'] = [{'n': i + 1, 'title': t} for i, t in enumerate(news_items)]

# ── 1. LIVE competitor table (sum both channels) ────────────────────────────
comp = (AGENT / 'competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
live_brand = {}
for line in comp.split('\n'):
    m = re.match(r'^\|\s*([A-Za-z][A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        live_brand[m.group(1).strip().lower()] = int(m.group(2)) + int(m.group(3))
out['live_competitor_totals'] = live_brand

# ── 2. competitor-cache.json fallback (title scan) ─────────────────────────
cache_path = AGENT / 'competitor-cache.json'
cache_brand = {}
cache_total = 0
cache_viewcount_zero = True
if cache_path.exists():
    data = json.loads(cache_path.read_text(encoding='utf-8'))
    out['cache_timestamp'] = data.get('timestamp')
    titles = []
    for ch in ('kiz', 'moto'):
        blk = data.get(ch) or {}
        for v in (blk.get('videos') or []):
            t = (v.get('title') or '')
            if t:
                titles.append(t)
            if (v.get('viewCount') or 0) != 0:
                cache_viewcount_zero = False
    brand_pats = ['Ferrari', 'Lamborghini', 'Porsche', 'McLaren', 'Bugatti', 'BMW', 'Mercedes',
                  'Audi', 'Nissan', 'Toyota', 'Honda', 'Ford', 'Maserati', 'Bentley', 'Rolls-Royce',
                  'Aston Martin', 'Koenigsegg', 'Tesla', 'Range Rover', 'KTM', 'Dodge', 'Chevrolet',
                  'Jeep', 'Volvo', 'Scania', 'Land Rover', 'GMC', 'Hummer']
    for b in brand_pats:
        n = sum(1 for t in titles if re.search(r'(?<![A-Za-z])' + re.escape(b) + r'(?![A-Za-z])', t, re.I))
        if n:
            cache_brand[b.lower()] = n
    cache_total = len(titles)
out['cache_brand_counts'] = cache_brand
out['cache_total_shorts'] = cache_total
out['cache_all_viewcounts_zero'] = cache_viewcount_zero

# ── 3. Strict model-level news match ──────────────────────────────────────
GENERIC = {'model', 'models', 'series', 'car', 'cars', 'the', 'and', 'gt', 'amg', 'r', 's',
           'one', 'ev', 'gr', 'rs', 'super', 'type', 'works', 'performance', 'sport', 'twin',
           'turbo', 'rear', 'front'}


def strict_hit(brand, model, text):
    t = text.lower()
    bl = brand.lower()
    ml = model.lower()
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


cands = [(b, m) for b, ms in tpv.BRAND_SERIES.items() for m in ms]
strict_news = {}
for brand, model in cands:
    hits = [it for it in news_items if strict_hit(brand, model, it)]
    if hits:
        strict_news[f'{brand}|{model}'] = hits
out['strict_model_news_hits'] = strict_news
out['candidate_pool_size'] = len(cands)

# ── 4. Wiki three-layer readiness ─────────────────────────────────────────
import script_generator as sg

NODE_RE = re.compile(r'(?:Node\s+\d+\s*:|#\d+\s*:)', re.M)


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


def find_pages(brand, model):
    bl = brand.lower().replace(' ', '-')
    ml = model.lower()
    toks = [w for w in re.split(r'[^a-z0-9]+', ml) if w and w not in GENERIC]
    hits = []
    for p in all_series:
        rel = str(p.relative_to(SERIES)).lower()
        if not (rel.startswith(bl + '/') or rel.startswith(bl.replace('-', '_') + '/')):
            continue
        if not toks:
            continue
        if any(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', rel) for t in toks):
            hits.append(p)
    return hits


# ── 5. generator probe (trace reads) ──────────────────────────────────────
reads = []
_orig_read = Path.read_text


def traced(self, *a, **k):
    try:
        reads.append(str(self))
    except Exception:
        pass
    return _orig_read(self, *a, **k)


def gen_probe(brand, model):
    reads.clear()
    Path.read_text = traced
    try:
        res = sg.read_series_page(brand.lower(), model)
    except Exception as e:
        res = {'error': f'{type(e).__name__}: {e}'}
    finally:
        Path.read_text = _orig_read
    gen_file = None
    for rr in reads:
        if 'wiki/series' in rr:
            gen_file = rr.replace(str(BASE) + '/', '')
            break
    return {
        'file_read': gen_file,
        'nodes': len(res.get('nodes', []) or []) if isinstance(res, dict) else 0,
        'production': res.get('production') if isinstance(res, dict) else None,
        'engine': res.get('engine') if isinstance(res, dict) else None,
        'hp_source': res.get('hp_source') if isinstance(res, dict) else None,
        'error': res.get('error') if isinstance(res, dict) else None,
    }


# ── 6. recency scope (real report Early Warning) ──────────────────────────
recent_scope = []
for line in comp.split('\n'):
    m = re.match(r'\s*•\s*(.+?)\s*\((\d{4}-\d{2}-\d{2})\)', line)
    if m:
        recent_scope.append((m.group(1), m.group(2)))
out['early_warning_recent_uploads'] = recent_scope

# ── 7. RSS v3 read-only probe (never save_today_to_history) ───────────────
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
            'weighted_count': round(r.get('weighted_count', 0), 1),
            'recent_articles': r.get('recent_articles', 0),
        }
    out['rss_v3_source'] = rss_source
    out['rss_v3_history_entries'] = {k: len(v) for k, v in history.items()}
except Exception as e:
    out['rss_v3_error'] = f'{type(e).__name__}: {e}'
out['rss_v3'] = rss

# ── 8. YouTube API probe (explicit 429 detection) ─────────────────────────
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
api_key = ''
for line in (BASE / '.env').read_text().splitlines():
    if line.startswith('GOOGLE_API_KEY='):
        api_key = line.split('=', 1)[1].strip()
        break


def yt_probe(q):
    if not api_key:
        return {'query': q, 'status': 'no-key'}
    url = ('https://www.googleapis.com/youtube/v3/search?part=snippet&q='
           + urllib.parse.quote(q) + '&type=video&order=viewCount&maxResults=3&key=' + api_key)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
            code = r.status
            data = json.loads(r.read())
        return {'query': q, 'status': code, 'total': data.get('pageInfo', {}).get('totalResults')}
    except urllib.error.HTTPError as e:
        return {'query': q, 'status': e.code, 'total': None, 'error': str(e)[:120]}
    except Exception as e:
        return {'query': q, 'status': 'ERR', 'total': None, 'error': f'{type(e).__name__}: {e}'[:120]}


YT_QUERIES = []
for brand, model in cands:
    YT_QUERIES.append(f'{brand} {model} evolution')
yt_results = [yt_probe(q) for q in YT_QUERIES]
out['yt_probe_count'] = len(yt_results)
out['yt_429_count'] = sum(1 for r in yt_results if r.get('status') == 429)
out['yt_non200'] = [r for r in yt_results if r.get('status') != 200][:20]
yt_map = {r['query']: r for r in yt_results}
out['yt_map'] = yt_map

# ── 9. Recompute corrected ranking ───────────────────────────────────────
def trend_for(brand, model):
    ml = norm(model)
    bl = norm(brand)
    for kw, d in rss.items():
        if norm(kw) == ml:
            return d['score'], f"RSSv3 model '{kw}'"
    for kw, d in rss.items():
        nk = norm(kw)
        if not nk.startswith(bl + ' '):
            continue
        rem = nk[len(bl) + 1:]
        if rem in FAMILY_TOKENS:
            return d['score'], f"RSSv3 brand-family '{kw}'"
    for kw, d in rss.items():
        if norm(kw) == bl:
            return d['score'], f"RSSv3 brand '{kw}'"
    for kw, v in out['production_trends_seen'].items():
        if norm(kw) == bl:
            return v, f"pytrends brand '{kw}'"
    return 0, 'none'


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


FAMILY_TOKENS = {'amg', 'gt', 'rs', 'r', 'gr', 'sport', 'works', 'performance', 'series', 'models'}


def blue_for(brand):
    bl = norm(brand)
    if bl in live_brand:
        n, src = live_brand[bl], 'LIVE'
    elif bl in cache_brand:
        n, src = cache_brand[bl], 'cache'
    else:
        return None, 'UNKNOWN'
    if n <= 2:
        return 20, src
    if n <= 5:
        return 15, src
    if n <= 15:
        return 10, src
    return 3, src


def recency_for(brand, model):
    bl = norm(brand)
    ml = norm(model)
    for title, date in recent_scope:
        tl = title.lower()
        if re.search(r'(?<![a-z0-9])' + re.escape(bl) + r'(?![a-z0-9])', tl):
            return -10, title
        if len(ml) > 3 and re.search(r'(?<![a-z0-9])' + re.escape(ml) + r'(?![a-z0-9])', tl):
            return -10, title
    return 0, None


scored = []
for brand, model in cands:
    tv, tsrc = trend_for(brand, model)
    q = f'{brand} {model} evolution'
    yr = yt_map.get(q, {})
    yt_total = yr.get('total')
    if not yt_total:
        yt_total = 0
    news_hits = strict_news.get(f'{brand}|{model}', [])
    news_pts = min(len(news_hits) * 7, 20)
    bo, bosrc = blue_for(brand)
    rec, rec_title = recency_for(brand, model)
    total = min(tv * 0.35, 35) + min(yt_total * 0.02, 25) + news_pts + (bo if bo is not None else 10) + rec
    scored.append({
        'brand': brand, 'model': model, 'total': round(total, 1),
        'trend_raw': tv, 'trend_pts': round(min(tv * 0.35, 35), 1), 'trend_src': tsrc,
        'yt_total': yt_total, 'yt_status': yr.get('status'),
        'news_count': len(news_hits), 'news_pts': news_pts,
        'blue_total': bo, 'blue_src': bosrc,
        'recency': rec, 'rec_title': rec_title,
    })
scored.sort(key=lambda x: (-x['total'], -x['news_count'], -x['trend_raw'], x['brand'], x['model']))
out['corrected_top12'] = scored[:12]
out['corrected_top8'] = scored[:8]

# ── 10. three-layer readiness for corrected Top 8 ─────────────────────────
readiness = []
for r in scored[:8]:
    brand, model = r['brand'], r['model']
    pages = []
    for p in find_pages(brand, model):
        t = p.read_text(encoding='utf-8', errors='ignore')
        pages.append({
            'path': str(p.relative_to(BASE)),
            'bytes': p.stat().st_size,
            'nodes': count_nodes(t),
            'hp_fields': hp_fields(t),
            'generator_flat': p.parent.parent == SERIES,
        })
    readiness.append({
        'brand': brand, 'model': model,
        'rglob_pages': pages,
        'generator': gen_probe(brand, model),
    })
out['corrected_top8_readiness'] = readiness

# generator pool-wide readiness (flat + nested reach)
pool_ready = []
for brand, model in cands:
    g = gen_probe(brand, model)
    if g['nodes']:
        pool_ready.append({'brand': brand, 'model': model, **g})
out['generator_ready_pool'] = pool_ready
out['generator_ready_pool_size'] = len(pool_ready)

# ── 11. brand_exists probe ────────────────────────────────────────────────
try:
    import auto_wiki_ingestion as awi
    be = {}
    for b in ['Lamborghini', 'Ferrari', 'Porsche', 'McLaren', 'BMW', 'Mercedes', 'Dodge',
              'Rivian', 'Ford', 'Toyota', 'Honda', 'Nissan', 'Audi', 'Tesla', 'Maserati',
              'Bentley', 'Aston Martin']:
        try:
            be[b] = bool(awi.brand_exists(b))
        except Exception as e:
            be[b] = f'ERR {e}'
    out['brand_exists'] = be
except Exception as e:
    out['brand_exists_error'] = f'{type(e).__name__}: {e}'

# ── 12. generations layer census ─────────────────────────────────────────
GEN = BASE / 'wiki/generations'
gens = list(GEN.rglob('*.md')) if GEN.exists() else []
gen_node_files = []
for p in gens:
    t = p.read_text(encoding='utf-8', errors='ignore')
    if count_nodes(t):
        gen_node_files.append(str(p.relative_to(GEN)))
out['wiki_generations_total_md'] = len(gens)
out['wiki_generations_with_nodes'] = len(gen_node_files)
out['wiki_generations_node_files'] = gen_node_files
out['wiki_generations_brand_folders'] = sorted([p.name for p in GEN.iterdir() if p.is_dir()]) if GEN.exists() else []

# ── 13. structural invisibility: brands/models in today's brief but not in BRAND_SERIES
brief_text = ' '.join(news_items).lower()
known = set()
for b, ms in tpv.BRAND_SERIES.items():
    known.add(b.lower())
invisible = []
for kw in ['mercedes-amg c53', 'rivian r2', 'rivian', 'lucid gravity', 'lucid', 'cupra leon',
           'cupra', 'mazda cx-50', 'maserati tridente', 'gmc sierra', 'subaru trailseeker',
           'mitsubishi i-miev', 'honda cr-v', 'ford bronco sport', 'chevrolet blazer ev']:
    if kw in brief_text:
        brand_word = kw.split()[0]
        if brand_word not in known:
            invisible.append(kw)
out['structurally_invisible_from_brief'] = sorted(set(invisible))

# ── 14. military/utility theme scan from competitor cache ────────────────
theme_terms = ['military', 'tank', 'armored', 'armour', 'truck', 'motorcycle', 'jeep', 'hummer',
               'land rover', 'gmc', 'scania', 'volvo truck', 'iveco', 'mack']
theme = {}
if cache_path.exists():
    data = json.loads(cache_path.read_text(encoding='utf-8'))
    for ch in ('kiz', 'moto'):
        blk = data.get(ch) or {}
        for v in (blk.get('videos') or []):
            t = (v.get('title') or '').lower()
            for term in theme_terms:
                if term in t:
                    theme.setdefault(term, []).append(t)
out['theme_counts'] = {k: len(v) for k, v in sorted(theme.items(), key=lambda kv: -len(kv[1]))}
out['theme_samples'] = {k: v[:4] for k, v in sorted(theme.items(), key=lambda kv: -len(kv[1]))[:8]}
out['wiki_military_brand_folders_present'] = sorted(
    p.name for p in SERIES.iterdir() if p.is_dir() and p.name in
    ['ford', 'dodge', 'hummer', 'jeep', 'land-rover', 'land_rover', 'gmc', 'scania',
     'volvo', 'iveco', 'mack', 'chevrolet', 'mercedes-amg', 'subaru', 'nissan'])

(AGENT / 'topic_priority_audit_2026-12-15.json').write_text(
    json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')

print('=== RSS v3 (read-only) ===')
for k, v in sorted(rss.items(), key=lambda kv: -kv[1]['score']):
    print(f"  {k:<20} score={v['score']:>3} vel={v['velocity']:.2f}x src={v['sources']:>3} wc={v['weighted_count']}")
print('\n=== YT probe ===')
print('  queries=', out['yt_probe_count'], '429=', out['yt_429_count'], 'non200=', len(out['yt_non200']))
for r in out['yt_non200'][:5]:
    print('   ', r)
print('\n=== CORRECTED TOP 12 ===')
for i, r in enumerate(scored[:12], 1):
    print(f"{i:>2}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_raw']}({r['trend_src']}) | "
          f"news={r['news_count']}({r['news_pts']}) | blue={r['blue_total']}({r['blue_src']}) | rec={r['recency']} | "
          f"yt={r['yt_total']}({r['yt_status']})")
print('\n=== NEWS HIT DETAIL (top 12) ===')
for r in scored[:12]:
    for h in strict_news.get(f"{r['brand']}|{r['model']}", []):
        print(f"  {r['brand']} {r['model']} <- {h[:110]}")
print('\n=== READINESS (top 8) ===')
for rr in readiness:
    pg = '; '.join(f"{p['path']} {p['bytes']}B nodes={p['nodes']} hp={p['hp_fields']} flat={p['generator_flat']}"
                    for p in rr['rglob_pages']) or 'NO PAGE'
    g = rr['generator']
    print(f"  {rr['brand']} {rr['model']}: pages[{pg}] gen_file={g['file_read']} gen_nodes={g['nodes']} "
          f"prod={g['production']} eng={g['engine']}")
print('\n=== GENERATOR READY POOL ===', out['generator_ready_pool_size'])
for g in pool_ready[:20]:
    print(f"  {g['brand']} {g['model']} nodes={g['nodes']} file={g['file_read']} prod={g['production']}")
print('\n=== brand_exists ===', out.get('brand_exists'))
print('\n=== generations census ===', out['wiki_generations_total_md'], 'md /',
      out['wiki_generations_with_nodes'], 'with nodes')
print('\n=== theme counts ===', out['theme_counts'])
print('\n=== invisible ===', out['structurally_invisible_from_brief'])
