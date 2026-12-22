#!/usr/bin/env python3
"""Final tie-break ranking for the 2026-12-15 corrected Top 8.

The 45.0-point band is huge (Aston Martin / Bugatti / Koenigsegg / McLaren all
tie on "no trend + no news + max blue ocean + saturated YT"). The script's
arbitrary alphabetical tie-break would hide the useful signal, so this pass
resolves the band with an explicit, stated tie-break:

  1. total score desc
  2. news_count desc        (real today's news signal)
  3. trend_raw desc         (real RSS v3 signal)
  4. blue_pts asc           (deeper blue ocean first)
  5. generator nodes desc   (can we actually write a script today?)
  6. wiki HP fields desc    (is the data usable?)
  7. brand / model name
Read-only.
"""
import json, re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
AGENT = BASE / 'agent-meta'
sys.path.insert(0, str(BASE / 'scripts'))

audit = json.loads((AGENT / 'topic_priority_audit_2026-12-15.json').read_text(encoding='utf-8'))
corr = json.loads((AGENT / 'topic_priority_corrected_2026-12-15.json').read_text(encoding='utf-8'))

readiness = {(r['brand'], r['model']): r for r in audit['corrected_top8_readiness']}
ready2 = {(r['brand'], r['model']): r for r in
          json.loads((AGENT / 'topic_priority_readiness_2026-12-15.json').read_text(encoding='utf-8'))}
pool = {(g['brand'], g['model']): g for g in audit['generator_ready_pool']}
live = audit['live_competitor_totals']
cache = audit['cache_brand_counts']

# generator-ready pool beyond the audited Top 8: re-probe KTM + McLaren + others
import script_generator as sg

GENERIC = {'model', 'models', 'series', 'car', 'cars', 'the', 'and', 'gt', 'amg', 'r', 's',
           'one', 'ev', 'gr', 'rs', 'super', 'type', 'works', 'performance', 'sport', 'twin',
           'turbo', 'rear', 'front'}


def count_nodes(text):
    n = len(re.findall(r'Node\s+\d+\s*:', text))
    n += len(re.findall(r'(?<![A-Za-z])#\d+\s*:', text))
    n += len(re.findall(r'^\|\s*\d+\s*\|', text, re.M))
    return n


def hp_fields(text):
    return len(re.findall(r'\d+\s*(?:hp|PS\b)', text, re.I))


SERIES = BASE / 'wiki/series'
all_series = list(SERIES.rglob('*.md'))


def find_pages(brand, model):
    bl = brand.lower().replace(' ', '-')
    toks = [w for w in re.split(r'[^a-z0-9]+', model.lower()) if w and w not in GENERIC]
    hits = []
    for p in all_series:
        rel = str(p.relative_to(SERIES)).lower()
        if not (rel.startswith(bl + '/') or rel.startswith(bl.replace('-', '_') + '/')):
            continue
        if toks and any(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', rel) for t in toks):
            hits.append(p)
    return hits


rows = corr['rows']
enriched = []
for r in rows:
    key = (r['brand'], r['model'])
    pages = find_pages(r['brand'], r['model'])
    nodes = 0
    hps = 0
    flat_with_nodes = False
    for p in pages:
        t = p.read_text(encoding='utf-8', errors='ignore')
        n = count_nodes(t)
        nodes = max(nodes, n)
        hps = max(hps, hp_fields(t))
        if n and p.parent.parent == SERIES:
            flat_with_nodes = True
    g = pool.get(key)
    rr = ready2.get(key)
    gen_nodes = 0
    gen_file = None
    if rr:
        for k, v in rr['generator_probes'].items():
            if v['nodes'] > gen_nodes:
                gen_nodes = v['nodes']
                gen_file = v['file_read']
    elif g:
        gen_nodes = g['nodes']
        gen_file = g['file_read']
    enriched.append({
        **r,
        'wiki_nodes': nodes,
        'wiki_hp': hps,
        'wiki_page_count': len(pages),
        'gen_nodes': gen_nodes,
        'gen_file': gen_file,
        'flat_with_nodes': flat_with_nodes,
    })

enriched.sort(key=lambda x: (-x['total'], -x['news_count'], -x['trend_raw'], x['blue_pts'],
                              -x['gen_nodes'], -x['wiki_hp'], x['brand'], x['model']))

print('=== FINAL TIE-BREAK RESOLVED TOP 12 ===')
for i, r in enumerate(enriched[:12], 1):
    print(f"{i:>2}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_raw']}({r['trend_src']}) "
          f"| news={r['news_count']} | blue={r['blue_total']}({r['blue_src']},{r['blue_pts']}) "
          f"| wiki_pages={r['wiki_page_count']} wiki_nodes={r['wiki_nodes']} wiki_hp={r['wiki_hp']} "
          f"| gen_nodes={r['gen_nodes']} gen_file={r['gen_file']}")

print('\n=== TIE BAND SIZE (45.0 pts) ===')
band = [r for r in enriched if r['total'] == 45.0]
print('count =', len(band))
print('brands:', sorted({r['brand'] for r in band}))

print('\n=== BLUE OCEAN SOURCE DETAIL for tied brands ===')
for b in sorted({r['brand'] for r in band}):
    print(f"  {b}: LIVE={live.get(b.lower())} cache={cache.get(b.lower())}")

print('\n=== KTM / McLaren generator-ready check ===')
for brand, model in [('KTM', 'X-Bow'), ('McLaren', '720S')]:
    for slug in [brand.lower().replace(' ', '-'), brand.lower()]:
        res = sg.read_series_page(slug, model)
        nodes = len(res.get('nodes', []) or []) if isinstance(res, dict) else 0
        print(f"  {brand} {model} via '{slug}': nodes={nodes} prod={res.get('production') if isinstance(res,dict) else None} "
              f"eng={res.get('engine') if isinstance(res,dict) else None}")
    pages = find_pages(brand, model)
    for p in pages:
        t = p.read_text(encoding='utf-8', errors='ignore')
        print(f"    page {p.relative_to(BASE)} {p.stat().st_size}B nodes={count_nodes(t)} hp={hp_fields(t)}")

(AGENT / 'topic_priority_final_2026-12-15.json').write_text(
    json.dumps({'top12': enriched[:12], 'tie_band_size': len(band),
                'tie_band_brands': sorted({r['brand'] for r in band})},
               indent=1, ensure_ascii=False), encoding='utf-8')
print('\nsaved:', AGENT / 'topic_priority_final_2026-12-15.json')
