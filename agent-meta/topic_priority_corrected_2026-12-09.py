#!/usr/bin/env python3
"""Topic Priority V2 — CORRECTED ranking, 2026-12-09.
Read-only recomputation. Production code NOT modified.

Fixes applied (vs production topic_priority_v2.py):
 D1 trend: RSS v3 real All-Keywords, model-level keyword preferred (no brand->all-models propagation)
 D2 news: strict model-level + word boundary + shared-code guard (718 belongs to Boxster)
 D3 blue ocean: LIVE competitor table (sum 2 channels); cache fallback for missing brands
 D4 wiki gate: rglob + node count (page-exists != script-ready)
 D5 recency: scoped to competitor report Early Warning upload titles only
 D6 generator: read_series_page() reachability + traced file read
"""
import re, sys, json
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg
import topic_priority_v2 as tp

TREND_TXT = (BASE / 'agent-meta' / 'trend-report.md').read_text()
BRIEF_TXT = (BASE / 'agent-meta' / 'daily-brief.md').read_text()
COMP_TXT = (BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md').read_text()
CACHE = BASE / 'agent-meta' / 'competitor-cache.json'

# ---------- D1 trend ----------
def parse_all_kw(section_header):
    out = {}
    on = False
    for line in TREND_TXT.splitlines():
        if line.startswith(section_header):
            on = True; continue
        if on:
            if line.startswith('## '): break
            m = re.match(r'-\s+(.+?):\s+(\d+)\s', line)
            if m: out[m.group(1).strip()] = int(m.group(2))
    return out

rss_v3 = parse_all_kw('## RSS v3 — All Keywords')
pyr = parse_all_kw('## All Keywords')
print('RSS v3 basis:', json.dumps(rss_v3, ensure_ascii=False))
print('pytrends basis:', json.dumps(pyr, ensure_ascii=False))

# ---------- D2 news ----------
items = re.findall(r'\*\*(\d+)\.\s+\[([^\]]+)\]\s+(.+?)\*\*(.*?)(?=\n\*\*\d+\.|\Z)', BRIEF_TXT, re.S)
titles = [(n, s, t.strip()) for n, s, t, r in items]
print('brief items:', len(titles))

SHARED_CODE = {'718': 'boxster'}
GENERIC = {'amg', 'gt', 'italia', 'superfast'}

def model_tokens(model):
    toks = [t for t in re.split(r'[\s\-]+', model.lower()) if t and t not in GENERIC]
    return toks

def model_news_hits(brand, model):
    toks = model_tokens(model)
    hits = []
    for n, s, t in titles:
        tl = t.lower()
        matched = []
        for tok in toks:
            if re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', tl):
                owner = SHARED_CODE.get(tok)
                if owner and owner not in model.lower():
                    continue
                matched.append(tok)
        if matched:
            hits.append((n, s, t[:100], matched))
    return hits

# ---------- D3 blue ocean ----------
live = {}
for line in COMP_TXT.splitlines():
    m = re.match(r'\|\s*([A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        nm = m.group(1).strip().lower()
        if nm in ('brand', 'channel', '----'): continue
        live[nm] = int(m.group(2)) + int(m.group(3))

cache_brand = {}
try:
    cd = json.loads(CACHE.read_text())
    for ch, block in cd.items():
        if not isinstance(block, dict): continue
        for v in block.get('videos', []):
            t = (v.get('title') or '').lower()
            for b in ['audi', 'tesla', 'ford', 'mazda', 'volkswagen', 'dodge', 'chevrolet', 'jeep', 'subaru']:
                if b in t: cache_brand[b] = cache_brand.get(b, 0) + 1
except Exception:
    pass

def brand_gap(brand):
    b = brand.lower()
    if b in live: return live[b], 'LIVE'
    for k, v in live.items():
        if k.replace('-', ' ') == b or k.replace(' ', '-') == b: return v, 'LIVE'
    if b in cache_brand: return cache_brand[b], 'cache'
    return None, 'UNKNOWN'

def blue_pts(gap):
    if gap is None: return 10, 'UNKNOWN(treated as crowded)'
    if gap <= 2: return 20, ''
    if gap <= 5: return 15, ''
    if gap <= 15: return 10, ''
    return 3, ''

# ---------- D4 wiki ----------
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
            if f.parts[len(WIKI.parts)] == base or base in rel.split('/')[0] or rel.split('/')[0].startswith(base.split('-')[0]):
                out.append(f)
    return out

# ---------- D5 recency ----------
recency_brands = set()
for line in COMP_TXT.splitlines():
    if '•' in line and re.search(r'\(\d{4}-\d{2}-\d{2}\)', line):
        tl = line.lower()
        for b in list(live.keys()) + ['ford', 'chevrolet', 'dodge']:
            if b in tl: recency_brands.add(b)
print('recency penalised brands (Early Warning):', sorted(recency_brands))

# ---------- D6 generator ----------
_orig = Path.read_text
reads = []
def traced(self, *a, **k):
    try: reads.append(str(self))
    except Exception: pass
    return _orig(self, *a, **k)

def gen_probe(brand, model):
    reads.clear()
    Path.read_text = traced
    try:
        r = sg.read_series_page(brand, model)
    except Exception:
        r = None
    finally:
        Path.read_text = _orig
    src = next((x for x in reads if 'wiki/series' in x), None)
    if r is None:
        return 0, None, None, None
    nodes = r.get('nodes') or []
    return len(nodes), src.replace(str(BASE) + '/', '') if src else None, r.get('production'), r.get('engine')

# ---------- YT totals ----------
yt_report = {}
for p in sorted((BASE / 'exports' / 'topic-priority').glob('priority-*.md')):
    t = p.read_text()
    cur = None
    for line in t.splitlines():
        h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
        if h: cur = h.group(1).strip()
        y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
        if y and cur:
            key = cur.lower()
            yt_report[key] = max(yt_report.get(key, 0), int(y.group(1)))

today = (BASE / 'exports' / 'topic-priority' / 'priority-2026-12-09.md').read_text()
yt_today = {}
cur = None
for line in today.splitlines():
    h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
    if h: cur = h.group(1).strip()
    y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
    if y and cur: yt_today[cur.lower()] = int(y.group(1))

# ---------- candidate pool ----------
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
for mb in re.finditer(r"'([^']+)'\s*:\s*\[(.*?)\]", bs, re.S):
    brand = mb.group(1)
    for mdl in re.findall(r"'([^']+)'", mb.group(2)):
        pool.append((brand, mdl))

# model-level trend lookup: prefer model keyword, else brand keyword
def trend_for(brand, model, table):
    bl = brand.lower()
    ml = model.lower()
    best = None
    for kw, v in table.items():
        kl = kw.lower()
        if kl in bl or bl in kl:
            if best is None or v > best[1]: best = (kw, v)
    for kw, v in table.items():
        kl = kw.lower()
        toks = [t for t in re.split(r'[\s\-]+', kl) if t]
        if toks and all(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', ml) for t in toks):
            if best is None or v > best[1]: best = (kw, v)
    return (best[1], best[0]) if best else (0, None)

rows = []
for brand, model in pool:
    tv, tkw = trend_for(brand, model, rss_v3)
    pv, pkw = trend_for(brand, model, pyr)
    mh = model_news_hits(brand, model)
    gap, gsrc = brand_gap(brand)
    bp, _ = blue_pts(gap)
    gn, gsrc_file, gprod, geng = gen_probe(brand, model)
    pages = wiki_pages(brand, model)
    pg = [(p.relative_to(WIKI), p.stat().st_size, nodes_by_file[p]) for p in pages]
    ytk = f'{brand} {model}'.lower()
    yt = yt_today.get(ytk) or yt_report.get(ytk)
    rows.append(dict(brand=brand, model=model, rss_tv=tv, rss_kw=tkw, pyr_tv=pv, pyr_kw=pkw,
                     news=len(mh), news_hits=mh, gap=gap, gsrc=gsrc, blue=bp,
                     gen_nodes=gn, gen_src=gsrc_file, gen_prod=gprod, gen_eng=geng,
                     wiki_pages=pg, yt=yt))

def score(r, basis='rss'):
    tv = r['rss_tv'] if basis == 'rss' else r['pyr_tv']
    trend_pts = min(tv * 0.35, 35)
    yt_pts = min((r['yt'] or 0) * 0.02, 25)
    news_pts = min(r['news'] * 7, 20)
    rec = -10 if r['brand'].lower() in recency_brands else 0
    total = trend_pts + yt_pts + news_pts + r['blue'] + rec
    return round(trend_pts, 1), round(yt_pts, 1), round(news_pts, 1), r['blue'], rec, round(total, 1)

for basis in ('rss', 'pyr'):
    scored = []
    for r in rows:
        t, y, n, b, rec, tot = score(r, basis)
        rr = dict(r); rr.update(trend_pts=t, yt_pts=y, news_pts=n, rec=rec, total=tot)
        scored.append(rr)
    scored.sort(key=lambda x: (-x['total'], x['brand'], x['model']))
    print()
    print('=' * 96)
    print(f'CORRECTED TOP 10 — basis={basis}  (RSS v3 model-keyword trend + strict model news + LIVE/cache gaps + rglob wiki + scoped recency)')
    print('=' * 96)
    for i, r in enumerate(scored[:10], 1):
        wp = ', '.join(f'{p[0]}({p[1]}B,n={p[2]})' for p in r['wiki_pages']) or 'NONE'
        print(f"{i:2d}. {r['brand']} {r['model']:14s} total={r['total']:5.1f} | trend={r['trend_pts']:4.1f}(kw={r['rss_kw'] if basis=='rss' else r['pyr_kw']} v={r['rss_tv'] if basis=='rss' else r['pyr_tv']}) yt={r['yt_pts']:4.1f}(n={r['yt']}) news={r['news_pts']:4.1f}(hits={r['news']}) blue={r['blue']:2d}(gap={r['gap']},{r['gsrc']}) rec={r['rec']}")
        print(f"     wiki: {wp}")
        print(f"     generator: nodes={r['gen_nodes']} src={r['gen_src']} prod={r['gen_prod']} eng={r['gen_eng']}")
        for h in r['news_hits']:
            print(f"     news#{h[0]} [{h[1]}] {h[2]}  tokens={h[3]}")
    if basis == 'rss':
        globals()['RANK_RSS'] = scored

# script-ready pool
print()
print('=' * 96)
print('SCRIPT-READY POOL (generator nodes > 0)')
print('=' * 96)
for r in RANK_RSS:
    if r['gen_nodes'] > 0:
        print(f"  {r['brand']} {r['model']}: nodes={r['gen_nodes']} src={r['gen_src']} prod={r['gen_prod']} eng={r['gen_eng']} total={r['total']}")

print()
print('=' * 96)
print('WIKI PAGES WITH NODES (rglob) — sorted by node count')
print('=' * 96)
withnodes = [(f, nodes_by_file[f]) for f in allf if nodes_by_file[f] > 0]
for f, n in sorted(withnodes, key=lambda x: -x[1]):
    print(f'  {f.relative_to(WIKI)}  {f.stat().st_size}B  nodes={n}')

print()
print('=' * 96)
print('STRUCTURALLY INVISIBLE TOP NEWS (no brand/model in BRAND_SERIES)')
print('=' * 96)
all_b = set(b.lower() for b, _ in pool)
all_m = set(m.lower() for _, m in pool)
for n, s, t in titles:
    tl = t.lower()
    hb = [b for b in all_b if b in tl and len(b) > 3]
    hm = [m for m in all_m if re.search(r'(?<![a-z0-9])' + re.escape(m) + r'(?![a-z0-9])', tl)]
    if not hb and not hm:
        print(f'  #{n} [{s}] {t[:100]}')
    elif hb and not hm:
        print(f'  #{n} [{s}] {t[:100]}  <brand={hb} but model not in table>')
