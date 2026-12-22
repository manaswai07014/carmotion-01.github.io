#!/usr/bin/env python3
"""Pool-wide model-level news scan + corrected pytrends-basis ranking for 2026-12-17."""
import json
import re
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
META = BASE / 'agent-meta'

GENERIC = {'amg', 'model', 'series', 'one', 'gr', 'car', 'evo', 'performance', 'gt', 'plaid'}


def norm(s):
    return re.sub(r'[^a-z0-9]+', ' ', s.lower()).strip()


def model_sig(model):
    toks = [t for t in norm(model).split() if t and t not in GENERIC]
    return [t for t in toks if len(t) > 1 or t.isdigit()]


brief = (META / 'daily-brief.md').read_text(encoding='utf-8')
items = []
for line in brief.split('\n'):
    line = line.strip()
    m = re.match(r'\*\*\d+\.\*?\s*(?:\[(.*?)\])?\s*(.+)', line)
    if m and len(m.group(2)) > 10:
        items.append({'n': len(items) + 1, 'source': (m.group(1) or '').strip(),
                      'title': m.group(2).strip().rstrip('*')})

BRAND_SERIES = {
    'Mercedes': ['AMG GT', 'AMG A45', 'C63 AMG', 'E63 AMG', 'SLS AMG', 'G-Wagon', 'AMG One'],
    'BMW': ['M3', 'M4', 'M5', 'M8', 'i8', 'Z4', '8 Series', 'M2'],
    'Tesla': ['Model S', 'Model 3', 'Model X', 'Model Y', 'Roadster', 'Cybertruck', 'Plaid'],
    'Toyota': ['Supra', 'GR Supra', '86', 'AE86', 'Land Cruiser', 'Hilux', 'Celica'],
    'Porsche': ['911', '718 Cayman', 'Boxster', 'Panamera', 'Taycan', '918 Spyder', 'Carrera GT', '959'],
    'Nissan': ['GT-R R35', 'GT-R R34', 'GT-R R33', 'GT-R R32', 'Skyline GT-R', 'Fairlady Z', 'Silvia', '370Z'],
    'Honda': ['NSX', 'Civic Type R', 'S2000', 'S660', 'Integra Type R'],
    'Ferrari': ['458 Italia', '488 GTB', 'F40', 'LaFerrari', '812 Superfast', '296 GTB', 'SF90 Stradale', 'Roma', 'Portofino'],
    'Lamborghini': ['Huracan', 'Aventador', 'Gallardo', 'Murcielago', 'Diablo', 'Countach', 'Miura', 'Urus', 'Revuelto'],
    'McLaren': ['720S', '570S', '600LT', '675LT', 'P1', 'F1', 'MP4-12C', 'Senna', 'Speedtail', 'Artura'],
    'Bugatti': ['Veyron', 'Chiron', 'Divo', 'Tourbillon', 'Centodieci', 'Bolide'],
    'Audi': ['R8', 'TT', 'RS6', 'RS7', 'RS3', 'e-tron GT'],
    'Ford': ['Mustang', 'GT', 'F-150', 'Focus RS', 'Fiesta ST'],
    'Chevrolet': ['Corvette', 'Camaro', 'C8', 'ZR1', 'Stingray'],
    'Dodge': ['Viper', 'Challenger', 'Charger', 'Demon', 'Hellcat'],
    'Aston Martin': ['DB11', 'DBS', 'Vantage', 'Valkyrie', 'DB9', 'One-77'],
    'Mazda': ['MX-5 Miata', 'RX-7', 'RX-8', 'MX-5'],
    'Koenigsegg': ['Jesko', 'Regera', 'Agera', 'CC850', 'Gemera', 'CC8S'],
    'Range Rover': ['Sport', 'Velar', 'Evoque', 'Defender'],
    'KTM': ['X-Bow'],
}


def strict_hits(brand, model):
    brand_tokens = [t for t in norm(brand).split() if len(t) > 1]
    sig = model_sig(model)
    phrase = norm(model)
    hits = []
    for it in items:
        raw = it['title'].lower()
        if not any(re.search(r'(?<![a-z0-9])' + re.escape(b) + r'(?![a-z0-9])', raw) for b in brand_tokens):
            continue
        if sig:
            if any(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', raw) for t in sig):
                hits.append(it)
        elif re.search(r'(?<![a-z0-9])' + re.escape(phrase) + r'(?![a-z0-9])', raw):
            hits.append(it)
    return hits


print('=== POOL-WIDE MODEL-LEVEL NEWS HITS (126 candidates) ===')
total_cands = 0
hit_cands = []
for brand, models in BRAND_SERIES.items():
    for model in models:
        total_cands += 1
        h = strict_hits(brand, model)
        if h:
            hit_cands.append((brand, model, h))
            print(f'  {brand} {model}: {len(h)}')
            for x in h:
                print(f'     #{x["n"]} [{x["source"]}] {x["title"][:110]}')
print(f'  candidates with >=1 model-level news hit: {len(hit_cands)} of {total_cands}')

# --- corrected pytrends basis with proper YT cap ---
audit = json.loads((META / 'topic_priority_audit_2026-12-17.json').read_text(encoding='utf-8'))
trend_txt = (META / 'trend-report.md').read_text(encoding='utf-8')
main = trend_txt.split('## All Keywords', 1)[1].split('## RSS v3 Read-only Audit', 1)[0]
py = {}
for line in main.split('\n'):
    m = re.match(r'^- ([^:]+):\s*(\d+)\s', line)
    if m:
        py[m.group(1).strip()] = int(m.group(2))


def trend_for(brand, model):
    model_norm = norm(model)
    best = (0, 'none')
    for kw, sc in py.items():
        kw_low = kw.lower()
        owner, rest = None, kw_low
        for b in BRAND_SERIES:
            bl = b.lower()
            if kw_low == bl or kw_low.startswith(bl + ' '):
                owner, rest = b, kw_low[len(bl):].strip()
                break
        if owner is None:
            for b, models in BRAND_SERIES.items():
                if any(model.lower() == kw_low or model.lower().startswith(kw_low + ' ') for model in models):
                    owner, rest = b, kw_low
                    break
        if owner != brand:
            continue
        toks = [t for t in rest.split() if t]
        if not toks:
            if sc > best[0]:
                best = (sc, 'brand:' + kw)
            continue
        if all(norm(t) in model_norm for t in toks) and sc > best[0]:
            best = (sc, 'model:' + kw)
    return best


cands = []
for c in audit['verified_top16']:
    tsc, tsrc = trend_for(c['brand'], c['model'])
    total = round(min(tsc * 0.35, 35) + min(c['yt'] * 0.02, 25) + c['news_hits'] * 7 + c['blue'] + c['recency'], 1)
    d = dict(c)
    d['py_trend'], d['py_trend_src'], d['py_total'] = tsc, tsrc, total
    cands.append(d)
cands.sort(key=lambda c: (-c['py_total'], -c['news_hits'], -c['py_trend'], -c['blue'],
                          -max([p['nodes'] for p in c['pages']] or [0]), c['brand'], c['model']))
print()
print('=== VERIFIED TOP 16 — pytrends 7-day-interest basis (YT capped at 25) ===')
for i, c in enumerate(cands, 1):
    pages = '; '.join(f'{p["file"]} [{p["bytes"]}B nodes={p["nodes"]} hp={p["hp"]}]' for p in c['pages']) or '-'
    print(f'{i}. {c["brand"]} {c["model"]} | total={c["py_total"]} | trend={c["py_trend"]} ({c["py_trend_src"]}) | '
          f'yt={c["yt"]} | news={c["news_hits"]} | gap={c["gap"]} ({c["gap_src"]}, +{c["blue"]})')
    print(f'     wiki: {pages}')
    print(f'     generator: found={c["gen_found"]} nodes={c["gen_nodes"]} file={c["gen_file"]}')
