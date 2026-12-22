#!/usr/bin/env python3
"""Topic Priority V2 — FINAL corrected ranking (2026-12-09).
Adds live YouTube probe for candidates missing from today's report (quota-aware, 429-detected).
Adds Wikipedia infobox verification with correct page titles + retry/backoff.
Read-only. Production code NOT modified.
"""
import re, sys, json, ssl, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

TREND_TXT = (BASE / 'agent-meta' / 'trend-report.md').read_text()
BRIEF_TXT = (BASE / 'agent-meta' / 'daily-brief.md').read_text()
COMP_TXT = (BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md').read_text()
CACHE = BASE / 'agent-meta' / 'competitor-cache.json'

# ---------------- trend ----------------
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
pool = []; BRANDS = {}
for mb in re.finditer(r"'([^']+)'\s*:\s*\[(.*?)\]", bs, re.S):
    brand = mb.group(1); models = re.findall(r"'([^']+)'", mb.group(2))
    BRANDS[brand] = models
    for mdl in models: pool.append((brand, mdl))

GENERIC = {'amg','gt','model','series','racing','one','superfast','italia','evo','r','type','spyder','supra'}
BT = {b: set(t for t in re.split(r'[\s\-]+', b.lower()) if t) for b in BRANDS}

def trend_for(brand, model, table):
    bl = brand.lower(); ml = model.lower()
    mtoks = set(t for t in re.split(r'[\s\-]+', ml) if t)
    best = (0, None)
    for kw, v in table.items():
        kl = kw.lower(); ktoks = set(t for t in re.split(r'[\s\-]+', kl) if t)
        if not (bl in kl or kl in bl):
            if not (ktoks & mtoks): continue
        mspec = ktoks - BT.get(brand, set()) - GENERIC
        if not mspec:
            cand = (v, kw)
        else:
            distinctive = {t for t in mspec if len(t) >= 3}
            if distinctive and (distinctive & mtoks): cand = (v, kw)
            elif not distinctive and mspec and mspec <= mtoks: cand = (v, kw)
            else: continue
        if cand[0] > best[0]: best = cand
    return best

# ---------------- news ----------------
items = re.findall(r'\*\*(\d+)\.\s+\[([^\]]+)\]\s+(.+?)\*\*(.*?)(?=\n\*\*\d+\.|\Z)', BRIEF_TXT, re.S)
titles = [(n, s, t.strip()) for n, s, t, r in items]
SHARED = {'718': 'boxster'}
NG = {'amg','gt','model','series','racing','one','superfast','italia','evo','type','spyder','r','the','all'}
def news_hits(brand, model):
    toks = [t for t in re.split(r'[\s\-]+', model.lower()) if t and t not in NG and len(t) > 1]
    out = []
    for n, s, t in titles:
        tl = t.lower(); matched = []
        for tok in toks:
            if re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', tl):
                owner = SHARED.get(tok)
                if owner and owner not in model.lower(): continue
                matched.append(tok)
        if matched: out.append((n, s, t[:100], matched))
    return out

# ---------------- blue ocean ----------------
live = {}
for line in COMP_TXT.splitlines():
    mm = re.match(r'\|\s*([A-Za-z\- ]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if mm:
        nm = mm.group(1).strip().lower()
        if nm in ('brand','channel','----'): continue
        live[nm] = int(mm.group(2)) + int(mm.group(3))
cache_brand = {}
try:
    cd = json.loads(CACHE.read_text())
    for ch, block in cd.items():
        if not isinstance(block, dict): continue
        for v in block.get('videos', []):
            t = (v.get('title') or '').lower()
            for b in ['audi','tesla','ford','mazda','volkswagen','dodge','chevrolet','jeep','subaru']:
                if b in t: cache_brand[b] = cache_brand.get(b,0)+1
except Exception: pass
def brand_gap(brand):
    b = brand.lower()
    if b in live: return live[b], 'LIVE'
    for k,v in live.items():
        if k.replace('-',' ')==b or k.replace(' ','-')==b: return v,'LIVE'
    if b in cache_brand: return cache_brand[b], 'cache'
    return None, 'UNKNOWN'
def blue_pts(g):
    if g is None: return 10
    if g<=2: return 20
    if g<=5: return 15
    if g<=15: return 10
    return 3

# ---------------- wiki / generator ----------------
allf = list(WIKI.rglob('*.md'))
def node_count(txt):
    c = len(re.findall(r'Node\s+\d+\s*:', txt)); c += len(re.findall(r'#\d+\s*:', txt))
    c += len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M)); return c
nodes_by_file = {f: node_count(f.read_text()) for f in allf}
def wiki_pages(brand, model):
    slug = model.lower().replace(' ','_').replace('-','_'); base = brand.lower().replace(' ','-')
    out = []
    for f in allf:
        rel = str(f.relative_to(WIKI)).lower(); st = f.stem.lower()
        if slug in rel or slug in st or st.replace('_',' ')==model.lower():
            if rel.split('/')[0]==base or rel.split('/')[0].startswith(base.split('-')[0]): out.append(f)
    return out
_orig = Path.read_text; reads=[]
def traced(self,*a,**k):
    try: reads.append(str(self))
    except Exception: pass
    return _orig(self,*a,**k)
def gen_probe(brand, model):
    reads.clear(); Path.read_text = traced
    try: r = sg.read_series_page(brand, model)
    except Exception: r = None
    finally: Path.read_text = _orig
    src = next((x for x in reads if 'wiki/series' in x), None)
    if r is None: return 0, None, None, None
    return len(r.get('nodes') or []), (src.replace(str(BASE)+'/','') if src else None), r.get('production'), r.get('engine')

rec_brands = set()
for line in COMP_TXT.splitlines():
    if '•' in line and re.search(r'\(\d{4}-\d{2}-\d{2}\)', line):
        tl = line.lower()
        for b in list(live.keys())+['ford','chevrolet','dodge']:
            if b in tl: rec_brands.add(b)

# ---------------- YT: today report + history ----------------
def parse_yt(path):
    d = {}; cur=None
    for line in Path(path).read_text().splitlines():
        h = re.match(r'###\s+\S+\s+(.+?)\s*$', line)
        if h: cur = h.group(1).strip().lower()
        y = re.search(r'\*\*YT Search:\*\*\s*(\d+)\s+results', line)
        if y and cur: d[cur] = int(y.group(1))
    return d
yt_today = parse_yt(BASE/'exports/topic-priority/priority-2026-12-09.md')
yt_hist = {}
for p in sorted((BASE/'exports/topic-priority').glob('priority-*.md')):
    for k,v in parse_yt(p).items(): yt_hist[k] = max(yt_hist.get(k,0), v)

# ---------------- live YT probe (quota-aware) ----------------
KEY = None
for envp in [BASE/'.env', Path('/home/hermes/.hermes/.env')]:
    if envp.exists():
        for line in envp.read_text().splitlines():
            if line.startswith('GOOGLE_API_KEY') or ('YOUTUBE' in line.upper() and 'KEY' in line.upper()):
                if '=' in line:
                    val = line.split('=',1)[1].strip().strip('"').strip("'")
                    if len(val) > 20 and 'KEY' in line.upper() or line.startswith('GOOGLE_API_KEY'):
                        KEY = val; break
    if KEY: break
if KEY is None:
    import topic_priority_v2 as tp
    KEY = tp.GOOGLE_API_KEY if hasattr(tp,'GOOGLE_API_KEY') else None
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
def yt_probe(q):
    u = 'https://www.googleapis.com/youtube/v3/search?' + urllib.parse.urlencode(
        {'part':'snippet','q':q,'type':'video','maxResults':1,'key':KEY})
    try:
        rq = urllib.request.Request(u, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(rq, timeout=15, context=CTX) as rr:
            d = json.loads(rr.read()); return int(d.get('pageInfo',{}).get('totalResults',0)), '200'
    except urllib.error.HTTPError as e:
        return 0, f'HTTP {e.code}'
    except Exception as e:
        return 0, type(e).__name__

PROBE = ['Tesla Model 3','Tesla Model S','Bugatti Chiron','Bugatti Divo','Bugatti Veyron',
         'McLaren 570S','McLaren 600LT','McLaren 720S','Mercedes AMG GT','Mercedes C63 AMG',
         'Mercedes E63 AMG','Mercedes SLS AMG','Aston Martin DB11','Bentley Continental GT',
         'Maserati MC20','Rolls-Royce Spectre','Ferrari 458 Italia','Ferrari 488 GTB',
         'Porsche 911','Honda NSX','Toyota Supra','Nissan GT-R R35']
yt_live = {}
print('LIVE YT PROBE:')
for mdl in PROBE:
    brand = mdl.split()[0]
    for b in BRANDS:
        if mdl.lower().startswith(b.lower()): brand = b; break
    q = f'{brand} {mdl} evolution'
    tot, st = yt_probe(q)
    yt_live[mdl.lower()] = (tot, st)
    print(f'   {q!r}: total={tot} [{st}]')
    if '429' in st: break
    time.sleep(0.25)

# ---------------- build rows ----------------
rows = []
for brand, model in pool:
    rtv,rkw = trend_for(brand, model, rss_v3)
    ptv,pkw = trend_for(brand, model, pyr)
    mh = news_hits(brand, model)
    gap,gsrc = brand_gap(brand)
    gn,gsrcf,gprod,geng = gen_probe(brand, model)
    pages = wiki_pages(brand, model)
    key = f'{brand} {model}'.lower()
    ytv, ysrc = yt_today.get(key), 'report-today'
    if ytv is None:
        ytv = yt_hist.get(key); ysrc = 'report-hist'
    if ytv is None and key in yt_live:
        ytv = yt_live[key][0]; ysrc = 'live-probe'
    rows.append(dict(brand=brand, model=model, rss_tv=rtv, rss_kw=rkw, pyr_tv=ptv, pyr_kw=pkw,
                     news=len(mh), news_hits=mh, gap=gap, gsrc=gsrc, blue=blue_pts(gap),
                     gen_nodes=gn, gen_src=gsrcf, gen_prod=gprod, gen_eng=geng,
                     wiki_pages=[(p.relative_to(WIKI), p.stat().st_size, nodes_by_file[p]) for p in pages],
                     yt=ytv, yt_src=ysrc))

def rank(basis):
    out=[]
    for r in rows:
        tv = r['rss_tv'] if basis=='rss' else r['pyr_tv']
        t=min(tv*0.35,35); y=min((r['yt'] or 0)*0.02,25); n=min(r['news']*7,20)
        rec=-10 if r['brand'].lower() in rec_brands else 0
        rr=dict(r); rr.update(trend_pts=round(t,1), yt_pts=round(y,1), news_pts=round(n,1), rec=rec,
                              total=round(t+y+n+r['blue']+rec,1),
                              trend_kw=r['rss_kw'] if basis=='rss' else r['pyr_kw'], trend_v=tv)
        out.append(rr)
    out.sort(key=lambda x:(-x['total'], x['brand'], x['model']))
    return out

for basis in ('rss','pyr'):
    sc = rank(basis)
    print()
    print('='*104)
    print(f'FINAL CORRECTED TOP 10 — basis={basis}')
    print('='*104)
    for i,r in enumerate(sc[:10],1):
        wp = ', '.join(f'{p[0]}({p[1]}B,n={p[2]})' for p in r['wiki_pages']) or 'NONE'
        print(f"{i:2d}. {r['brand']} {r['model']:14s} T={r['total']:5.1f} | trend={r['trend_pts']:4.1f}(kw={r['trend_kw']} v={r['trend_v']}) yt={r['yt_pts']:4.1f}(n={r['yt']},{r['yt_src']}) news={r['news_pts']:4.1f}(h={r['news']}) blue={r['blue']:2d}(gap={r['gap']},{r['gsrc']}) rec={r['rec']}")
        print(f"     wiki: {wp}")
        print(f"     gen : nodes={r['gen_nodes']} src={r['gen_src']} prod={r['gen_prod']} eng={r['gen_eng']}")
        for h in r['news_hits']: print(f"     news#{h[0]} [{h[1]}] {h[2]} tok={h[3]}")
    if basis=='rss': RSS=sc
    else: PYR=sc

print()
print('='*104)
print('TOP 8 WITHIN-OUT (rss basis)')
print('='*104)
for i,r in enumerate(RSS[8:16],9):
    print(f"{i:2d}. {r['brand']} {r['model']:14s} T={r['total']:5.1f} trend_kw={r['trend_kw']} news={r['news']} blue={r['blue']} gen_nodes={r['gen_nodes']}")

print()
print('='*104)
print('WIKIPEDIA INFBOX VERIFICATION (with retry/backoff)')
print('='*104)
def wikitext(title, tries=3):
    for a in range(tries):
        url = ('https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions'
               '&rvslots=main&rvprop=content&titles=' + urllib.parse.quote(title))
        rq = urllib.request.Request(url, headers={'User-Agent':'CarEvolutionAudit/1.0'})
        try:
            with urllib.request.urlopen(rq, timeout=25, context=CTX) as rr:
                d = json.loads(rr.read())
            for pid,p in d.get('query',{}).get('pages',{}).items():
                if pid=='-1' or 'missing' in p: return None
                try: return p['revisions'][0]['slots']['main']['*']
                except Exception: return None
        except urllib.error.HTTPError as e:
            if e.code==429:
                print(f'   (429 on {title}, backoff {3*(a+1)}s)'); time.sleep(3*(a+1)); continue
            return None
        except Exception:
            time.sleep(2)
    return None
def field(txt,name):
    if not txt: return None
    m = re.search(r'\|\s*'+re.escape(name)+r'\s*=\s*([^\n|]+)', txt)
    return m.group(1).strip() if m else None
def power_text(txt):
    if not txt: return None
    m = re.search(r'\|\s*power\s*=\s*(.{{0,400}})', txt, re.S)
    if not m: return None
    return re.sub(r'<[^>]+>','',m.group(1)).replace('\n',' ')[:260]
WIKI_CHECK = [
    ('Ferrari 458',        ['Ferrari_458']),
    ('Ferrari 488 GTB',    ['Ferrari_488','Ferrari_488_GTB']),
    ('Ferrari F40',        ['Ferrari_F40']),
    ('Ferrari LaFerrari',  ['LaFerrari','Ferrari_LaFerrari']),
    ('Ferrari 812 SF',     ['Ferrari_812_Superfast']),
    ('Ferrari 308 GTB',    ['Ferrari_308_GTB']),
    ('Mercedes-AMG GT',    ['Mercedes-AMG_GT']),
    ('Mercedes-AMG C63',   ['Mercedes-AMG_C63','Mercedes-Benz_C-Class']),
    ('Mercedes-AMG E63',   ['Mercedes-AMG_E63','Mercedes-Benz_E-Class']),
    ('McLaren 720S',       ['McLaren_720S']),
    ('McLaren 570S',       ['McLaren_570S']),
    ('McLaren 600LT',      ['McLaren_600LT']),
    ('Bugatti Chiron',     ['Bugatti_Chiron']),
    ('Bugatti Veyron',     ['Bugatti_Veyron']),
    ('Tesla Model S',      ['Tesla_Model_S']),
    ('Porsche 911',        ['Porsche_911']),
]
for label, titles in WIKI_CHECK:
    txt=None; used=None
    for t in titles:
        txt = wikitext(t)
        if txt: used=t; break
        time.sleep(0.6)
    if not txt:
        print(f'  {label:18s} -> NO WIKIPEDIA PAGE for {titles}'); continue
    print(f'  {label:18s} [{used}]')
    print(f'      production = {field(txt,"production")}')
    print(f'      engine     = {field(txt,"engine")}')
    print(f'      power      = {power_text(txt)}')
    time.sleep(0.6)
