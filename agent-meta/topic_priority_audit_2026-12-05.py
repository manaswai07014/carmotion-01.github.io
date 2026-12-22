#!/usr/bin/env python3
"""Consolidated read-only audit for topic_priority_v2.py 2026-12-05 cron run.

Fixes applied to the audit (production code NOT modified):
 1. RSS v3 real trend values; model-specific keyword applies only to that model
 2. strict word-boundary, model-level news matching
 3. LIVE competitor table + competitor-cache.json fallback for missing brands
 4. rglob wiki coverage + node census in all three node formats
 5. recency penalty scoped to competitor report Early Warning titles only
 6. YouTube totals: live targeted probe -> recovered archive -> saturated-flag
"""
import json, re, ssl, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import topic_priority_v2 as tp  # noqa: E402

OUT = {}


def parse_rss_v3():
    txt = (BASE / 'agent-meta' / 'trend-report.md').read_text(encoding='utf-8')
    rss, in_rss = {}, False
    for line in txt.split('\n'):
        if 'RSS v3' in line and ('keyword' in line.lower() or 'Top 5' in line):
            in_rss = True
            continue
        if not in_rss:
            continue
        m = re.match(r'^- ([^:]+):\s*(\d+)\s', line)
        if m:
            rss[m.group(1).strip()] = int(m.group(2))
        if '主表 vs RSS v3' in line:
            break
    return rss


def brand_of_keyword(kw):
    kw_l = kw.lower()
    for bkey in tp.BRAND_SERIES:
        if bkey.lower() in kw_l or kw_l in bkey.lower():
            return bkey
    return None


def model_of_keyword(kw, brand):
    if not brand:
        return None
    kw_l = kw.lower()
    best = None
    for m in tp.BRAND_SERIES[brand]:
        if m.lower() in kw_l and (best is None or len(m) > len(best)):
            best = m
    return best


def strict_model_news(model, news):
    tokens = [t for t in re.split(r'[\s\-]+', model.lower()) if t]
    out = []
    for item in news:
        low = item.lower()
        if all(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', low) for t in tokens):
            out.append(item)
    return out


def brand_news(brand, news):
    return [i for i in news if brand.lower() in i.lower()]


def parse_live_gaps():
    p = BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md'
    live = {}
    for line in p.read_text(encoding='utf-8').split('\n'):
        if not line.startswith('|'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        if len(cells) != 4:
            continue
        name = cells[0]
        if name.lower() in ('brand', 'channel') or set(name) <= set('- '):
            continue
        try:
            a, b = int(cells[1]), int(cells[2])
        except ValueError:
            continue
        live[name.lower()] = a + b
    return live


def cache_gaps():
    p = BASE / 'agent-meta' / 'competitor-cache.json'
    d = json.loads(p.read_text(encoding='utf-8'))
    brands = ['bugatti', 'mclaren', 'ferrari', 'porsche', 'lamborghini', 'aston martin',
              'maserati', 'bentley', 'rolls-royce', 'bmw', 'mercedes', 'nissan', 'toyota',
              'honda', 'audi', 'tesla', 'ford', 'volkswagen', 'mazda', 'mitsubishi',
              'subaru', 'dodge', 'jeep', 'chevrolet', 'land rover', 'kia', 'hyundai']
    counts = {b: 0 for b in brands}
    for block in d.values():
        if not isinstance(block, dict):
            continue
        for v in block.get('videos', []):
            t = (v.get('title') or '').lower()
            for b in brands:
                if b in t:
                    counts[b] += 1
    return counts


def bo_pts(gap):
    if gap is None:
        return 20, 'unknown-gap'
    if gap <= 2:
        return 20, 'super-blue-ocean'
    if gap <= 5:
        return 15, 'blue-ocean'
    if gap <= 15:
        return 10, 'crowded'
    return 3, 'saturated'


def wiki_scan(brand, model):
    root = BASE / 'wiki' / 'series'
    slugs = []
    s = brand.lower().replace(' ', '-')
    for cand in (s, s.replace('-', '_'), s.replace('-', ''), s.replace('_', '')):
        if (root / cand).is_dir() and cand not in slugs:
            slugs.append(cand)
    tokens = [t for t in re.split(r'[\s\-]+', model.lower()) if t]
    files, seen = [], set()
    for slug in slugs:
        for f in (root / slug).rglob('*.md'):
            stem = f.stem.lower()
            if all(t in stem for t in tokens):
                rel = str(f.relative_to(BASE))
                if rel in seen:
                    continue
                seen.add(rel)
                txt = f.read_text(encoding='utf-8', errors='replace')
                n1 = len(re.findall(r'Node\s+\d+\s*:', txt))
                n2 = len(re.findall(r'#\d+\s*:', txt))
                n3 = len(re.findall(r'^\|\s*\d+\s*\|', txt, re.M))
                hp_q = len(re.findall(r'\|\s*\d+\s*\|.*\?\s*\|', txt))
                files.append({'path': rel, 'bytes': f.stat().st_size,
                              'nodes': n1 + n2 + n3, 'hp_questionmarks': hp_q,
                              'prod_line': next((l.strip() for l in txt.split('\n')
                                                 if 'Production' in l or 'production' in l), '')})
    return {'brand_dirs': slugs, 'files': files}


def generator_probe(brand, model):
    try:
        import script_generator as sg
        res = sg.read_series_page(brand, model)
        if res is None:
            return 'NO_PAGE'
        if isinstance(res, tuple):
            page, nodes = res[0], res[1]
        elif isinstance(res, dict):
            page, nodes = res.get('path'), res.get('nodes', [])
        else:
            page, nodes = getattr(res, 'path', '?'), getattr(res, 'nodes', [])
        return {'page': str(page) if page else '?',
                'nodes_parsed': len(nodes) if hasattr(nodes, '__len__') else -1}
    except Exception as e:
        return {'error': type(e).__name__ + ': ' + str(e)[:160]}


def brand_exists_probe(brand):
    try:
        import auto_wiki_ingestion as awi
        return bool(awi.brand_exists(brand))
    except Exception as e:
        return 'ERR ' + type(e).__name__


def yt_probe(pairs):
    key = ''
    for line in (BASE / '.env').read_text().splitlines():
        if line.startswith('GOOGLE_API_KEY='):
            key = line.split('=', 1)[1].strip()
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    res = {}
    for brand, model in pairs:
        q = f"{brand} {model} evolution"
        url = ("https://www.googleapis.com/youtube/v3/search?part=snippet&q=" +
               urllib.parse.quote(q) + "&type=video&order=viewCount&maxResults=3&key=" + key)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15, context=ctx) as r:
                d = json.loads(r.read())
                res[f'{brand} {model}'] = {'http': r.status,
                                           'total': d.get('pageInfo', {}).get('totalResults', 0)}
        except urllib.error.HTTPError as e:
            res[f'{brand} {model}'] = {'http': e.code, 'total': None, 'error': 'HTTPError'}
        except Exception as e:
            res[f'{brand} {model}'] = {'http': None, 'total': None,
                                       'error': type(e).__name__ + ': ' + str(e)[:100]}
    return res


def yt_recovered():
    rec = {}
    for f in sorted((BASE / 'exports' / 'topic-priority').glob('priority-*.md')):
        brand = model = None
        for line in f.read_text(encoding='utf-8').split('\n'):
            hm = re.match(r'^###\s+\S+\s+(.+)$', line)
            if hm:
                nm = hm.group(1).strip()
                brand, model = (nm.rsplit(' ', 1) if ' ' in nm else (None, None))
            ym = re.search(r'\*\*YT Search:\*\*\s*([\d,]+) results', line)
            if ym and brand and model:
                rec[(brand.lower(), model.lower())] = int(ym.group(1).replace(',', ''))
    return rec


def main():
    prod_trends = tp.load_trend_report()
    rss = parse_rss_v3()
    news = tp.load_daily_news()
    live = parse_live_gaps()
    cache = cache_gaps()
    OUT['prod_trend_parse'] = prod_trends
    OUT['rss_v3'] = rss
    OUT['live_gaps'] = live
    OUT['cache_gaps'] = cache
    OUT['news_count'] = len(news)

    ew_txt = (BASE / 'agent-meta' / 'competitor-analysis-phase2-enhanced.md').read_text(encoding='utf-8')
    ew = [{'title': m.group(1), 'date': m.group(2)}
          for m in re.finditer(r'•\s*(.+?)\s*\((\d{4}-\d{2}-\d{2})\)\s*\|\s*([\d,]+) views', ew_txt)]
    OUT['early_warning'] = ew

    rec = yt_recovered()
    OUT['yt_recovered_count'] = len(rec)

    # targeted live YT probe (lowest-demand candidates + corrected top candidates)
    probe_pairs = [('Porsche', '718 Cayman'), ('Porsche', 'Boxster'), ('Porsche', 'Panamera'),
                   ('Porsche', 'Taycan'), ('Tesla', 'Model 3'), ('Tesla', 'Model S'),
                   ('Tesla', 'Roadster'), ('Bugatti', 'Chiron'), ('Bugatti', 'Divo'),
                   ('Bugatti', 'Veyron'), ('McLaren', '720S'), ('McLaren', '570S'),
                   ('McLaren', '600LT'), ('McLaren', '675LT'), ('Ferrari', '458 Italia'),
                   ('Ferrari', '488 GTB'), ('Ferrari', 'F40'), ('Ferrari', 'LaFerrari'),
                   ('BMW', 'M3'), ('Mercedes', 'AMG GT'), ('Honda', 'NSX'),
                   ('Nissan', 'GT-R R35'), ('Toyota', 'Supra'), ('Hypercar', 'Generic'),
                   ('Lamborghini', 'Huracan'), ('Lamborghini', 'Aventador'),
                   ('Lamborghini', 'Gallardo'), ('Lamborghini', 'Murcielago'),
                   ('Lamborghini', 'Diablo')]
    OUT['yt_probe'] = yt_probe(probe_pairs)

    prod_cands = tp.expand_candidates(prod_trends)
    OUT['prod_candidate_count'] = len(prod_cands)

    brand_kw, model_kw = {}, {}
    for kw, sc in rss.items():
        b = brand_of_keyword(kw)
        if not b:
            continue
        m = model_of_keyword(kw, b)
        if m:
            model_kw[(b, m)] = max(model_kw.get((b, m), 0), sc)
        else:
            brand_kw[b] = max(brand_kw.get(b, 0), sc)
    # explicit model-code keyword mapping (GTR R35 -> Nissan GT-R R35, Nissan GT-R -> GT-R family)
    model_kw[('Nissan', 'GT-R R35')] = max(model_kw.get(('Nissan', 'GT-R R35'), 0), rss.get('GTR R35', 0))
    brand_kw['Nissan'] = max(brand_kw.get('Nissan', 0), rss.get('Nissan GT-R', 0))
    model_kw[('Toyota', 'Supra')] = max(model_kw.get(('Toyota', 'Supra'), 0), rss.get('Toyota Supra', 0))
    model_kw[('Toyota', 'GR Supra')] = max(model_kw.get(('Toyota', 'GR Supra'), 0), rss.get('GR Supra', 0))
    model_kw[('Honda', 'NSX')] = max(model_kw.get(('Honda', 'NSX'), 0), rss.get('Honda NSX', 0))
    model_kw[('Mercedes', 'AMG GT')] = max(model_kw.get(('Mercedes', 'AMG GT'), 0), rss.get('Mercedes AMG', 0))
    OUT['brand_kw'] = brand_kw
    OUT['model_kw'] = {f'{k[0]} {k[1]}': v for k, v in model_kw.items()}

    scored = []
    for brand, model, _t in prod_cands:
        bt = brand_kw.get(brand, 0)
        mt = model_kw.get((brand, model), 0)
        trend = max(bt, mt)
        src = 'model-keyword' if mt >= bt and mt else ('brand-keyword' if bt else 'no-trend-keyword')
        if trend == 0:
            trend = 10  # production's own fallback for brands absent from the trend table
            src = 'production-default-10'
        trend_pts = min(trend * 0.35, 35)
        probe_key = f'{brand} {model}'
        pv = OUT['yt_probe'].get(probe_key, {})
        yt = pv.get('total')
        yt_src = 'live-probe'
        if not yt:
            yt = rec.get((brand.lower(), model.lower()), 0)
            yt_src = 'recovered-archive' if yt else 'unknown'
        yt_pts = min(yt * 0.02, 25) if yt else 0
        hits = strict_model_news(model, news)
        news_pts = min(len(hits) * 7, 20)
        gap = live.get(brand.lower())
        gap_src = 'LIVE'
        if gap is None:
            gap = cache.get(brand.lower())
            gap_src = 'cache'
        bop, bolab = bo_pts(gap)
        rec_p = -10 if any(brand.lower() in e['title'].lower() or model.lower() in e['title'].lower()
                           for e in ew) else 0
        scored.append({
            'brand': brand, 'model': model,
            'total': round(trend_pts + yt_pts + news_pts + bop + rec_p, 1),
            'trend': trend, 'trend_src': src, 'trend_pts': round(trend_pts, 1),
            'yt': yt, 'yt_src': yt_src, 'yt_pts': yt_pts,
            'news_hits': len(hits), 'news_titles': hits, 'news_pts': news_pts,
            'brand_news_count': len(brand_news(brand, news)),
            'gap': gap, 'gap_src': gap_src, 'blue_ocean': bop, 'bo_label': bolab,
            'recency': rec_p,
        })
    scored.sort(key=lambda x: (-x['total'], x['brand'], x['model']))
    top = scored[:12]
    for r in top:
        r['wiki'] = wiki_scan(r['brand'], r['model'])
        r['generator'] = generator_probe(r['brand'], r['model'])
    OUT['corrected_top12'] = top
    OUT['just_outside'] = [{'brand': s['brand'], 'model': s['model'], 'total': s['total']}
                           for s in scored[12:22]]

    # raw production top 8 with rglob wiki + generator probe
    raw = []
    for brand, model in [('Lamborghini', 'Huracan'), ('Lamborghini', 'Aventador'),
                         ('Lamborghini', 'Gallardo'), ('Lamborghini', 'Murcielago'),
                         ('Lamborghini', 'Diablo'), ('Porsche', '911'),
                         ('Porsche', '718 Cayman'), ('Porsche', 'Boxster')]:
        raw.append({'brand': brand, 'model': model,
                    'wiki': wiki_scan(brand, model),
                    'generator': generator_probe(brand, model),
                    'brand_exists': brand_exists_probe(brand)})
    OUT['prod_top8_wiki_probe'] = raw

    # wiki layer census
    root = BASE / 'wiki' / 'series'
    allmd = list(root.rglob('*.md'))
    with_nodes = 0
    for f in allmd:
        txt = f.read_text(encoding='utf-8', errors='replace')
        if re.search(r'Node\s+\d+\s*:', txt) or re.search(r'#\d+\s*:', txt) or re.search(r'^\|\s*\d+\s*\|', txt, re.M):
            with_nodes += 1
    OUT['wiki_census'] = {'series_md': len(allmd), 'with_nodes': with_nodes,
                          'stubs': len(allmd) - with_nodes,
                          'brand_dirs': sorted([d.name for d in root.iterdir() if d.is_dir()])}

    outp = BASE / 'agent-meta' / 'topic-priority-audit-2026-12-05.json'
    outp.write_text(json.dumps(OUT, indent=2, ensure_ascii=False), encoding='utf-8')
    print('WROTE', outp)
    for r in top:
        wf = r['wiki']['files']
        print('---')
        print(f"{r['total']:>5}  {r['brand']} {r['model']}")
        print(f"      trend {r['trend']} ({r['trend_src']}) | yt {r['yt']} ({r['yt_src']}) | "
              f"news {r['news_hits']} (brand {r['brand_news_count']}) | gap {r['gap']} ({r['gap_src']}) "
              f"BO {r['blue_ocean']} | recency {r['recency']}")
        print(f"      wiki: {[(f['path'], f['bytes'], f['nodes']) for f in wf]}")
        print(f"      generator: {r['generator']}")
        if r['news_titles']:
            print(f"      news titles: {r['news_titles']}")
    print('=== prod top8 wiki probe ===')
    for r in raw:
        print(r['brand'], r['model'], '| wiki:', [(f['path'], f['bytes'], f['nodes']) for f in r['wiki']['files']],
              '| gen:', r['generator'], '| brand_exists:', r['brand_exists'])
    print('=== just outside ===', OUT['just_outside'])
    print('=== wiki census ===', OUT['wiki_census']['series_md'], 'md /',
          OUT['wiki_census']['with_nodes'], 'with nodes /', OUT['wiki_census']['stubs'], 'stubs')


if __name__ == '__main__':
    main()
