#!/usr/bin/env python3
"""Audit v5 — final checks for 2026-12-16 topic priority report.

1) model-level news hits across the WHOLE candidate pool (incl. candidates whose YT is unknown)
2) wiki/generations layout for write-back targets
3) script_generator dry-run readiness text for the top script-ready candidates
Read-only: no --save, no wiki writes.
"""
import json, re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
WIKI = BASE / 'wiki'
META = BASE / 'agent-meta'

GENERIC = {'amg','gt','model','series','one','gr','car','evo','performance'}
def norm(s): return re.sub(r'[^a-z0-9]+',' ', s.lower()).strip()
def model_sig(model):
    toks=[t for t in norm(model).split() if t and t not in GENERIC]
    return [t for t in toks if len(t)>1 or t.isdigit()]

brief=(META/'daily-brief.md').read_text(encoding='utf-8')
items=[]
for line in brief.split('\n'):
    line=line.strip()
    m=re.match(r'\*\*\d+\.\*?\s*(?:\[(.*?)\])?\s*(.+)',line)
    if m and len(m.group(2))>10:
        items.append({'n':len(items)+1,'source':(m.group(1) or '').strip(),'title':m.group(2).strip().rstrip('*')})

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
}

print('=== MODEL-LEVEL NEWS HITS ACROSS WHOLE POOL ===')
for brand,models in BRAND_SERIES.items():
    bt=[t for t in norm(brand).split() if len(t)>1]
    for model in models:
        sig=model_sig(model); phrase=norm(model); hits=[]
        for it in items:
            raw=it['title'].lower()
            if not any(re.search(r'(?<![a-z0-9])'+re.escape(b)+r'(?![a-z0-9])',raw) for b in bt): continue
            if sig:
                if any(re.search(r'(?<![a-z0-9])'+re.escape(t)+r'(?![a-z0-9])',raw) for t in sig): hits.append(it)
            else:
                if re.search(r'(?<![a-z0-9])'+re.escape(phrase)+r'(?![a-z0-9])',raw): hits.append(it)
        if hits:
            print(f'{brand} {model}: {len(hits)}')
            for h in hits:
                print(f'   #{h["n"]} [{h["source"]}] {h["title"][:110]}')

print()
print('=== BRAND-LEVEL HEADLINES (today) ===')
for brand in ['Mercedes','BMW','Tesla','Toyota','Porsche','Nissan','Honda','Ferrari','Lamborghini','McLaren',
              'Bugatti','Audi','Ford','Chevrolet','Dodge','Aston Martin','Mazda']:
    bh=[it for it in items if brand.lower() in it['title'].lower()]
    if bh:
        print(f'{brand}: {len(bh)} -> ' + ' ; '.join(f'#{h["n"]} {h["title"][:70]}' for h in bh))

print()
print('=== HEADLINES WITH NO BRAND_SERIES BRAND (structurally invisible) ===')
covered_brands=['Mercedes','BMW','Tesla','Toyota','Porsche','Nissan','Honda','Ferrari','Lamborghini','McLaren',
                'Bugatti','Audi','Ford','Chevrolet','Dodge','Aston Martin','Mazda','Koenigsegg','Range Rover']
for it in items:
    hit=[b for b in covered_brands if b.lower() in it['title'].lower()]
    if not hit:
        print(f'#{it["n"]} [{it["source"]}] {it["title"][:110]}')

print()
print('=== wiki/generations LAYOUT ===')
gen=WIKI/'generations'
folders=sorted([d.name for d in gen.iterdir() if d.is_dir()])
roots=sorted([f.name for f in gen.glob('*.md')])
print('brand folders:', folders)
print('root-level flat files:', roots)
print('total files:', len(list(gen.rglob('*.md'))))

print()
print('=== SCRIPT-READINESS: pages with nodes reachable by generator ===')
sys.path.insert(0,str(BASE/'scripts'))
import script_generator as sg
for brand,model in [('Ferrari','458'),('McLaren','720S'),('Tesla','Model 3'),('Bugatti','Chiron'),
                    ('Porsche','911'),('Mercedes','AMG GT'),('BMW','M3'),('Toyota','Supra')]:
    try:
        r=sg.read_series_page(brand,model)
        n=len(r.get('nodes',[])) if isinstance(r,dict) else 0
        print(f'{brand} {model}: page={r is not None} nodes={n}')
    except Exception as e:
        print(f'{brand} {model}: ERROR {e}')
