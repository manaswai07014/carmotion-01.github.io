#!/usr/bin/env python3
"""Audit v9 — FINAL 2026-12-16 topic priority dataset for delivery (read-only).

Adds:
  * max-potential scoring for candidates whose YouTube total could not be verified
    (quota exhausted after the 11:01 production run) — labelled explicitly as unverified
  * pool-wide script-readiness (generator reachable + node count + HP count)
  * final Top 8 with stated tie-break
No production code changes. No writes under wiki/. No save_today_to_history().
"""
import json, re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki'
META = BASE / 'agent-meta'

GENERIC = {'amg','model','series','one','gr','car','evo','performance','gt'}
def norm(s): return re.sub(r'[^a-z0-9]+',' ', s.lower()).strip()
def model_sig(model):
    toks=[t for t in norm(model).split() if t and t not in GENERIC]
    return [t for t in toks if len(t)>1 or t.isdigit()]

# news
brief=(META/'daily-brief.md').read_text(encoding='utf-8')
items=[]
for line in brief.split('\n'):
    line=line.strip()
    m=re.match(r'\*\*\d+\.\*?\s*(?:\[(.*?)\])?\s*(.+)',line)
    if m and len(m.group(2))>10:
        items.append({'n':len(items)+1,'source':(m.group(1) or '').strip(),'title':m.group(2).strip().rstrip('*')})

def strict_hits(brand,model):
    bt=[t for t in norm(brand).split() if len(t)>1]
    sig=model_sig(model); phrase=norm(model); hits=[]
    for it in items:
        raw=it['title'].lower()
        if not any(re.search(r'(?<![a-z0-9])'+re.escape(b)+r'(?![a-z0-9])',raw) for b in bt): continue
        if sig:
            if any(re.search(r'(?<![a-z0-9])'+re.escape(t)+r'(?![a-z0-9])',raw) for t in sig): hits.append(it)
        elif re.search(r'(?<![a-z0-9])'+re.escape(phrase)+r'(?![a-z0-9])',raw): hits.append(it)
    return hits

# competitor
comp=(META/'competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
live={}
for line in comp.split('\n'):
    m=re.match(r'\|\s*([A-Za-z][A-Za-z .\-]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|',line)
    if m: live[m.group(1).strip().lower()]={'total':int(m.group(2))+int(m.group(3)),'k':int(m.group(2)),'m':int(m.group(3))}
recent_titles=re.findall(r'^\s*•\s*(.+?)\s*\(\d{4}-\d{2}-\d{2}\)',comp,re.M)

cache_counts={}; cache_vids=[]
cp=META/'competitor-cache.json'
if cp.exists():
    cdata=json.loads(cp.read_text(encoding='utf-8'))
    for b in cdata.values():
        if isinstance(b,dict) and isinstance(b.get('videos'),list): cache_vids.extend(b['videos'])
    for b in ['audi','tesla','ford','mazda','volkswagen','dodge','chevrolet','jeep','subaru','volvo',
              'scania','land rover','hummer','gmc','iveco','mack','rivian','lexus','genesis','infiniti',
              'kia','cupra','alfa romeo']:
        rx=re.compile(r'(?<![a-z0-9])'+re.escape(b)+r'(?![a-z0-9])',re.I)
        cache_counts[b]=sum(1 for v in cache_vids if rx.search(v.get('title') or ''))

def gap_for(brand):
    k=brand.lower()
    if k in live: return live[k]['total'],'LIVE'
    for kk in live:
        if kk.replace('-',' ')==k: return live[kk]['total'],'LIVE'
    if k in cache_counts: return cache_counts[k],'cache'
    return None,'unknown'
def blue_pts(g):
    if g is None: return 10
    if g<=2: return 20
    if g<=5: return 15
    if g<=15: return 10
    return 3

# trend
trend_txt=(META/'trend-report.md').read_text(encoding='utf-8')
all_kw={}
for line in trend_txt.split('\n'):
    m=re.match(r'^- ([^:]+):\s*(\d+)\s',line)
    if m: all_kw[m.group(1).strip()]=int(m.group(2))

BRAND_SERIES = {
 'Mercedes':['AMG GT','AMG A45','C63 AMG','E63 AMG','SLS AMG','G-Wagon','AMG One'],
 'BMW':['M3','M4','M5','M8','i8','Z4','8 Series','M2'],
 'Tesla':['Model S','Model 3','Model X','Model Y','Roadster','Cybertruck','Plaid'],
 'Toyota':['Supra','GR Supra','86','AE86','Land Cruiser','Hilux','Celica'],
 'Porsche':['911','718 Cayman','Boxster','Panamera','Taycan','918 Spyder','Carrera GT','959'],
 'Nissan':['GT-R R35','GT-R R34','GT-R R33','GT-R R32','Skyline GT-R','Fairlady Z','Silvia','370Z'],
 'Honda':['NSX','Civic Type R','S2000','S660','Integra Type R'],
 'Ferrari':['458 Italia','488 GTB','F40','LaFerrari','812 Superfast','296 GTB','SF90 Stradale','Roma','Portofino'],
 'Lamborghini':['Huracan','Aventador','Gallardo','Murcielago','Diablo','Countach','Miura','Urus','Revuelto'],
 'McLaren':['720S','570S','600LT','675LT','P1','F1','MP4-12C','Senna','Speedtail','Artura'],
 'Bugatti':['Veyron','Chiron','Divo','Tourbillon','Centodieci','Bolide'],
 'Audi':['R8','TT','RS6','RS7','RS3','e-tron GT'],
 'Ford':['Mustang','GT','F-150','Focus RS','Fiesta ST'],
 'Chevrolet':['Corvette','Camaro','C8','ZR1','Stingray'],
 'Dodge':['Viper','Challenger','Charger','Demon','Hellcat'],
 'Aston Martin':['DB11','DBS','Vantage','Valkyrie','DB9','One-77'],
 'Mazda':['MX-5 Miata','RX-7','RX-8','MX-5'],
 'Koenigsegg':['Jesko','Regera','Agera','CC850','Gemera','CC8S'],
 'Range Rover':['Sport','Velar','Evoque','Defender'],
 'KTM':['X-Bow'],
}

def trend_for(brand,model):
    best=(0,'none'); model_norm=norm(model)
    for kw,sc in all_kw.items():
        kw_low=kw.strip().lower(); owner=None; rest=kw_low
        for b in BRAND_SERIES:
            bl=b.lower()
            if kw_low==bl or kw_low.startswith(bl+' '):
                owner=b; rest=kw_low[len(bl):].strip(); break
        if owner is None:
            for b,models in BRAND_SERIES.items():
                if any(model.lower()==kw_low or model.lower().startswith(kw_low+' ') for model in models):
                    owner=b; rest=kw_low; break
        if owner!=brand: continue
        toks=[t for t in rest.split() if t]
        if not toks:
            if sc>best[0]: best=(sc,'brand:'+kw)
            continue
        if all(norm(t) in model_norm for t in toks) and sc>best[0]:
            best=(sc,'model:'+kw)
    return best

# YT recovery
recovered={}
for rp in sorted((BASE/'exports'/'topic-priority').glob('priority-*.md'))+[BASE/'exports'/'topic-priority'/'latest-report.md']:
    if not rp.exists(): continue
    txt=rp.read_text(encoding='utf-8'); cur=None
    for line in txt.split('\n'):
        h=re.match(r'###\s+\S+\s+(.+)$',line.strip())
        if h: cur=h.group(1).strip()
        y=re.search(r'\*\*YT Search:\*\*\s*([\d,]+)\s*results',line)
        if y and cur:
            try: val=int(y.group(1).replace(',',''))
            except ValueError: continue
            k=cur.lower()
            if k not in recovered or val>recovered[k][0]: recovered[k]=(val,rp.name)

PROD_RUN={'Mercedes AMG GT':1000000,'Mercedes C63 AMG':790111,'Mercedes E63 AMG':1000000,
          'Mercedes SLS AMG':270556,'BMW M3':1000000,'BMW M4':1000000,'BMW M5':1000000,'BMW M8':976837}

# wiki helpers
def node_count(txt):
    c=len(re.findall(r'Node\s+\d+\s*:',txt)); c+=len(re.findall(r'(?<!\w)#\d+\s*:',txt))
    c+=len(re.findall(r'^\|\s*\d+\s*\|',txt,re.M)); return c
def hp_count(txt): return len(re.findall(r'\d{3,4}\s*(?:hp|PS\b)',txt,re.I))
def prod_line(txt):
    m=re.search(r'^\s*\*?\*?Production\*?\*?[:\s]*([^\n]{1,60})',txt,re.M|re.I)
    return m.group(1).strip() if m else None
def brand_dirs(brand):
    k=brand.lower().replace(' ','-')
    return [d for d in sorted((WIKI/'series').iterdir()) if d.is_dir() and d.name.lower() in (k,k.replace('-','_'),brand.lower())]
def pages_for(brand,model):
    dirs=brand_dirs(brand); sig=model_sig(model); found=[]
    for d in dirs:
        for f in d.rglob('*.md'):
            stem=norm(f.stem)
            if sig:
                if all(t in stem for t in sig): found.append(f)
            elif d.name.lower().replace('-',' ') in stem or brand.lower().replace(' ','-') in str(f.relative_to(WIKI)).lower():
                found.append(f)
    return dirs,found

import sys
sys.path.insert(0,str(BASE/'scripts'))
import script_generator as sg
read_log=[]; orig=Path.read_text
Path.read_text=lambda self,*a,**kw:(read_log.append(str(self)),orig(self,*a,**kw))[1]

cands=[]
for brand,models in BRAND_SERIES.items():
    for model in models:
        tsc,tsrc=trend_for(brand,model)
        hits=strict_hits(brand,model)
        g,gsrc=gap_for(brand); bp=blue_pts(g)
        label=f'{brand} {model}'
        if label in PROD_RUN: yt,ytsrc=PROD_RUN[label],'production-run-11:01'
        elif label.lower() in recovered: yt,ytsrc=recovered[label.lower()][0],'recovered:'+recovered[label.lower()][1]
        else: yt,ytsrc=None,'unverified(quota-429)'
        trend_pts=min(tsc*0.35,35); news_pts=min(len(hits)*7,20)
        rec=-10 if any(brand.lower() in t.lower() or model.lower() in t.lower() for t in recent_titles) else 0
        verified_total=None if yt is None else round(trend_pts+min(yt*0.02,25)+news_pts+bp+rec,1)
        max_total=round(trend_pts+25+news_pts+bp+rec,1)
        dirs,pages=pages_for(brand,model)
        pinfo=[]
        for p in pages:
            t=p.read_text(encoding='utf-8',errors='ignore')
            pinfo.append({'file':str(p.relative_to(WIKI)),'bytes':p.stat().st_size,
                          'nodes':node_count(t),'hp':hp_count(t),'prod':prod_line(t)})
        read_log.clear()
        try:
            r=sg.read_series_page(brand,model)
            gen_nodes=len(r.get('nodes',[])) if isinstance(r,dict) else 0
            gf=next((x for x in read_log if 'wiki/series' in x),None)
            gen_found=r is not None
            gen_prod=r.get('production') if isinstance(r,dict) else None
        except Exception:
            gen_nodes,gf,gen_found,gen_prod=0,None,False,None
        cands.append({'brand':brand,'model':model,'verified_total':verified_total,'max_total':max_total,
                      'trend':tsc,'trend_src':tsrc,'yt':yt,'yt_src':ytsrc,
                      'news_hits':len(hits),'news_titles':[f"#{h['n']} [{h['source']}] {h['title'][:100]}" for h in hits],
                      'gap':g,'gap_src':gsrc,'blue':bp,'recency':rec,
                      'wiki_dirs':[str(d.relative_to(WIKI)) for d in dirs],'pages':pinfo,
                      'gen_found':gen_found,'gen_nodes':gen_nodes,'gen_prod':gen_prod,
                      'gen_file':(gf.split('wiki/')[-1] if gf else None)})
Path.read_text=orig

def sortkey(c):
    return (-(c['verified_total'] if c['verified_total'] is not None else c['max_total']),
            -c['news_hits'], -c['trend'], -c['blue'],
            -max([p['nodes'] for p in c['pages']] or [0]),
            -max([p['hp'] for p in c['pages']] or [0]), c['brand'], c['model'])

verified=[c for c in cands if c['verified_total'] is not None]
unverified=[c for c in cands if c['verified_total'] is None]
verified.sort(key=sortkey); unverified.sort(key=sortkey)
script_ready=[c for c in cands if c['gen_found'] and c['gen_nodes']>0]

out={'news_items_parsed':len(items),'trend_all_keywords':all_kw,'live_competitor':live,
     'cache_counts':cache_counts,'cache_total_videos':len(cache_vids),
     'cache_has_views':any((v.get('viewCount') or 0)>0 for v in cache_vids),
     'recent_upload_titles':recent_titles,
     'verified_top16':verified[:16],'unverified_top8':unverified[:8],
     'script_ready_pool':[{'brand':c['brand'],'model':c['model'],'nodes':c['gen_nodes'],
                            'file':c['gen_file'],'prod':c['gen_prod'],
                            'pages':[{'file':p['file'],'hp':p['hp'],'nodes':p['nodes']} for p in c['pages']]}
                           for c in script_ready]}
(BASE/'agent-meta'/'topic_priority_audit_2026-12-16.json').write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding='utf-8')

L=[];A=L.append
A('=== VERIFIED TOP 16 (YT total confirmed) ===')
for i,c in enumerate(verified[:16],1):
    pages='; '.join(f'{p["file"]} [{p["bytes"]}B nodes={p["nodes"]} hp={p["hp"]}] {p["prod"] or ""}' for p in c['pages']) or '-'
    A(f'{i}. {c["brand"]} {c["model"]} | total={c["verified_total"]} | trend={c["trend"]} ({c["trend_src"]}) | '
      f'yt={c["yt"]} ({c["yt_src"]}) | news={c["news_hits"]} | gap={c["gap"]} ({c["gap_src"]}, +{c["blue"]})')
    A(f'     wiki: {pages}')
    A(f'     generator: found={c["gen_found"]} nodes={c["gen_nodes"]} file={c["gen_file"]}')
    for t in c['news_titles']: A('     NEWS: '+t)
A('')
A('=== UNVERIFIED YT — max possible score (YT assumed saturated 25, NOT verified) ===')
for i,c in enumerate(unverified[:8],1):
    pages='; '.join(f'{p["file"]} [{p["bytes"]}B nodes={p["nodes"]} hp={p["hp"]}]' for p in c['pages']) or '-'
    A(f'{i}. {c["brand"]} {c["model"]} | max={c["max_total"]} | trend={c["trend"]} ({c["trend_src"]}) | '
      f'news={c["news_hits"]} | gap={c["gap"]} ({c["gap_src"]}, +{c["blue"]}) | wiki: {pages} | gen_nodes={c["gen_nodes"]}')
    for t in c['news_titles']: A('     NEWS: '+t)
A('')
A('=== POOL-WIDE SCRIPT-READY (generator reachable AND nodes>0) ===')
for c in script_ready:
    A(f'  {c["brand"]} {c["model"]}: gen_nodes={c["gen_nodes"]} file={c["gen_file"]} prod={c["gen_prod"]} '
      f'pages={[(p["file"],p["nodes"],p["hp"]) for p in c["pages"]]}')
A(f'  count={len(script_ready)} of {len(cands)} candidates')
txt='\n'.join(L)
(BASE/'agent-meta'/'topic_priority_audit_2026-12-16.txt').write_text(txt,encoding='utf-8')
print(txt)
