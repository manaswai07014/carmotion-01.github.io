#!/usr/bin/env python3
"""Topic Priority V2 — CORRECTED ranking v2 (2026-12-09).
Fixes the v1 audit's own token defects:
  - single-char model tokens dropped ('Model S' -> token 's' matched every headline)
  - model-specific trend keywords no longer propagate to sibling models
    ('Tesla Model 3' must not boost 'Model S')
  - brand-level keywords still propagate (Ferrari/Lamborghini brand heat)
Read-only. Production code NOT modified.
"""
import re, sys, json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

TREND_TXT = (BASE / 'agent-meta' / 'trend-report.md').read_text()
BRIEF_TXT = (BASE / 'agent-meta' / 'daily-brief.md').read_text()
COMP_TXT = (BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md').read_text()
CACHE = BASE / 'agent-meta' / 'competitor-cache.json'

# ---------------- trend tables ----------------
def parse_all_kw(header):
    out = {}; on = False
    for line in TREND_TXT.splitlines():
        if line.startswith(header): on = True; continue
        if on:
            if line.startswith('## '): break
            m = re.match(r'-\s+(.+?):\s+(\d+)\s', line)
            if m: out[m.group(1).strip()] = int(m.group(2))
    return out

rss_v3 = parse_all_kw('## RSS v3 — All Keywords')
pyr = parse_all_kw('## All Keywords')

# ---------------- pool ----------------
tsrc = (BASE / 'scripts' / 'topic_priority_v2.py').read_text()
m = re.search(r'BRAND_SERIES\s*=\s*\{', tsrc)
i = m.end() - 1; depth = 0
for j in range(i, len(tsrc)):
    if tsrc[j] == '{': depth += 1
    elif tsrc[j] == '}':
        depth -= 1
        if depth == 0: break
bs = tsrc[i:j+1]
pool = []
BRANDS = {}
for mb in re.finditer(r"'([^']+)'\s*:\s*\[(.*?)\]", bs, re.S):
    brand = mb.group(1)
    models = re.findall(r"'([^']+)'", mb.group(2))
    BRANDS[brand] = models
    for mdl in models: pool.append((brand, mdl))

GENERIC = {'amg', 'gt', 'model', 'series', 'racing', 'one', 'superfast',
           'italia', 'evo', 'r', 'gt', 'type', 'spyder', 'supra'}
BRAND_TOKEN = {}
for b in BRANDS:
    for t in re.split(r'[\s\-]+', b.lower()):
        if t: BRAND_TOKEN.setdefault(b, set()).add(t)

def kw_model_tokens(kw, brand):
    toks = set(t for t in re.split(r'[\s\-]+', kw.lower()) if t)
    bt = BRAND_TOKEN.get(brand, set())
    return toks - bt - GENERIC

def trend_for(brand, model, table):
    bl = brand.lower()
    ml = model.lower()
    mtoks = set(t for t in re.split(r'[\s\-]+', ml) if t)
    best = (0, None)
    for kw, v in table.items():
        kl = kw.lower()
        ktoks = set(t for t in re.split(r'[\s\-]+', kl) if t)
        if not (bl in kl or kl in bl):
            # keyword of another brand -> skip unless it names this model
            if not (ktoks & mtoks): continue
        mspec = ktoks - BRAND_TOKEN.get(brand, set()) - GENERIC
        if not mspec:
            # brand-level keyword -> applies to every model of the brand
            cand = (v, kw)
        else:
            distinctive = {t for t in mspec if len(t) >= 3}
            if distinctive and (distinctive & mtoks):
                cand = (v, kw)
            elif not distinctive and mspec and mspec <= mtoks:
                cand = (v, kw)
            elif not distinctive and not mspec:
                cand = (v, kw)
            else:
                continue
        if cand[0] > best[0]: best = cand
    return best

# ---------------- news ----------------
items = re.findall(r'\*\*(\d+)\.\s+\[([^\]]+)\]\s+(.+?)\*\*(.*?)(?=\n\*\*\d+\.|\Z)', BRIEF_TXT, re.S)
titles = [(n, s, t.strip()) for n, s, t, r in items]
SHARED_CODE = {'718': 'boxster'}
NEWS_GENERIC = {'amg', 'gt', 'model', 'series', 'racing', 'one', 'superfast',
                'italia', 'evo', 'type', 'spyder', 'r', 'the', 'all'}

def model_news_hits(brand, model):
    toks = [t for t in re.split(r'[\s\-]+', model.lower())
            if t and t not in NEWS_GENERIC and len(t) > 1]
    hits = []
    for n, s, t in titles:
        tl = t.lower(); matched = []
        for tok in toks:
            if re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', tl):
                owner = SHARED_CODE.get(tok)
                if owner and owner not in model.lower(): continue
                matched.append(tok)
        if matched: hits.append((n, s, t[:100], matched))
    return hits

# ---------------- blue ocean ----------------
live = {}
for line in COMP_TXT.splitlines():
    mm = re.match(r'\|\s*([A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if mm:
        nm = mm.group(1).strip().lower()
        if nm in ('brand', 'channel', '----'): continue
        live[nm] = int(mm.group(2)) + int(mm.group(3))
cache_brand = {}
try:
    cd = json.loads(CACHE.read_text())
    for ch, block in cd.items():
        if not isinstance(block, dict): continue
        for v in block.get('videos', []):
            t = (v.get('title') or '').lower()
            for b in ['audi', 'tesla', 'ford', 'mazda', 'volkswagen', 'dodge', 'chevrolet', 'jeep', 'subaru']:
                if b in t: cache_brand[b] = cache_brand.get(b, 0) + 1
except Exception: pass

def brand_gap(brand):
    b = brand.lower()
    if b in live: return live[b], 'LIVE'
    for k, v in live.items():
        if k.replace('-', ' ') == b or k.replace(' ', '-') == b: return v, 'LIVE'
    if b in cache_brand: return cache_brand[b], 'cache(low-conf)'
    return None, 'UNKNOWN'

def blue_pts(g):
    if g is None: return 10
    if g <= 2: return 20
    if g <= 5: return 15
    if g <= 15: return 10
    return 3

# ---------------- wiki / generator ----------------
allf = list(WIKI.rglob('*.md'))
def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt))
    c += len(re.findall(r'#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
    return c
nodes_by_file = {f: node_count(f.read_text()) for f in allf}

def wiki_pages(brand, model):
    slug = model.lower().replace(' ', '_').replace('-', '_')
    base = brand.lower().replace(' ', '-')
    out = []
    for f in allf:
        rel = str(f.relative_to(WIKI)).lower()
        st = f.stem.lower()
        if slug in rel or slug in st or st.replace('_', ' ') == model.lower():
            if rel.split('/')[0] == base or rel.split('/')[0].startswith(base.split('-')[0]):
                out.append(f)
    return out

_orig = Path.read_text; reads = []
def traced(self, *a, **k):
    try: reads.append(str(self))
    except Exception: pass
    return _orig(self, *a, **k)
def gen_probe(brand, model):
    reads.clear(); Path.read_text = traced
    try: r = sg.read_series_page(brand, model)
    except Exception: r = None
    finally: Path.read_text = _orig
    src = next((x for x in reads if 'wiki/series' in x), None)
    if r is None: return 0, None, None, None
    return len(r.get('nodes') or []), (src.replace(str(BASE)+'/', '') if src else None), r.get('production'), r.get('engine')

# ---------------- recency ----------------
rec_brands = set()
for line in COMP_TXT.splitlines():
    if '•' in line and re.search(r'\(\d{4}-\d{2}-\d{2}\)', line):
        tl = line.lower()
        for b in list(live.keys()) + ['ford', 'chevrolet', 'dodge']:
            if b in tl: rec_brands.add(b)

# ---------------- YT ----------------
yt = {}
cur = None
for line in (BASE / 'exports' / 'topic-priority' / 'priority-2026-12-09.md').read_text().splitlines():
    h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
    if h: cur = h.group(1).strip().lower()
    y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
    if y and cur: yt[cur] = int(y.group(1))
yt_hist = {}
for p in sorted((BASE / 'exports' / 'topic-priority').glob('priority-*.md')):
    cur = None
    for line in p.read_text().splitlines():
        h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
        if h: cur = h.group(1).strip().lower()
        y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
        if y and cur: yt_hist[cur] = max(yt_hist.get(cur, 0), int(y.group(1)))

rows = []
for brand, model in pool:
    rtv, rkw = trend_for(brand, model, rss_v3)
    ptv, pkw = trend_for(brand, model, pyr)
    mh = model_news_hits(brand, model)
    gap, gsrc = brand_gap(brand)
    gn, gsrcf, gprod, geng = gen_probe(brand, model)
    pages = wiki_pages(brand, model)
    key = f'{brand} {model}'.lower()
    ytv = yt.get(key) or yt_hist.get(key)
    rows.append(dict(brand=brand, model=model, rss_tv=rtv, rss_kw=rkw, pyr_tv=ptv, pyr_kw=pkw,
                     news=len(mh), news_hits=mh, gap=gap, gsrc=gsrc, blue=blue_pts(gap),
                     gen_nodes=gn, gen_src=gsrcf, gen_prod=gprod, gen_eng=geng,
                     wiki_pages=[(p.relative_to(WIKI), p.stat().st_size, nodes_by_file[p]) for p in pages],
                     yt=ytv))

def rank(basis):
    out = []
    for r in rows:
        tv = r['rss_tv'] if basis == 'rss' else r['pyr_tv']
        t = min(tv * 0.35, 35); y = min((r['yt'] or 0) * 0.02, 25)
        n = min(r['news'] * 7, 20)
        rec = -10 if r['brand'].lower() in rec_brands else 0
        rr = dict(r); rr.update(trend_pts=round(t,1), yt_pts=round(y,1), news_pts=round(n,1),
                               rec=rec, total=round(t+y+n+r['blue']+rec,1),
                               trend_kw=r['rss_kw'] if basis=='rss' else r['pyr_kw'],
                               trend_v=tv)
        out.append(rr)
    out.sort(key=lambda x: (-x['total'], x['brand'], x['model']))
    return out

for basis in ('rss', 'pyr'):
    sc = rank(basis)
    print()
    print('=' * 100)
    print(f'CORRECTED v2 TOP 12 — basis={basis}')
    print('=' * 100)
    for i, r in enumerate(sc[:12], 1):
        wp = ', '.join(f'{p[0]}({p[1]}B,n={p[2]})' for p in r['wiki_pages']) or 'NONE'
        print(f"{i:2d}. {r['brand']} {r['model']:14s} T={r['total']:5.1f} | trend={r['trend_pts']:4.1f}(kw={r['trend_kw']} v={r['trend_v']}) yt={r['yt_pts']:4.1f}(n={r['yt']}) news={r['news_pts']:4.1f}(h={r['news']}) blue={r['blue']:2d}(gap={r['gap']},{r['gsrc']}) rec={r['rec']}")
        print(f"     wiki: {wp}")
        print(f"     gen : nodes={r['gen_nodes']} src={r['gen_src']} prod={r['gen_prod']} eng={r['gen_eng']}")
        for h in r['news_hits']: print(f"     news#{h[0]} [{h[1]}] {h[2]} tok={h[3]}")
    if basis == 'rss': RSS = sc
    else: PYR = sc

print()
print('=' * 100)
print('SCRIPT-READY (generator nodes>0)')
print('=' * 100)
for r in RSS:
    if r['gen_nodes'] > 0:
        print(f"  {r['brand']} {r['model']}: nodes={r['gen_nodes']} src={r['gen_src']} prod={r['gen_prod']} eng={r['gen_eng']} T(rss)={r['total']}")

print()
print('=' * 100)
print('BLUE OCEAN BOARD (LIVE + cache)')
print('=' * 100)
for b in sorted(set(list(live.keys()) + list(cache_brand.keys()))):
    g, src = brand_gap(b)
    print(f'  {b:14s} gap={g} ({src}) -> blue={blue_pts(g)}')
print('  recency penalised:', sorted(rec_brands))

print()
print('=' * 100)
print('PRODUCTION-vs-CORRECTED TOP 8 DELTA')
print('=' * 100)
prod = ['Ferrari 458 Italia','Ferrari 488 GTB','Ferrari F40','Ferrari LaFerrari','Ferrari 812 Superfast','Mercedes AMG GT','Mercedes C63 AMG','Mercedes E63 AMG']
print('production :', ' | '.join(prod))
print('corrected(rss):', ' | '.join(f"{r['brand']} {r['model']}" for r in RSS[:8]))
print('corrected(pyr):', ' | '.join(f"{r['brand']} {r['model']}" for r in PYR[:8]))
