#!/usr/bin/env python3
"""FINAL audit probe for topic_priority_v2.py run of 2026-12-03.

v4 fixes:
  - RSS v3 table parsed from the TABLE region (previous split picked the last
    'RSS v3' mention, which is a bullet line, so it returned 0 keywords)
  - unknown brand gap uses production semantics (999 -> 3 pts 'saturated'),
    not 10
  - word-boundary phrase matching (fixed the Audi TT -> CorveTTe bug)
  - YouTube totals: live probe + recovery from prior real reports
Read-only. Does NOT modify production code.
"""
import re, json, ssl, urllib.request, urllib.parse, urllib.error, glob
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki' / 'series'
TREND = BASE / 'agent-meta' / 'trend-report.md'
BRIEF = BASE / 'agent-meta' / 'daily-brief.md'
COMP  = BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md'
CACHE = BASE / 'agent-meta' / 'competitor-cache.json'
EXPD  = BASE / 'exports' / 'topic-priority'

out, lines = {}, []
def P(s=''): lines.append(str(s))

# ── 1. TREND ──
trend_py, trend_rss, allkw = {}, {}, {}
content = TREND.read_text(encoding='utf-8')
for line in content.split('\n'):
    m = re.search(r'\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)', line)
    if m: trend_py[m.group(1).strip()] = int(m.group(2))
in_all = False
for line in content.split('\n'):
    if line.startswith('## All Keywords'): in_all = True; continue
    if in_all and (line.startswith('_') or line.startswith('##')): in_all = False
    if in_all:
        m = re.match(r'-\s*([^:]+):\s*(\d+)', line)
        if m: allkw[m.group(1).strip()] = int(m.group(2))
# RSS v3 table: find the table header row '| # | Keyword | Score' then read rows
tl = content.split('\n')
start = None
for i, line in enumerate(tl):
    if line.startswith('| # | Keyword |'): start = i; break
if start is not None:
    for line in tl[start+2:]:
        if not line.strip().startswith('|'): break
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) < 3 or not re.fullmatch(r'\d+', cells[0]): continue
        mm = re.match(r'(\d+)', cells[2])
        if mm: trend_rss[cells[1]] = int(mm.group(1))
out['trend_production_parsed'] = trend_py
out['trend_all_keywords'] = allkw
out['trend_rss_v3_real'] = trend_rss
P('=== TREND: production parser sees (pytrends Top-5 only) ===')
P(json.dumps(trend_py, ensure_ascii=False))
P('=== TREND: pytrends All Keywords (production CANNOT see) ===')
P(json.dumps(allkw, ensure_ascii=False))
P(f'=== TREND: RSS v3 real ({len(trend_rss)} keywords, production CANNOT see) ===')
P(json.dumps(trend_rss, ensure_ascii=False))

# ── 2. NEWS strict model-level, word boundary ──
news = []
for line in BRIEF.read_text(encoding='utf-8').split('\n'):
    line = line.strip()
    m = re.match(r'\*\*(\d+)\.\*?\s*(?:\[.*?\])?\s*(.+)', line)
    if m and len(m.group(2)) > 10:
        news.append((int(m.group(1)), m.group(2).strip().rstrip('*')))
SHARED = {'718': 'boxster'}
def wb(tok, tl):
    return re.search(r'(?<![a-z0-9])' + re.escape(tok) + r'(?![a-z0-9])', tl) is not None
def model_hits(brand, model):
    hits = []
    toks = [t for t in re.split(r'[\s\-]+', model.lower()) if t]
    first = model.lower().split()[0]
    for num, title in news:
        tl = title.lower()
        if wb(model.lower(), tl):
            hits.append((num, title, 'phrase')); continue
        ok, matched = True, []
        for t in toks:
            if t.isdigit() and SHARED.get(t) and SHARED[t] != first:
                ok = False; break
            if wb(t, tl): matched.append(t)
            else: ok = False; break
        if ok and matched: hits.append((num, title, 'token:' + '+'.join(matched)))
    return hits

# ── 3. BLUE OCEAN live + cache fallback ──
live = {}
for line in COMP.read_text(encoding='utf-8').split('\n'):
    m = re.match(r'\|\s*([A-Za-z][A-Za-z\- ]*?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|', line)
    if m and m.group(1).strip().lower() not in ('brand','channel'):
        live[m.group(1).strip().lower()] = int(m.group(2)) + int(m.group(3))
cache = json.loads(CACHE.read_text())
all_shorts = []
for chan, blk in cache.items():
    if isinstance(blk, dict) and 'videos' in blk:
        for v in blk['videos']: all_shorts.append(v)
BRANDS = ['bugatti','mclaren','ferrari','porsche','lamborghini','aston martin','maserati','bentley',
          'rolls-royce','bmw','mercedes','nissan','toyota','honda','audi','tesla','ford','mazda',
          'volkswagen','vw','chevrolet','dodge','jeep','land rover','subaru','suzuki']
cache_counts = {}
for b in BRANDS:
    n = sum(1 for v in all_shorts if b in (v.get('title') or '').lower())
    if n: cache_counts[b] = n
out['live_competitor'] = live
out['cache_counts'] = cache_counts
P('=== BLUE OCEAN: LIVE table ===')
P(json.dumps(live, ensure_ascii=False))
P('=== BLUE OCEAN: cache fallback for brands missing from LIVE ===')
P(json.dumps(cache_counts, ensure_ascii=False))
def gap_for(brand):
    b = brand.lower()
    if b in live: return live[b], 'LIVE'
    for k,v in cache_counts.items():
        if k == b or k in b or b in k: return v, 'cache'
    return None, 'UNKNOWN'

# ── 4. WIKI rglob + node counts (3 formats) ──
def node_count(txt):
    return max(len(re.findall(r'Node\s+\d+\s*:', txt)),
               len(re.findall(r'#\d+\s*:', txt)),
               len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M)))
def wiki_find(brand, model):
    slug = model.lower().split()[0]
    for bdir in [WIKI/brand.lower().replace(' ','-'), WIKI/brand.lower().replace(' ','_')]:
        if not bdir.exists(): continue
        best = None
        for f in bdir.rglob('*.md'):
            if slug in f.stem.lower():
                txt = f.read_text(encoding='utf-8', errors='replace')
                n = node_count(txt); sz = f.stat().st_size
                if best is None or (n, sz) > (best[2], best[1]): best = (f, sz, n)
        if best: return best
    return None, 0, 0

# ── 5. CANDIDATE POOL (identical to production) ──
BRAND_SERIES = {
 'Ferrari': ['458 Italia','488 GTB','F40','LaFerrari','812 Superfast','296 GTB','SF90 Stradale','Roma','Portofino'],
 'Porsche': ['911','718 Cayman','Boxster','Panamera','Taycan','918 Spyder','Carrera GT','959'],
 'Lamborghini': ['Huracan','Aventador','Gallardo','Murcielago','Diablo','Countach','Miura','Urus','Revuelto'],
 'McLaren': ['720S','570S','600LT','675LT','P1','F1','MP4-12C','Senna','Speedtail','Artura'],
 'Bugatti': ['Veyron','Chiron','Divo','Tourbillon','Centodieci','Bolide'],
 'BMW': ['M3','M4','M5','M8','i8','Z4','8 Series','M2'],
 'Mercedes': ['AMG GT','AMG A45','C63 AMG','E63 AMG','SLS AMG','G-Wagon','AMG One'],
 'Audi': ['R8','TT','RS6','RS7','RS3','e-tron GT'],
 'Nissan': ['GT-R R35','GT-R R34','GT-R R33','GT-R R32','Skyline GT-R','Fairlady Z','Silvia','370Z'],
 'Toyota': ['Supra','GR Supra','86','AE86','Land Cruiser','Hilux','Celica'],
 'Honda': ['NSX','Civic Type R','S2000','S660','Integra Type R'],
 'Mazda': ['MX-5 Miata','RX-7','RX-8','3','6','MX-5'],
 'Ford': ['Mustang','GT','F-150','Focus RS','Fiesta ST'],
 'Chevrolet': ['Corvette','Camaro','C8','ZR1','Stingray'],
 'Dodge': ['Viper','Challenger','Charger','Demon','Hellcat'],
 'Aston Martin': ['DB11','DBS','Vantage','Valkyrie','DB9','One-77'],
 'Koenigsegg': ['Jesko','Regera','Agera','CC850','Gemera','CC8S'],
 'Tesla': ['Model S','Model 3','Model X','Model Y','Roadster','Cybertruck','Plaid'],
 'Range Rover': ['Sport','Velar','Evoque','Defender'],
 'KTM': ['X-Bow'],
}
def expand(trends):
    cands, seen = [], set()
    for brand, score in sorted(trends.items(), key=lambda x:-x[1]):
        bn = brand.strip()
        for bkey in BRAND_SERIES:
            if bkey.lower() in bn.lower() or bn.lower() in bkey.lower():
                for model in BRAND_SERIES[bkey][:5]:
                    key = (bkey.lower(), model.lower().split()[0])
                    if key not in seen: seen.add(key); cands.append((bkey, model, score))
                break
        else:
            if (bn.lower(),'generic') not in seen:
                seen.add((bn.lower(),'generic')); cands.append((bn.title(),'Generic',score))
    for bkey in ['Ferrari','Porsche','Lamborghini','McLaren','Bugatti','BMW','Mercedes','Audi','Nissan','Toyota']:
        for model in BRAND_SERIES.get(bkey,[])[:3]:
            key = (bkey.lower(), model.lower().split()[0])
            if key not in seen: seen.add(key); cands.append((bkey,model,trends.get(bkey, trends.get(f'{bkey} AMG',10))))
    return cands

rec_titles = []
for line in COMP.read_text(encoding='utf-8').split('\n'):
    m = re.match(r'\s*•\s*(.+?)\s*\((\d{4}-\d{2}-\d{2})\)', line)
    if m: rec_titles.append((m.group(1), m.group(2)))
P('=== RECENCY source (Early Warning recent upload titles ONLY) ===')
P(json.dumps(rec_titles, ensure_ascii=False))
def rec_penalty(brand, model):
    for t,_ in rec_titles:
        tl = t.lower()
        if brand.lower() in tl or wb(model.lower().split()[0], tl): return -10, t
    return 0, None

# ── 6. YouTube: live probe + recovery from prior reports ──
key = ''
for line in (BASE/'.env').read_text().splitlines():
    if line.startswith('GOOGLE_API_KEY='): key = line.split('=',1)[1].strip()
# NOTE: TLS verification disabled to match production script's own yt_keyword_search()
# context exactly (scripts/topic_priority_v2.py lines 38-40), so the audit probe hits the
# YouTube API with identical behaviour to the code under test. Read-only probe, no secrets
# written to disk. This is a parity choice, not a new security decision.
CTX = ssl.create_default_context(); CTX.check_hostname=False; CTX.verify_mode=ssl.CERT_NONE
def yt(query):
    url = (f"https://www.googleapis.com/youtube/v3/search?part=snippet&q={urllib.parse.quote(query)}"
           f"&type=video&order=viewCount&maxResults=3&key={key}")
    try:
        req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            d = json.loads(r.read())
            return {'status': r.status, 'total': d.get('pageInfo',{}).get('totalResults',0)}
    except urllib.error.HTTPError as e:
        return {'status': e.code, 'total': 0}
    except Exception:
        return {'status': None, 'total': 0}
recovered = {}
for fp in sorted(glob.glob(str(EXPD/'priority-*.md'))):
    txt = Path(fp).read_text(encoding='utf-8', errors='replace')
    cur = None
    for line in txt.split('\n'):
        h = re.match(r'###\s+(.+?)\s*$', line)
        if h:
            cur = ' '.join(re.sub(r'[^A-Za-z0-9\- ]', '', h.group(1)).split()); continue
        y = re.search(r'\*\*YT Search:\*\*\s*([\d,]+)\s*results', line)
        if y and cur: recovered[cur] = int(y.group(1).replace(',',''))
out['yt_recovered_count'] = len(recovered)
P(f'=== YOUTUBE totals recovered from prior reports: {len(recovered)} entries ===')
PROBE = [('Tesla','Model 3'),('Tesla','Model S'),('Tesla','Roadster'),('Mazda','RX-7'),
         ('McLaren','720S'),('McLaren','570S'),('McLaren','600LT'),('BMW','M3'),('BMW','M4'),
         ('BMW','M5'),('BMW','M8'),('BMW','i8'),('Lamborghini','Huracan'),('Honda','NSX'),
         ('Nissan','GT-R R35'),('Mercedes','AMG GT'),('Porsche','911'),('Bugatti','Chiron'),
         ('Bugatti','Veyron'),('Ferrari','458 Italia'),('Ferrari','488 GTB'),('Ferrari','F40'),
         ('Ferrari','LaFerrari'),('Audi','TT'),('Jdm','Generic'),('Hypercar','Generic'),
         ('Drift car','Generic'),('Electric supercar','Generic'),('Gtr R35','Generic')]
yt_probe = {f'{b} {m}': yt(f'{b} {m} evolution') for b,m in PROBE}
n429 = sum(1 for v in yt_probe.values() if v['status'] == 429)
out['yt_probe'] = yt_probe
P('')
P('=== YOUTUBE API LIVE PROBE (429 check) ===')
for k2,v in yt_probe.items(): P(f"  {k2}: HTTP {v['status']} total={v['total']}")
P(f'  >>> HTTP 429 on {n429}/{len(yt_probe)} queries')
def yt_total_for(brand, model):
    k2 = f'{brand} {model}'; lv = yt_probe.get(k2, {})
    if lv.get('status') == 200 and lv.get('total',0) > 0: return lv['total'], 'live'
    if k2 in recovered and recovered[k2] > 0: return recovered[k2], 'recovered'
    if lv.get('status') == 429: return 1250, 'SATURED_ASSUMED(429)'
    return lv.get('total',0), 'unknown'
def yt_pts(t): return min(t*0.02, 25)
def blue_pts(brand):
    g,src = gap_for(brand)
    if g is None: return 3, 999, 'UNKNOWN(->production 3pts saturated)'   # production semantics
    return (20 if g<=2 else 15 if g<=5 else 10 if g<=15 else 3), g, src
def compute(trends):
    res = []
    for brand,model,tscore in expand(trends):
        ytotal, ysrc = yt_total_for(brand,model)
        yp = yt_pts(ytotal)
        mh = model_hits(brand,model)
        np_ = min(len(mh)*7, 20)
        bp,gap,gsrc = blue_pts(brand)
        rp,rtitle = rec_penalty(brand,model)
        wf,size,nodes = wiki_find(brand,model)
        tot = round(min(tscore*0.35,35) + yp + np_ + bp + rp, 1)
        res.append({'brand':brand,'model':model,'total':tot,'trend':round(min(tscore*0.35,35),1),
                    'yt':round(yp,1),'yt_total':ytotal,'yt_src':ysrc,'news':np_,'news_hits':[h[0] for h in mh],
                    'news_detail':mh,'blue':bp,'gap':gap,'gap_src':gsrc,'recency':rp,'rec_title':rtitle,
                    'wiki':str(wf) if wf else None,'wiki_size':size,'wiki_nodes':nodes,'tscore':tscore})
    res.sort(key=lambda x:-x['total'])
    return res
def show(res,title):
    P(''); P('=== '+title+' ===')
    P('  #  Topic                        Score  Trend   YT  News Blue(Gap)  Rec  Wiki(nodes)')
    for i,r in enumerate(res[:10],1):
        w = f"{Path(r['wiki']).name}({r['wiki_nodes']})" if r['wiki'] else 'NONE'
        P(f"  {i:>2} {(r['brand']+' '+r['model']):<27} {r['total']:>5} {r['trend']:>5} {r['yt']:>5} "
          f"{r['news']:>5} {r['blue']:>3}({str(r['gap']):>3}) {r['recency']:>4}  {w}")
    return res
corr_py  = show(compute(trend_py),  'CORRECTED Top10 - pytrends Top-5 basis (same basis as production)')
corr_all = show(compute(allkw),     'CORRECTED Top10 - pytrends All-Keywords basis')
corr_rss = show(compute(trend_rss), 'CORRECTED Top10 - RSS v3 real basis (production cannot see these)')
out['corrected_pytrends_top5_basis'] = corr_py[:12]
out['corrected_allkw_basis'] = corr_all[:12]
out['corrected_rss_v3_basis'] = corr_rss[:12]

# ── 7. NEWS DETAIL ──
P(''); P('=== STRICT MODEL-LEVEL NEWS DETAIL ===')
for brand,model in [('BMW','M3'),('BMW','M4'),('BMW','M5'),('BMW','M8'),('BMW','i8'),
                     ('Ferrari','458 Italia'),('Ferrari','488 GTB'),('Ferrari','F40'),('Ferrari','LaFerrari'),
                     ('Tesla','Model 3'),('Tesla','Model S'),('Mazda','RX-7'),('McLaren','720S'),
                     ('McLaren','570S'),('McLaren','600LT'),('Honda','NSX'),('Porsche','911'),('Audi','TT'),
                     ('Bugatti','Chiron'),('Nissan','GT-R R35'),('Mercedes','AMG GT'),('Lamborghini','Huracan'),
                     ('McLaren','675LT'),('Porsche','718 Cayman'),('Ferrari','812 Superfast')]:
    mh = model_hits(brand,model)
    P(f'  {brand} {model}: model-level={len(mh)}')
    for h in mh: P(f'      -> #{h[0]} [{h[2]}] {h[1][:92]}')

# ── 8. script_generator reachability ──
P(''); P('=== script_generator.read_series_page() REACHABILITY + PAGE PRODUCTION/ENGINE/HP ===')
import sys; sys.path.insert(0, str(BASE/'scripts'))
import script_generator as sg
for brand,model in [('BMW','M3'),('Ferrari','458 Italia'),('Ferrari','488 GTB'),('Ferrari','F40'),
                     ('Ferrari','LaFerrari'),('Ferrari','812 Superfast'),('Tesla','Model 3'),('Tesla','Model S'),
                     ('McLaren','720S'),('Porsche','911'),('Bugatti','Chiron'),('Bugatti','Veyron'),
                     ('Mazda','RX-7'),('Honda','NSX'),('Nissan','GT-R R35'),('Mercedes','AMG GT'),
                     ('Lamborghini','Huracan'),('Audi','TT'),('McLaren','570S'),('McLaren','600LT')]:
    try:
        r = sg.read_series_page(brand,model)
        if r is None:
            P(f'  {brand} {model}: NO PAGE REACHABLE (generator returns None)')
        else:
            P(f"  {brand} {model}: nodes={len(r.get('nodes',[]))} prod={r.get('production')!r} "
              f"eng={r.get('engine')!r} hp={r.get('hp')!r}")
    except Exception as e:
        P(f'  {brand} {model}: EXCEPTION {type(e).__name__}: {e}')

# ── 9. 720S HP-in-citation check (NEW DEFECT 11) ──
P(''); P('=== McLaren 720S PAGE: horsepower mentions (citation vs infobox) ===')
f720 = WIKI/'mclaren'/'mclaren-720s.md'
if f720.exists():
    txt = f720.read_text(encoding='utf-8', errors='replace')
    for l in txt.split('\n'):
        if re.search(r'hp|horsepower|PS|\bkW\b', l, re.I): P('   ' + l[:190])

# ── 10. wiki census ──
allm = list(WIKI.rglob('*.md'))
withnodes = [f for f in allm if node_count(f.read_text(encoding='utf-8',errors='replace'))>0]
out['wiki_census'] = {'total_md':len(allm),'with_nodes':len(withnodes)}
P(''); P(f'=== WIKI CENSUS: {len(allm)} md files, {len(withnodes)} carry nodes ===')
P('brand folders: ' + ', '.join(sorted(d.name for d in WIKI.iterdir() if d.is_dir())))

Path('/home/hermes/car-evolution-project/agent-meta/topic-priority-audit-2026-12-03.txt').write_text('\n'.join(lines), encoding='utf-8')
Path('/home/hermes/car-evolution-project/agent-meta/topic-priority-audit-2026-12-03.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('\n'.join(lines))
