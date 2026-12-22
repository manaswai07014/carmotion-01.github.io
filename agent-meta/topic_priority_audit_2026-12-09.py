#!/usr/bin/env python3
"""Read-only audit of topic_priority_v2.py 2026-12-09 output.
No production code changes. No writes except this audit file + its output print.
"""
import re, json, ssl, urllib.request, urllib.parse
from pathlib import Path
from collections import defaultdict

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
BRIEF = BASE / 'agent-meta' / 'daily-brief.md'
COMP = BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md'
CACHE = BASE / 'agent-meta' / 'competitor-cache.json'
TREND = BASE / 'agent-meta' / 'trend-report.md'

CAND = [
    ('Ferrari', '458 Italia'), ('Ferrari', '488 GTB'), ('Ferrari', 'F40'),
    ('Ferrari', 'LaFerrari'), ('Ferrari', '812 Superfast'),
    ('Mercedes', 'AMG GT'), ('Mercedes', 'C63 AMG'), ('Mercedes', 'E63 AMG'),
]

print('=' * 70)
print('DEFECT 1 — TREND KEYWORDS SEEN BY PRODUCTION PARSER')
print('=' * 70)
tt = TREND.read_text()
prod_kw = {}
for m in re.finditer(r'\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)', tt):
    prod_kw[m.group(1).strip()] = int(m.group(2))
print('production sees', len(prod_kw), 'keywords:', json.dumps(prod_kw, ensure_ascii=False))

# real RSS v3 all-keywords
rss = {}
in_rss = False
for line in tt.splitlines():
    if line.startswith('## RSS v3 — All Keywords'):
        in_rss = True; continue
    if in_rss:
        if line.startswith('## '): break
        m = re.match(r'-\s+(.+?):\s+(\d+)\s', line)
        if m: rss[m.group(1).strip()] = int(m.group(2))
print('real RSS v3 (all):', json.dumps(rss, ensure_ascii=False))
# pytrends all keywords
pyr = {}
in_p = False
for line in tt.splitlines():
    if line.startswith('## All Keywords'):
        in_p = True; continue
    if in_p:
        if line.startswith('## '): break
        m = re.match(r'-\s+(.+?):\s+(\d+)\s', line)
        if m: pyr[m.group(1).strip()] = int(m.group(2))
print('pytrends All Keywords:', json.dumps(pyr, ensure_ascii=False))

print()
print('=' * 70)
print('DEFECT 2 — STRICT MODEL-LEVEL NEWS RECOUNT (word boundary + shared-code guard)')
print('=' * 70)
bt = BRIEF.read_text()
items = re.findall(r'\*\*(\d+)\.\s+\[([^\]]+)\]\s+(.+?)\*\*(.*?)(?=\n\*\*\d+\.|\Z)', bt, re.S)
print('brief items parsed:', len(items))

SHARED = {'718': 'Boxster'}
def model_hits(brand, model):
    toks = [t for t in re.split(r'[\s\-]+', model.lower()) if t]
    toks = [t for t in toks if t not in ('amg', 'gt', 'italia')]
    hits = []
    for num, src, title, rest in items:
        blob = (title + ' ' + rest).lower()
        ok = False
        for t in toks:
            if re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', blob):
                if SHARED.get(t) and SHARED[t].lower() not in model.lower():
                    continue
                ok = True
        if ok:
            hits.append((num, src, title.strip()[:95]))
    return hits

brand_hits = defaultdict(list)
for num, src, title, rest in items:
    blob = (title + ' ' + rest).lower()
    for b, mdl in CAND:
        if re.search(r'(?<![a-z0-9])' + re.escape(b.lower()) + r'(?![a-z0-9])', blob):
            brand_hits[b].append((num, src, title.strip()[:95]))

for b, mdl in CAND:
    mh = model_hits(b, mdl)
    bh = brand_hits[b]
    print(f'{b} {mdl}: model-level={len(mh)}  brand-level={len(bh)}')
    for h in mh: print('    MODEL HIT:', h)
print()
print('brand-level hit detail:')
for b in sorted(brand_hits):
    print(' ', b, len(brand_hits[b]))
    for h in brand_hits[b]: print('    ', h)

print()
print('=' * 70)
print('DEFECT 3 — BLUE OCEAN: LIVE TABLE vs HARDCODED')
print('=' * 70)
ct = COMP.read_text()
live = {}
for line in ct.splitlines():
    m = re.match(r'\|\s*([A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        nm = m.group(1).strip()
        if nm.lower() in ('brand', '----', 'channel'): continue
        live[nm.lower()] = (int(m.group(2)), int(m.group(3)))
print('LIVE competitor table (kizzombie + motomorfosis):')
for k, v in sorted(live.items(), key=lambda x: -(x[1][0] + x[1][1])):
    print(f'   {k:16s} {v[0]:3d} + {v[1]:3d} = {v[0]+v[1]:3d}')

# cache fallback for missing brands
cache_brand = {}
try:
    cd = json.loads(CACHE.read_text())
    for ch, block in cd.items():
        if not isinstance(block, dict): continue
        for v in block.get('videos', []):
            t = (v.get('title') or '').lower()
            for b in ['audi', 'tesla', 'ford', 'mazda', 'volkswagen', 'dodge', 'chevrolet', 'jeep', 'subaru']:
                if b in t:
                    cache_brand[b] = cache_brand.get(b, 0) + 1
except Exception as e:
    print('cache read failed:', e)
print('CACHE fallback counts:', json.dumps(cache_brand, ensure_ascii=False))

print()
print('=' * 70)
print('DEFECT 4 — WIKI READINESS (rglob) + NODE COUNTS')
print('=' * 70)
all_files = list(WIKI.rglob('*.md'))
print('wiki/series rglob .md total:', len(all_files))

def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt))
    c += len(re.findall(r'#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
    return c

def find_pages(brand, model):
    slug = model.lower().replace(' ', '_').replace('-', '_')
    base = WIKI / brand.lower().replace(' ', '-')
    out = []
    for f in all_files:
        rel = str(f.relative_to(WIKI)).lower()
        st = f.stem.lower()
        if slug in rel or slug in st or st.replace('_', ' ') == model.lower():
            out.append(f)
    return out

for b, mdl in CAND:
    fs = find_pages(b, mdl)
    print(f'{b} {mdl}:')
    if not fs:
        print('    (no rglob match) TRUE GAP?')
    for f in fs:
        t = f.read_text()
        print(f'    {f.relative_to(WIKI)}  {f.stat().st_size}B  nodes={node_count(t)}')

print()
print('=' * 70)
print('DEFECT 6 — script_generator.read_series_page() reachability')
print('=' * 70)
import sys
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg
for b, mdl in CAND:
    try:
        r = sg.read_series_page(b, mdl)
        if isinstance(r, tuple):
            nodes = r[0] if r else None
            info = r[1] if len(r) > 1 else ''
        else:
            nodes = r; info = ''
        n = len(nodes) if nodes else 0
        print(f'{b} {mdl}: nodes={n}  {str(info)[:120]}')
    except Exception as e:
        print(f'{b} {mdl}: EXC {type(e).__name__}: {e}')

print()
print('=' * 70)
print('DEFECT 5 — RECENCY PHANTOM PATH')
print('=' * 70)
print('exports/competitor/latest-report.md exists =', (BASE / 'exports' / 'competitor' / 'latest-report.md').exists())
print('real path agent-meta/competitor-analysis-phase2-enhanced.md exists =', COMP.exists())
ew = []
for line in ct.splitlines():
    m = re.match(r'\s*[-*]\s+.*?\((\d{2}-\d{2})\).*', line)
    if m and ('Record Holders' in line or 'Evolution' in line or 'vs' in line):
        ew.append(line.strip()[:100])
print('Early Warning style lines:')
for e in ew[:12]: print('   ', e)

print()
print('=' * 70)
print('DEFECT 15 — brand_exists() for recommended --brand ingestions')
print('=' * 70)
try:
    import auto_wiki_ingestion as awi
    for b in ['Ferrari', 'Mercedes', 'Mercedes-AMG', 'Porsche']:
        try:
            print(f'  brand_exists({b}) =', awi.brand_exists(b))
        except Exception as e:
            print(f'  brand_exists({b}) EXC {e}')
except Exception as e:
    print('import awi failed:', e)
for slug in ['ferrari', 'mercedes', 'mercedes-amg', 'mercedes_amg']:
    p = BASE / 'wiki' / 'brands' / slug
    print(f'  wiki/brands/{slug}: dir={p.is_dir()} file={(p.with_suffix(".md")).exists()}')

print()
print('=' * 70)
print('YOUTUBE API 429 PROBE')
print('=' * 70)
key = None
envf = Path('/home/hermes/car-evolution-project/.env')
if envf.exists():
    for line in envf.read_text().splitlines():
        if line.startswith('GOOGLE_API_KEY'):
            key = line.split('=', 1)[1].strip().strip('"').strip("'")
yt = Path('/home/hermes/.hermes/.env')
if not key and yt.exists():
    for line in yt.read_text().splitlines():
        if 'YOUTUBE' in line and 'KEY' in line and '=' in line:
            key = line.split('=', 1)[1].strip().strip('"').strip("'")
if key:
    for q in ['Porsche 911 evolution', 'BMW M3 evolution']:
        u = 'https://www.googleapis.com/youtube/v3/search?' + urllib.parse.urlencode(
            {'part': 'snippet', 'q': q, 'type': 'video', 'maxResults': 1, 'key': key})
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        try:
            rq = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(rq, timeout=15, context=ctx) as rr:
                d = json.loads(rr.read())
                print(f'  {q!r}: HTTP 200 totalResults={d.get("pageInfo",{}).get("totalResults")}')
        except urllib.error.HTTPError as e:
            print(f'  {q!r}: HTTP {e.code} {e.reason}')
        except Exception as e:
            print(f'  {q!r}: EXC {type(e).__name__}: {e}')
else:
    print('  no YouTube key found in .env files')

print()
print('=' * 70)
print('BRAND_SERIES STRUCTURAL COVERAGE')
print('=' * 70)
tsrc = (BASE / 'scripts' / 'topic_priority_v2.py').read_text()
m = re.search(r'BRAND_SERIES\s*=\s*\{', tsrc)
if m:
    i = m.end() - 1; depth = 0
    for j in range(i, len(tsrc)):
        if tsrc[j] == '{': depth += 1
        elif tsrc[j] == '}':
            depth -= 1
            if depth == 0: break
    bs = tsrc[i:j+1]
    for b, mdl in CAND:
        key2 = b.split('-')[0]
        mb = re.search(r"'" + re.escape(key2) + r"'\s*:\s*\[(.*?)\]", bs, re.S)
        print(f'  {b}: in BRAND_SERIES =', bool(mb))
        if mb: print('      models:', mb.group(1).replace('\n', ' ')[:200])
