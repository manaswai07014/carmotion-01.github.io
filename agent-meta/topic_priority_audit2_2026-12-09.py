#!/usr/bin/env python3
"""Audit pass 2: correct node counting, trace exact file reads, data-error check.
Read-only. No production code changes.
"""
import re, sys, json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

CAND = [
    ('Ferrari', '458 Italia'), ('Ferrari', '488 GTB'), ('Ferrari', 'F40'),
    ('Ferrari', 'LaFerrari'), ('Ferrari', '812 Superfast'),
    ('Mercedes', 'AMG GT'), ('Mercedes', 'C63 AMG'), ('Mercedes', 'E63 AMG'),
]

# monkeypatch Path.read_text to trace which file script_generator touches
reads = []
_orig = Path.read_text
def traced(self, *a, **k):
    try:
        reads.append(str(self))
    except Exception:
        pass
    return _orig(self, *a, **k)

print('=' * 70)
print('CORRECTED REACHABILITY + TRACE')
print('=' * 70)
for b, mdl in CAND:
    reads.clear()
    Path.read_text = traced
    try:
        r = sg.read_series_page(b, mdl)
    except Exception as e:
        r = {'EXC': f'{type(e).__name__}: {e}'}
    finally:
        Path.read_text = _orig
    if r is None:
        print(f'{b} {mdl}: NO PAGE (read_series_page returned None)')
    elif 'EXC' in r:
        print(f'{b} {mdl}: EXC {r["EXC"]}')
    else:
        nodes = r.get('nodes') or []
        print(f'{b} {mdl}: nodes={len(nodes)} prod={r.get("production")} eng={r.get("engine")} hp={r.get("hp")}')
        for n in nodes[:3]:
            print('      ', n)
    for rr in reads:
        if 'wiki/series' in rr:
            print(f'      READ -> {rr.replace(str(BASE)+"/","")}')

print()
print('=' * 70)
print('ALL 8 CANDIDATE WIKI PAGES: size + node count + overview data')
print('=' * 70)
def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt))
    c += len(re.findall(r'#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
    return c
targets = [
    'ferrari/ferrari-458-italia.md', 'ferrari/ferrari-458.md', 'ferrari/ferrari-458-spider.md',
    'ferrari/ferrari-f40.md', 'ferrari/ferrari-laferrari.md',
    'ferrari/ferrari-812-superfast.md', 'ferrari/ferrari-812-gts.md',
    'mercedes-amg/amg_gt/amg_gt.md', 'mercedes-amg/a45/a45.md',
    'mercedes-amg/amg_one/amg_one.md', 'mercedes-amg/mercedes-racing-top10.md',
]
for t in targets:
    f = WIKI / t
    if not f.exists():
        print(f'  {t}: MISSING'); continue
    txt = f.read_text()
    prod = re.search(r'\*\*Production\*\*:\s*([^\n|]+)', txt)
    eng = re.search(r'\*\*Engine\*\*:\s*([^\n|]+)', txt)
    hp = re.search(r'\*\*Horsepower\*\*:\s*([^\n|]+)', txt)
    srcs = re.findall(r'https?://[^\s\)\]]+', txt)
    wiki_src = [s for s in srcs if 'wikipedia' in s.lower()]
    print(f'  {t}: {f.stat().st_size}B nodes={node_count(txt)}')
    print(f'      prod={prod.group(1).strip() if prod else None}')
    print(f'      eng ={eng.group(1).strip() if eng else None}')
    print(f'      hp  ={hp.group(1).strip() if hp else None}')
    if wiki_src: print(f'      wiki_src={wiki_src[:3]}')

print()
print('=' * 70)
print('SCRIPT-READY POOL SCAN (all brands in BRAND_SERIES)')
print('=' * 70)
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
    models = re.findall(r"'([^']+)'", mb.group(2))
    for mdl in models:
        pool.append((brand, mdl))
print('candidate pool size:', len(pool))
ready = []
for b, mdl in pool:
    reads.clear()
    Path.read_text = traced
    try:
        r = sg.read_series_page(b, mdl)
    except Exception:
        r = None
    finally:
        Path.read_text = _orig
    if not r: continue
    nodes = r.get('nodes') or []
    if not nodes: continue
    hpvals = [str(n[2]) for n in nodes if len(n) > 2]
    hp_ok = any(re.search(r'\d{3,4}', h or '') for h in hpvals)
    src = [x for x in reads if 'wiki/series' in x]
    ready.append((b, mdl, len(nodes), hp_ok, r.get('production'), r.get('engine'),
                  src[0].replace(str(BASE)+"/","") if src else None))
print('script-ready (nodes>0):', len(ready))
for x in ready:
    print('   ', x)

print()
print('=' * 70)
print('BRAND_SERIES STRUCTURAL COVERAGE OF TODAY\'S TOP NEWS')
print('=' * 70)
brief = (BASE / 'agent-meta' / 'daily-brief.md').read_text()
items = re.findall(r'\*\*(\d+)\.\s+\[([^\]]+)\]\s+(.+?)\*\*(.*?)(?=\n\*\*\d+\.|\Z)', brief, re.S)
all_models = set(mdl.lower() for _, mdl in pool)
all_brands = set(b.lower() for b, _ in pool)
for num, src, title, rest in items:
    tl = title.lower()
    hit_b = [b for b in all_brands if b in tl]
    hit_m = [m for m in all_models if m in tl]
    if hit_b or hit_m:
        print(f'  #{num} [{src}] {title.strip()[:88]}')
        print(f'      brand_in_table={hit_b} model_in_table={hit_m}')
print()
print('--- titles with NO brand/model in BRAND_SERIES (structurally invisible) ---')
for num, src, title, rest in items:
    tl = title.lower()
    hit_b = [b for b in all_brands if b in tl]
    hit_m = [m for m in all_models if m in tl]
    if not hit_b and not hit_m:
        print(f'  #{num} [{src}] {title.strip()[:95]}')

print()
print('=' * 70)
print('WIKI LAYER CENSUS')
print('=' * 70)
allf = list(WIKI.rglob('*.md'))
stubs = [f for f in allf if f.stat().st_size < 900]
withnodes = [f for f in allf if node_count(f.read_text()) > 0]
print(f'wiki/series total .md = {len(allf)}')
print(f'  <900B stubs = {len(stubs)} ({len(stubs)*100//max(len(allf),1)}%)')
print(f'  with nodes  = {len(withnodes)}')
for f in withnodes:
    print(f'    {f.relative_to(WIKI)}  {f.stat().st_size}B nodes={node_count(f.read_text())}')
