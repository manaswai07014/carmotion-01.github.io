"""Read-only audit v3 for topic_priority_v2 — 2026-12-18.
v3 fixes: (a) drop single-character model tokens ('s' in 'Model S'),
(b) JSON-safe serialisation, (c) live YouTube probe for every top-band
candidate with no measured total.
NO production code modified. NO save_today_to_history(). NO LLM/API mutation.
"""
import json, re, pathlib, urllib.request, urllib.parse, urllib.error, ssl, importlib.util, sys

BASE = pathlib.Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
spec = importlib.util.spec_from_file_location('tpv2', BASE / 'scripts/topic_priority_v2.py')
tpv2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(tpv2)
BRAND_SERIES = tpv2.BRAND_SERIES

def tokens(text):
    return set(re.sub(r'[^a-z0-9]+', ' ', text.lower()).split())

# ---------- 1. TREND ----------
trend_txt = (BASE / 'agent-meta/trend-report.md').read_text(encoding='utf-8')
rss, in_rss = {}, False
for line in trend_txt.splitlines():
    if line.startswith('### Full RSS v3 Ranking'): in_rss = True; continue
    if in_rss:
        m = re.match(r'^- ([^:]+):\s*(\d+)\s', line)
        if m: rss[m.group(1).strip()] = int(m.group(2))
        elif line.startswith('###') or line.startswith('---'): break
MODEL_ALIASES = {'tesla model 3': ('Tesla','Model 3'), 'porsche 911': ('Porsche','911'),
    'bmw m3': ('BMW','M3'), 'gr supra': ('Toyota','GR Supra'), 'toyota supra': ('Toyota','Supra'),
    'honda nsx': ('Honda','NSX'), 'mazda rx-7': ('Mazda','RX-7'),
    'nissan gt-r': ('Nissan','GT-R R35'), 'gtr r35': ('Nissan','GT-R R35')}
BRAND_KW = {'mercedes amg': 'Mercedes', 'lamborghini': 'Lamborghini', 'ferrari': 'Ferrari'}
trend_map, synthetic = {}, {}
for kw, score in rss.items():
    k = kw.lower()
    if k in MODEL_ALIASES: trend_map[MODEL_ALIASES[k]] = score
    elif k in BRAND_KW:
        for m in BRAND_SERIES[BRAND_KW[k]]: trend_map[(BRAND_KW[k], m)] = score
    else: synthetic[kw] = score

# ---------- 2. NEWS ----------
brief = (BASE / 'agent-meta/daily-brief.md').read_text(encoding='utf-8')
items = []
for m in re.finditer(r'^\*\*(\d+)\.\s*(?:\[([^\]]+)\])?\s*(.+?)\*\*\s*$', brief, re.M):
    idx, src, title = int(m.group(1)), (m.group(2) or ''), m.group(3).strip()
    um = re.search(r'^🔗\s*(\S+)', brief[m.end():], re.M)
    url = um.group(1) if um else ''
    items.append({'idx': idx, 'src': src, 'title': title, 'url': url,
                  'tok': sorted(tokens(title + ' ' + url))})
GENERIC = {'model','series','car','evo','edition','special'}
def model_match(brand, model, itok):
    btoks, mtoks = tokens(brand), re.findall(r'[a-z0-9]+', model.lower())
    alpha = [t for t in mtoks if t not in GENERIC and not t.isdigit() and len(t) > 1]
    nums = [t for t in mtoks if t.isdigit()]
    brand_ok = bool(btoks & set(itok))
    phrase_ok = all(t in itok for t in mtoks)
    if 'model' in mtoks and not alpha: return phrase_ok and brand_ok
    if alpha: return brand_ok and all(t in itok for t in alpha)
    if nums: return brand_ok and all(t in itok for t in nums)
    return phrase_ok
def news_hits(brand, model):
    return [it['idx'] for it in items if model_match(brand, model, it['tok'])]
brand_hits = {b: [it['idx'] for it in items if tokens(b) & set(it['tok'])] for b in BRAND_SERIES}
def prod_news_hits(brand, model):
    return sum(1 for it in items if model.lower() in (it['title']+' '+it['url']).lower()
               or brand.lower() in (it['title']+' '+it['url']).lower())

# ---------- 3. BLUE OCEAN ----------
comp = (BASE / 'agent-meta/competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
live = {}
for line in comp.splitlines():
    m = re.match(r'^\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m:
        nm = m.group(1).strip()
        if nm.lower() in ('brand','channel') or nm.startswith('---'): continue
        live[nm.lower()] = int(m.group(2)) + int(m.group(3))
for k in ('@kizzombie','@motomorfosis'): live.pop(k, None)
recent_brands, ew = set(), False
for line in comp.splitlines():
    if line.startswith('## 🚨 Early Warning'): ew = True; continue
    if ew and line.startswith('## '): ew = False
    if ew and line.strip().startswith('•'):
        for b in BRAND_SERIES:
            if tokens(b) & tokens(line): recent_brands.add(b)
cache = json.loads((BASE / 'agent-meta/competitor-cache.json').read_text(encoding='utf-8'))
cache_counts, cache_total = {}, 0
for chan, block in cache.items():
    if not isinstance(block, dict): continue
    vids = block.get('videos') or []
    cache_total += len(vids)
    for b in BRAND_SERIES:
        n = sum(1 for v in vids if tokens(b) & tokens(str(v.get('title',''))))
        if n: cache_counts[b] = cache_counts.get(b,0)+n
def blue_pts(brand):
    if brand.lower() in live: return live[brand.lower()], 'LIVE'
    if brand in cache_counts: return cache_counts[brand], 'cache'
    return None, 'UNKNOWN'

# ---------- 4. WIKI 3-layer ----------
SERIES = BASE / 'wiki/series'
NODE_RE = re.compile(r'(?:^|\n)\s*(?:##\s*)?(?:🅿️\s*)?(?:Node\s+|#\s*)(\d+)\s*:')
def node_count(txt): return len({m.group(1) for m in NODE_RE.finditer(txt)})
def find_pages(brand, model):
    bdir = SERIES / brand.lower().replace(' ','-')
    if not bdir.exists(): bdir = SERIES / brand.lower().replace(' ','_')
    if not bdir.exists(): return []
    mt = [t for t in re.findall(r'[a-z0-9]+', model.lower()) if t not in GENERIC]
    out = []
    for f in bdir.rglob('*.md'):
        st = set(re.sub(r'[^a-z0-9]+',' ', f.stem.lower()).split())
        if (mt and all(t in st for t in mt)) or model.lower() in f.stem.lower(): out.append(f)
    return out
sg_spec = importlib.util.spec_from_file_location('sg', BASE/'scripts/script_generator.py')
sg = importlib.util.module_from_spec(sg_spec)
try: sg_spec.loader.exec_module(sg)
except Exception as e: sg = None; print('sg import failed:', e)

# ---------- 5. YT ----------
def parse_yt(path):
    best, cur = {}, None
    for line in path.read_text(encoding='utf-8', errors='replace').splitlines():
        h = re.match(r'^### .*?([A-Za-z0-9&\-\.]+)\s+([A-Za-z0-9&\-\.\s]+?)\s*$', line.strip())
        if h: cur = (h.group(1).strip(), h.group(2).strip()); continue
        y = re.search(r'\*\*YT Search:\*\*\s*([\d,]+)\s*results', line)
        if y and cur:
            v = int(y.group(1).replace(',',''))
            if v > best.get(cur,(0,None))[0]: best[cur] = (v, path.name)
    return best
prior = {}
for p in sorted((BASE/'exports/topic-priority').glob('priority-*.md')):
    for k,(v,src) in parse_yt(p).items():
        if v > prior.get(k,(0,None))[0]: prior[k] = (v, src)
today = {k: v for k,(v,src) in parse_yt(BASE/'exports/topic-priority/latest-report.md').items()}
def yt_probe(q):
    key = tpv2.load_api_key()
    if not key: return ('NOKEY', 0)
    url = ('https://www.googleapis.com/youtube/v3/search?part=snippet&maxResults=1&q='
           + urllib.parse.quote(q) + '&key=' + key)
    ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
            return ('200', json.loads(r.read()).get('pageInfo',{}).get('totalResults',0))
    except urllib.error.HTTPError as e: return (f'HTTP{e.code}', 0)
    except Exception as e: return (type(e).__name__, 0)

# ---------- 6. Score ----------
rows = []
for brand, models in BRAND_SERIES.items():
    for model in models:
        t = trend_map.get((brand,model), 0)
        hits = news_hits(brand, model)
        gap, gsrc = blue_pts(brand)
        blue = 0 if gap is None else (20 if gap<=2 else 15 if gap<=5 else 10 if gap<=15 else 3)
        key = (brand,model)
        yt = today.get(key) or prior.get(key,(0,None))[0]
        yt_src = 'today' if key in today else ('prior' if key in prior else 'none')
        trend_pts = min(t*0.35,35); news_pts = min(len(hits)*7,20)
        yt_pts = min(yt*0.02,25) if yt else 0
        rec = -10 if brand in recent_brands else 0
        pages = [{'path': str(f.relative_to(BASE)), 'bytes': f.stat().st_size,
                  'nodes': node_count(f.read_text(encoding='utf-8', errors='replace'))}
                 for f in find_pages(brand, model)]
        gen = None
        if sg is not None and hasattr(sg,'read_series_page'):
            try:
                r = sg.read_series_page(brand, model)
                gen = {'nodes': len((r or {}).get('nodes',[]) or []),
                       'file': str((r or {}).get('path','') or (r or {}).get('file',''))}
            except Exception as e: gen = {'error': str(e)}
        rows.append({'brand':brand,'model':model,
                     'total': round(trend_pts+yt_pts+news_pts+blue+rec,1),
                     'trend_raw':t,'trend_pts':round(trend_pts,1),'yt':yt,'yt_src':yt_src,
                     'yt_pts':yt_pts,'news_hits':hits,'news_pts':news_pts,
                     'prod_news_hits':prod_news_hits(brand,model),'gap':gap,'gap_src':gsrc,
                     'blue':blue,'recency':rec,'pages':pages,'gen':gen})
rows.sort(key=lambda r: (-r['total'], -r['trend_raw'], -len(r['news_hits']), -r['blue']))

# live YT probes for unmeasured top-band candidates
probed = {}
print('=== YT live probes (unmeasured top-band) ===')
for r in rows[:20]:
    if r['yt_src'] == 'none':
        res = yt_probe(f"{r['brand']} {r['model']} evolution")
        probed[f"{r['brand']} {r['model']}"] = res
        print(f"  {r['brand']} {r['model']}: {res}")
        if res[0] == '200':
            r['yt']=res[1]; r['yt_src']='live-probe'; r['yt_pts']=min(res[1]*0.02,25)
            r['total']=round(r['trend_pts']+r['yt_pts']+r['news_pts']+r['blue']+r['recency'],1)
        else:
            print('  QUOTA/ERROR — remaining unmeasured candidates stay at 0 YT pts (flagged)')
            break
rows.sort(key=lambda r: (-r['total'], -r['trend_raw'], -len(r['news_hits']), -r['blue']))

print('=== TOP 15 CORRECTED ===')
for i,r in enumerate(rows[:15],1):
    pages = '; '.join(f"{p['path']}({p['bytes']}B,{p['nodes']}n)" for p in r['pages']) or 'NO PAGE'
    gen = r['gen']; g = (f"nodes={gen.get('nodes')}" if gen and 'nodes' in gen else f"ERR {gen.get('error')}")
    print(f"{i:2d}. {r['brand']} {r['model']} | {r['total']} | trend={r['trend_raw']} yt={r['yt']}({r['yt_src']}) "
          f"news={r['news_hits']}(prod={r['prod_news_hits']}) gap={r['gap']}({r['gap_src']}) blue={r['blue']} "
          f"| {pages} | gen:{g}")

print('=== JUST OUTSIDE (16-20) ===')
for i,r in enumerate(rows[15:20],16):
    print(f"{i:2d}. {r['brand']} {r['model']} | {r['total']} | trend={r['trend_raw']} yt={r['yt']}({r['yt_src']}) news={r['news_hits']} gap={r['gap']}({r['gap_src']})")

print('=== BRAND-level news hits today ===')
for b,h in brand_hits.items():
    if h: print(f'  {b}: {h}')
print('=== AUDI TT production false-positive detail ===')
for it in items:
    if 'tt' in it['title'].lower() or 'tt' in it['url'].lower():
        print(f"  #{it['idx']:02d} {it['title'][:70]}")

awi_spec = importlib.util.spec_from_file_location('awi', BASE/'scripts/auto_wiki_ingestion.py')
awi = importlib.util.module_from_spec(awi_spec); awi_spec.loader.exec_module(awi)
print('=== brand_exists / cooldown ===')
seen=set()
for r in rows[:15]:
    if r['brand'] in seen: continue
    seen.add(r['brand'])
    print(f"  {r['brand']}: brand_exists={awi.brand_exists(r['brand'])} cooldown_ok={awi.is_cooldown_ok(r['brand'])}")

sfiles=list(SERIES.rglob('*.md')); sfiles_nodes=sum(1 for f in sfiles if node_count(f.read_text(encoding='utf-8',errors='replace')))
gfiles=list((BASE/'wiki/generations').rglob('*.md')); gfiles_nodes=sum(1 for f in gfiles if node_count(f.read_text(encoding='utf-8',errors='replace')))
print(f'=== wiki/series: {len(sfiles)} files, {sfiles_nodes} with nodes | wiki/generations: {len(gfiles)} files, {gfiles_nodes} with nodes ===')

(BASE/'agent-meta/topic_priority_audit_2026-12-18.json').write_text(
    json.dumps({'rss':rss,'synthetic':synthetic,'live':live,'cache_total':cache_total,
                'cache_counts':cache_counts,'recent_brands':sorted(recent_brands),
                'items':items,'brand_hits':brand_hits,'yt_probes':probed,'rows':rows},
               ensure_ascii=False, indent=1), encoding='utf-8')
print('WROTE agent-meta/topic_priority_audit_2026-12-18.json')
