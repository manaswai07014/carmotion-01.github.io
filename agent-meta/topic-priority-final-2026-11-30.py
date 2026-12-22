#!/usr/bin/env python3
"""FINAL read-only corrected ranking for topic_priority_v2.py 2026-11-30 run.
Corrects 6 known production defects. Does NOT modify production code.
Grounding: parses agent-meta/trend-report.md, daily-brief.md, competitor report, wiki/series/ tree.
"""
import re, json, importlib.util
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
TREND = BASE / 'agent-meta' / 'trend-report.md'
BRIEF = BASE / 'agent-meta' / 'daily-brief.md'
COMP = BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md'
NODE_RE = re.compile(r'Node\s+\d+:')
HP_Q_RE = re.compile(r'馬力資料:\s*\?\s*HP')

# ---------- parsers ----------
def parse_trend_report():
    txt = TREND.read_text(encoding='utf-8')
    lines = txt.split('\n')
    api, rss = {}, {}
    section = None
    for ln in lines:
        if ln.startswith('## '):
            section = ln.strip()
        if section == '## Top 5 Keywords':
            m = re.search(r'\*\*(.+?)\*\*.*?score:\s*(\d+)', ln)
            if m: api[m.group(1).strip()] = int(m.group(2))
        if ln.startswith('### RSS v3 真實 Top 5'):
            section = 'RSS3'
            continue
        if ln.startswith('### RSS v3 完整 16 keywords'):
            section = 'RSS3ALL'
            continue
        if section == 'RSS3':
            m = re.search(r'\*\*(.+?)\*\*.*?score:\s*(\d+)', ln)
            if m: rss[m.group(1).strip()] = int(m.group(2))
        if section == 'RSS3ALL':
            m = re.match(r'-\s+(.+?):\s*(\d+)\s', ln)
            if m: rss[m.group(1).strip()] = int(m.group(2))
    return api, rss

def parse_news():
    items = []
    for line in BRIEF.read_text(encoding='utf-8').split('\n'):
        line = line.strip()
        m = re.match(r'\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)', line)
        if m and len(m.group(1)) > 10:
            items.append(m.group(1).strip())
    return items

def parse_comp():
    counts = {}
    for line in COMP.read_text(encoding='utf-8').split('\n'):
        s = line.strip()
        if not s.startswith('|'): continue
        cells = [c.strip() for c in s.strip('|').split('|')]
        if len(cells) < 3: continue
        b = cells[0].lower()
        if b in ('brand', '----', '---') or b.startswith('@'): continue
        if re.fullmatch(r'\d+', cells[1]) and re.fullmatch(r'\d+', cells[2]):
            counts[b] = int(cells[1]) + int(cells[2])
    return counts

def wb(text, token):
    return re.search(r'(?<![a-z0-9])' + re.escape(token.lower()) + r'(?![a-z0-9])',
                     text.lower()) is not None

# ---------- candidate pool (same as production BRAND_SERIES/expand_candidates) ----------
import sys
sys.path.insert(0, str(BASE / 'scripts'))
spec = importlib.util.spec_from_file_location('tp', BASE / 'scripts' / 'topic_priority_v2.py')
tp = importlib.util.module_from_spec(spec); spec.loader.exec_module(tp)
BRAND_SERIES = tp.BRAND_SERIES

def production_candidates(api, rss):
    """Reproduce production expand_candidates() with the production-parsed mixed trend dict."""
    trends = {}
    for ln in TREND.read_text(encoding='utf-8').split('\n'):
        m = re.search(r'\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)', ln)
        if m:
            trends[m.group(1).strip()] = int(m.group(2))
    return tp.expand_candidates(trends)

def trend_for(brand, model, table):
    """Production applies BRAND-LEVEL keyword to all models of that brand."""
    for k, v in table.items():
        kl = k.lower()
        if kl in brand.lower() or brand.lower() in kl:
            return v, k, 'brand-level'
    ml = model.lower()
    for k, v in table.items():
        if wb(k, ml) or wb(ml, k):
            return v, k, 'model-level'
    return None, None, 'ABSENT (no keyword)'

def strict_news(items, brand, model):
    ml = model.lower()
    hits = []
    for it in items:
        il = it.lower()
        if wb(it, ml):
            if ml.startswith('718') and 'cayman' in ml and 'cayman' not in il:
                continue  # shared numeric code: 718 = Boxster code
            hits.append(it)
    return hits

def blue(brand, comp):
    g = comp.get(brand.lower())
    if g is None:
        return None, 'UNKNOWN (no live row)'
    if g <= 2: return 20, f'{g} shorts'
    if g <= 5: return 15, f'{g} shorts'
    if g <= 15: return 10, f'{g} shorts'
    return 3, f'{g}+ shorts'

def wiki_info(brand, model):
    bdir = WIKI / brand.lower().replace(' ', '-')
    if not bdir.is_dir():
        bdir = WIKI / brand.lower().replace(' ', '_')
    if not bdir.is_dir():
        return None, 0, 0, 'no brand dir'
    ml = model.lower()
    hits = [f for f in bdir.rglob('*.md') if ml in f.stem.lower() or ml in str(f).lower()]
    if not hits:
        return None, 0, 0, 'no file'
    best = sorted(hits, key=lambda p: (len(p.stem), -p.stat().st_size))
    f = best[0]
    txt = f.read_text(encoding='utf-8', errors='replace')
    nodes = len(NODE_RE.findall(txt))
    hp_q = len(HP_Q_RE.findall(txt))
    return f, nodes, hp_q, 'ok'

# ---------- generator reachability ----------
spec2 = importlib.util.spec_from_file_location('sg', BASE / 'scripts' / 'script_generator.py')
sg = importlib.util.module_from_spec(spec2); spec2.loader.exec_module(sg)

def gen_probe(brand, model):
    orig = Path.read_text; trace = []
    def tr(self, *a, **k):
        trace.append(self); return orig(self, *a, **k)
    Path.read_text = tr
    try:
        r = sg.read_series_page(brand, model)
    except Exception as e:
        Path.read_text = orig
        return 'ERROR', str(e), None
    Path.read_text = orig
    if r is None:
        return 'NO_PAGE', None, None
    wiki_reads = [Path(t).name for t in trace if '/wiki/series/' in str(t)]
    nodes = len(r.get('nodes', [])) if isinstance(r, dict) else '?'
    prod = r.get('production') if isinstance(r, dict) else None
    return 'PAGE', wiki_reads, (nodes, prod)

# ---------- run ----------
api, rss = parse_trend_report()
news = parse_news()
comp = parse_comp()
cands = production_candidates(api, rss)

print('=== TREND API table (Top5 section) ===')
print('  ', api)
print('=== RSS v3 table ===')
print('  ', rss)
print('=== LIVE competitor counts ===')
print('  ', comp)
print('=== production candidate pool size:', len(cands))
print()

rows = []
for brand, model, _trend in cands:
    tv, tk, tkind = trend_for(brand, model, rss)
    trend_pts = 0 if tv is None else min(tv * 0.35, 35)
    nh = strict_news(news, brand, model)
    news_pts = min(len(nh) * 7, 20)
    bo_pts, bo_note = blue(brand, comp)
    page, nodes, hp_q, wnote = wiki_info(brand, model)
    gstatus, ginfo, gmeta = gen_probe(brand, model)
    rows.append(dict(brand=brand, model=model, trend_val=tv, trend_key=tk, trend_kind=tkind,
                     trend_pts=trend_pts, nhits=nh, news_pts=news_pts,
                     bo_pts=bo_pts, bo_note=bo_note, page=page, nodes=nodes, hp_q=hp_q,
                     gen=gstatus, ginfo=ginfo, gmeta=gmeta))

ranked = [r for r in rows if r['bo_pts'] is not None]
ranked.sort(key=lambda r: (-(r['trend_pts'] + 25 + r['news_pts'] + r['bo_pts']), r['brand'], r['model']))

print('=== CORRECTED TOP 14 (RSS v3 trend + strict model news + live blue ocean) ===')
print('=== YT assumed 25 (all Top candidates cap at 25; probe showed HTTP 200, totals >= 1M) ===')
for i, r in enumerate(ranked[:14], 1):
    total = round(r['trend_pts'] + 25 + r['news_pts'] + r['bo_pts'], 1)
    print(f"\n{i}. {r['brand']} {r['model']}  = {total}")
    print(f"   trend: {r['trend_val']} ('{r['trend_key']}', {r['trend_kind']}) -> +{r['trend_pts']}")
    print(f"   news: {len(r['nhits'])} model-level -> +{r['news_pts']}")
    for h in r['nhits']: print(f"      {h[:120]}")
    print(f"   blue ocean: +{r['bo_pts']} ({r['bo_note']})")
    print(f"   wiki(rglob): {str(r['page']) if r['page'] else 'NONE'} nodes={r['nodes']} hp_q={r['hp_q']}")
    print(f"   generator: {r['gen']} {r['ginfo']} {r['gmeta']}")

print()
print('=== UNKNOWN blue-ocean candidates (no live row -> excluded from ranking) ===')
for r in rows:
    if r['bo_pts'] is None:
        t = r['trend_pts'] + 25 + r['news_pts']
        print(f"   {r['brand']} {r['model']}: trend={r['trend_val']} news={len(r['nhits'])} -> partial {round(t,1)} (blue UNKNOWN)")

print()
print('=== GENERIC / SYNTHETIC candidates (trend keyword maps to no brand) ===')
for r in rows:
    if r['model'].lower() == 'generic':
        print(f"   {r['brand']} {r['model']}: trend={r['trend_val']} ('{r['trend_key']}') news={len(r['nhits'])}")

print()
print('=== SCRIPT-READY CHECK across ALL candidates (generator reachable + nodes>0 + HP usable) ===')
ready = []
for r in rows:
    if r['gen'] == 'PAGE' and isinstance(r['gmeta'], tuple) and r['gmeta'][0] and r['gmeta'][0] > 0:
        ready.append(r)
        print(f"   {r['brand']} {r['model']}: nodes={r['gmeta'][0]} prod={r['gmeta'][1]} file={r['ginfo']}")
if not ready:
    print('   (none)')
print()
print('=== HP-usability on generator-reachable pages ===')
for r in rows:
    if r['gen'] == 'PAGE':
        p = r['page']
        if p:
            txt = p.read_text(encoding='utf-8', errors='replace')
            q = len(HP_Q_RE.findall(txt)); n = len(NODE_RE.findall(txt))
            print(f"   {r['brand']} {r['model']}: generator-read={r['ginfo']} | on-disk nodes={n} hp='?' count={q}")
