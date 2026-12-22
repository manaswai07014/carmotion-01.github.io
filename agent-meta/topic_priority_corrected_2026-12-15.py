#!/usr/bin/env python3
"""Topic Priority V2 — corrected ranking v2 for 2026-12-15.

Fixes vs the first audit pass:
  * trend model-keyword matching: RSS keyword 'BMW M3' must map to model 'M3'
    (brand+model remainder match), not be dropped as a family token.
  * YouTube 429 handling: recover totals from the script's own reports
    (exports/topic-priority/priority-*.md) instead of treating 429 as 0.
Read-only. No production code changes. No trend history writes.
"""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
AGENT = BASE / 'agent-meta'
audit = json.loads((AGENT / 'topic_priority_audit_2026-12-15.json').read_text(encoding='utf-8'))

rss = audit['rss_v3']
live_brand = audit['live_competitor_totals']
cache_brand = audit['cache_brand_counts']
strict_news = audit['strict_model_news_hits']
readiness = {(r['brand'], r['model']): r for r in audit['corrected_top8_readiness']}
prod_trends = audit['production_trends_seen']
recent_scope = audit['early_warning_recent_uploads']
yt_map = audit['yt_map']

import sys
sys.path.insert(0, str(BASE / 'scripts'))
import topic_priority_v2 as tpv

BRAND_SERIES = tpv.BRAND_SERIES
cands = [(b, m) for b, ms in BRAND_SERIES.items() for m in ms]

GENERIC = {'model', 'models', 'series', 'car', 'cars', 'the', 'and', 'gt', 'amg', 'r', 's',
           'one', 'ev', 'gr', 'rs', 'super', 'type', 'works', 'performance', 'sport', 'twin',
           'turbo', 'rear', 'front'}


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


FAMILY_TOKENS = {'amg', 'gt', 'rs', 'r', 'gr', 'sport', 'works', 'performance', 'series', 'models'}

# ── recover YouTube totals from prior script reports (429 fallback) ─────────
recovered = {}
for rep in sorted((BASE / 'exports/topic-priority').glob('priority-2026-1*.md'))[-4:]:
    txt = rep.read_text(encoding='utf-8', errors='replace')
    blocks = re.split(r'^###\s+\S+\s+', txt, flags=re.M)[1:]
    for blk in blocks:
        head = blk.split('\n', 1)[0].strip()
        m = re.search(r'\*\*YT Search:\*\*\s*([\d,]+)\s*results', blk)
        if m:
            key = norm(head)
            val = int(m.group(1).replace(',', ''))
            recovered[key] = max(recovered.get(key, 0), val)

print('recovered YT entries:', len(recovered))

# ── trend mapping (model-aware) ───────────────────────────────────────────
def trend_for(brand, model):
    ml = norm(model)
    bl = norm(brand)
    model_tokens = set(ml.split())
    # 1. exact model keyword
    for kw, d in rss.items():
        if norm(kw) == ml:
            return d['score'], f"RSSv3 model '{kw}'", 'model'
    # 2. brand+model keyword ('BMW M3' -> model M3)
    for kw, d in rss.items():
        nk = norm(kw)
        if not nk.startswith(bl + ' '):
            continue
        rem = nk[len(bl) + 1:]
        rem_tokens = set(rem.split())
        if rem == ml:
            return d['score'], f"RSSv3 brand+model '{kw}'", 'model'
        if rem_tokens and rem_tokens <= model_tokens and rem_tokens - {'model', 'models'}:
            return d['score'], f"RSSv3 brand+model '{kw}'", 'model'
        if rem in FAMILY_TOKENS:
            return d['score'], f"RSSv3 brand-family '{kw}'", 'family'
    # 3. brand keyword
    for kw, d in rss.items():
        if norm(kw) == bl:
            return d['score'], f"RSSv3 brand '{kw}'", 'brand'
    # 4. pytrends fallback (brand)
    for kw, v in prod_trends.items():
        if norm(kw) == bl:
            return v, f"pytrends brand '{kw}'", 'brand'
    return 0, 'none', 'none'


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


def yt_for(brand, model):
    q = f'{brand} {model} evolution'
    live = yt_map.get(q, {})
    st = live.get('status')
    total = live.get('total')
    if st == 200 and total:
        return total, 'live-200', 25 if total >= 1250 else round(total * 0.02, 1)
    rec = recovered.get(norm(f'{brand} {model}'), 0)
    if rec:
        return rec, 'recovered-report', 25 if rec >= 1250 else round(rec * 0.02, 1)
    return 0, f'{st or "unknown"}-unrecovered', 25  # unknown -> assume saturated, flagged


rows = []
for brand, model in cands:
    tv, tsrc, tkind = trend_for(brand, model)
    yt_total, yt_src, yt_pts = yt_for(brand, model)
    hits = strict_news.get(f'{brand}|{model}', [])
    news_pts = min(len(hits) * 7, 20)
    bo, bosrc = blue_for(brand)
    bo_pts = bo if bo is not None else 10
    rec, rec_title = recency_for(brand, model)
    total = round(min(tv * 0.35, 35) + yt_pts + news_pts + bo_pts + rec, 1)
    rows.append({
        'brand': brand, 'model': model, 'total': total,
        'trend_raw': tv, 'trend_pts': round(min(tv * 0.35, 35), 1), 'trend_src': tsrc, 'trend_kind': tkind,
        'yt_total': yt_total, 'yt_src': yt_src, 'yt_pts': yt_pts,
        'news_count': len(hits), 'news_pts': news_pts,
        'blue_total': bo, 'blue_src': bosrc, 'blue_pts': bo_pts,
        'recency': rec, 'rec_title': rec_title,
    })

# tie-break: trend raw desc, then news desc, then blue asc (bluer first), then name
rows.sort(key=lambda x: (-x['total'], -x['trend_raw'], -x['news_count'], x['blue_pts'], x['brand'], x['model']))

out = {'rows': rows[:20], 'recovered_yt_count': len(recovered)}
(AGENT / 'topic_priority_corrected_2026-12-15.json').write_text(
    json.dumps(out, indent=1, ensure_ascii=False), encoding='utf-8')

print('\n=== CORRECTED TOP 15 (model-aware trend + strict news + LIVE/cache blue) ===')
for i, r in enumerate(rows[:15], 1):
    print(f"{i:>2}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_raw']}({r['trend_src']}) "
          f"[{r['trend_pts']}] | news={r['news_count']}({r['news_pts']}) | blue={r['blue_total']}({r['blue_src']},{r['blue_pts']}) "
          f"| rec={r['recency']} | yt={r['yt_total']}({r['yt_src']},{r['yt_pts']})")

print('\n=== JUST OUTSIDE (16-24) ===')
for i, r in enumerate(rows[15:24], 16):
    print(f"{i:>2}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_raw']}({r['trend_src']}) "
          f"| news={r['news_count']} | blue={r['blue_total']}({r['blue_src']}) | yt={r['yt_src']}")

print('\n=== STRICT NEWS HITS (all) ===')
for k, v in strict_news.items():
    for it in v:
        print(f'  {k} <- {it[:120]}')

print('\n=== TOP-8 readiness from audit ===')
for r in rows[:8]:
    key = (r['brand'], r['model'])
    rr = readiness.get(key)
    if rr:
        pg = '; '.join(f"{p['path']} {p['bytes']}B nodes={p['nodes']} hp={p['hp_fields']} flat={p['generator_flat']}"
                        for p in rr['rglob_pages']) or 'NO PAGE'
        g = rr['generator']
        print(f"  {r['brand']} {r['model']}: pages[{pg}] gen_file={g['file_read']} gen_nodes={g['nodes']} prod={g['production']}")
    else:
        print(f"  {r['brand']} {r['model']}: (readiness not probed in pass 1)")

print('\n=== generator-ready pool ===', audit['generator_ready_pool_size'])
for g in audit['generator_ready_pool']:
    print(f"  {g['brand']} {g['model']} nodes={g['nodes']} file={g['file_read']} prod={g['production']}")
