#!/usr/bin/env python3
"""Audit pass 2: candidate-pool dedup collapse + corrected full-pool ranking.

New defect (pass 2): expand_candidates() dedup key is (brand, model.lower().split()[0]),
so all multi-word models sharing the first token collapse into ONE candidate:
  Tesla  'Model S' / 'Model 3' / 'Model X' / 'Model Y' -> key ('tesla','model')
  Mercedes 'AMG GT' / 'AMG A45' -> key ('mercedes','amg')
This silently removes Tesla Model 3 (RSS v3 #3 today, score 33) from the pool.

Pass 2 recomputes the corrected ranking over the UNION of:
  - production's 41 candidates
  - every BRAND_SERIES model for every brand named by an RSS v3 / pytrends keyword
  - every model with a strict model-level news hit in today's brief
Production code is NOT modified.
"""
import json, re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import topic_priority_v2 as tp  # noqa: E402

AUD = json.loads((BASE / 'agent-meta' / 'topic-priority-audit-2026-12-05.json').read_text(encoding='utf-8'))
rss = AUD['rss_v3']
live = AUD['live_gaps']
cache = AUD['cache_gaps']
news = tp.load_daily_news()
ytp = AUD['yt_probe']
rec_yt = {}

for f in sorted((BASE / 'exports' / 'topic-priority').glob('priority-*.md')):
    brand = model = None
    for line in f.read_text(encoding='utf-8').split('\n'):
        hm = re.match(r'^###\s+\S+\s+(.+)$', line)
        if hm:
            nm = hm.group(1).strip()
            brand, model = (nm.rsplit(' ', 1) if ' ' in nm else (None, None))
        ym = re.search(r'\*\*YT Search:\*\*\s*([\d,]+) results', line)
        if ym and brand and model:
            rec_yt[(brand.lower(), model.lower())] = int(ym.group(1).replace(',', ''))

# ── defect: dedup collapse ───────────────────────────────────────────
collapse = {}
for b, models in tp.BRAND_SERIES.items():
    seen = {}
    for m in models:
        key = m.lower().split()[0]
        seen.setdefault(key, []).append(m)
    for key, ms in seen.items():
        if len(ms) > 1:
            collapse[f'{b}:{key}'] = ms

# ── expanded pool ────────────────────────────────────────────────────
prod_cands = tp.expand_candidates(tp.load_trend_report())
prod_set = {(b, m) for b, m, _ in prod_cands}

pool = set(prod_set)
# every brand named by a trend keyword -> all its models
kw_brand_models = {}
for kw, sc in rss.items():
    kw_l = kw.lower()
    for bkey in tp.BRAND_SERIES:
        if bkey.lower() in kw_l or kw_l in bkey.lower():
            for m in tp.BRAND_SERIES[bkey]:
                pool.add((bkey, m))
            kw_brand_models.setdefault(bkey, []).append(kw)
            break
# models with strict model-level news hits
def strict(model):
    toks = [t for t in re.split(r'[\s\-]+', model.lower()) if t]
    out = []
    for item in news:
        low = item.lower()
        if all(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', low) for t in toks):
            out.append(item)
    return out

added = sorted(pool - prod_set)

# ── corrected scoring over expanded pool ─────────────────────────────
def bo_pts(gap):
    if gap is None:
        return 20, 'unknown-gap'
    if gap <= 2:
        return 20, 'super-blue-ocean'
    if gap <= 5:
        return 15, 'blue-ocean'
    if gap <= 15:
        return 10, 'crowded'
    return 3, 'saturated'


def brand_of(kw):
    kw_l = kw.lower()
    for bkey in tp.BRAND_SERIES:
        if bkey.lower() in kw_l or kw_l in bkey.lower():
            return bkey
    return None


def model_of(kw, brand):
    if not brand:
        return None
    kw_l = kw.lower()
    best = None
    for m in tp.BRAND_SERIES[brand]:
        if m.lower() in kw_l and (best is None or len(m) > len(best)):
            best = m
    return best


brand_kw, model_kw = {}, {}
for kw, sc in rss.items():
    b = brand_of(kw)
    if not b:
        continue
    m = model_of(kw, b)
    if m:
        model_kw[(b, m)] = max(model_kw.get((b, m), 0), sc)
    else:
        brand_kw[b] = max(brand_kw.get(b, 0), sc)
model_kw[('Nissan', 'GT-R R35')] = max(model_kw.get(('Nissan', 'GT-R R35'), 0), rss.get('GTR R35', 0))
brand_kw['Nissan'] = max(brand_kw.get('Nissan', 0), rss.get('Nissan GT-R', 0))
model_kw[('Toyota', 'Supra')] = max(model_kw.get(('Toyota', 'Supra'), 0), rss.get('Toyota Supra', 0))
model_kw[('Toyota', 'GR Supra')] = max(model_kw.get(('Toyota', 'GR Supra'), 0), rss.get('GR Supra', 0))
model_kw[('Honda', 'NSX')] = max(model_kw.get(('Honda', 'NSX'), 0), rss.get('Honda NSX', 0))
model_kw[('Mercedes', 'AMG GT')] = max(model_kw.get(('Mercedes', 'AMG GT'), 0), rss.get('Mercedes AMG', 0))

scored = []
for brand, model in sorted(pool):
    bt = brand_kw.get(brand, 0)
    mt = model_kw.get((brand, model), 0)
    trend = max(bt, mt)
    src = 'model-keyword' if mt >= bt and mt else ('brand-keyword' if bt else 'no-trend-keyword')
    if trend == 0:
        trend = 10
        src = 'production-default-10'
    trend_pts = min(trend * 0.35, 35)
    key = f'{brand} {model}'
    pv = ytp.get(key, {})
    yt = pv.get('total')
    yt_src = 'live-probe'
    if not yt:
        yt = rec_yt.get((brand.lower(), model.lower()), 0)
        yt_src = 'recovered-archive' if yt else 'unknown'
    yt_pts = min(yt * 0.02, 25) if yt else 0
    hits = strict(model)
    news_pts = min(len(hits) * 7, 20)
    gap = live.get(brand.lower())
    gap_src = 'LIVE'
    if gap is None:
        gap = cache.get(brand.lower())
        gap_src = 'cache'
    bop, bolab = bo_pts(gap)
    scored.append({
        'brand': brand, 'model': model,
        'total': round(trend_pts + yt_pts + news_pts + bop, 1),
        'trend': trend, 'trend_src': src, 'trend_pts': round(trend_pts, 1),
        'yt': yt, 'yt_src': yt_src, 'yt_pts': yt_pts,
        'news_hits': len(hits), 'news_titles': hits, 'news_pts': news_pts,
        'gap': gap, 'gap_src': gap_src, 'blue_ocean': bop, 'bo_label': bolab,
        'in_prod_pool': (brand, model) in prod_set,
    })

scored.sort(key=lambda x: (-x['total'], -x['trend'], x['brand'], x['model']))
top = scored[:14]

OUT = {
    'dedup_collapse': collapse,
    'prod_pool_size': len(prod_set),
    'expanded_pool_size': len(pool),
    'added_by_expansion': [f'{b} {m}' for b, m in added],
    'kw_brand_models': kw_brand_models,
    'corrected_top14': top,
    'just_outside': [{'brand': s['brand'], 'model': s['model'], 'total': s['total']}
                     for s in scored[14:26]],
}
outp = BASE / 'agent-meta' / 'topic-priority-audit2-2026-12-05.json'
outp.write_text(json.dumps(OUT, indent=2, ensure_ascii=False), encoding='utf-8')
print('WROTE', outp)
print('=== dedup collapse groups ===')
for k, v in collapse.items():
    print(' ', k, '->', v)
print('pool', len(prod_set), '->', len(pool), '| added', len(added))
print('=== corrected top14 (expanded pool) ===')
for r in top:
    print(f"{r['total']:>5}  {r['brand']} {r['model']}  | trend {r['trend']} ({r['trend_src']}) | "
          f"yt {r['yt']} ({r['yt_src']}) | news {r['news_hits']} | gap {r['gap']} ({r['gap_src']}) "
          f"BO {r['blue_ocean']} | inprod={r['in_prod_pool']}")
    if r['news_titles']:
        for t in r['news_titles']:
            print('        NEWS:', t[:110])
print('=== just outside ===')
for j in OUT['just_outside']:
    print(' ', j)
