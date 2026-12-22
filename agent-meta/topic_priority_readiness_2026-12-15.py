#!/usr/bin/env python3
"""Three-layer readiness probe for the 2026-12-15 corrected Top 8 + invisible stories.
Read-only. Does not write wiki / DB / reports.
"""
import json, re, sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
AGENT = BASE / 'agent-meta'

import script_generator as sg

SERIES = BASE / 'wiki/series'
GENS = BASE / 'wiki/generations'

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


all_series = list(SERIES.rglob('*.md'))


def find_pages(brand, model):
    bl = brand.lower().replace(' ', '-')
    ml = model.lower()
    toks = [w for w in re.split(r'[^a-z0-9]+', ml) if w and w not in GENERIC]
    hits = []
    for p in all_series:
        rel = str(p.relative_to(SERIES)).lower()
        if not (rel.startswith(bl + '/') or rel.startswith(bl.replace('-', '_') + '/')):
            continue
        if not toks:
            continue
        if any(re.search(r'(?<![a-z0-9])' + re.escape(t) + r'(?![a-z0-9])', rel) for t in toks):
            hits.append(p)
    return hits


reads = []
_orig_read = Path.read_text


def traced(self, *a, **k):
    try:
        reads.append(str(self))
    except Exception:
        pass
    return _orig_read(self, *a, **k)


def gen_probe(brand_slug, model):
    reads.clear()
    Path.read_text = traced
    try:
        res = sg.read_series_page(brand_slug, model)
    except Exception as e:
        res = {'error': f'{type(e).__name__}: {e}'}
    finally:
        Path.read_text = _orig_read
    gen_file = None
    for rr in reads:
        if 'wiki/series' in rr:
            gen_file = rr.replace(str(BASE) + '/', '')
            break
    return {
        'file_read': gen_file,
        'nodes': len(res.get('nodes', []) or []) if isinstance(res, dict) else 0,
        'production': res.get('production') if isinstance(res, dict) else None,
        'engine': res.get('engine') if isinstance(res, dict) else None,
        'hp_source': res.get('hp_source') if isinstance(res, dict) else None,
        'error': res.get('error') if isinstance(res, dict) else None,
    }


TARGETS = [
    ('BMW', 'M3'), ('Tesla', 'Model 3'),
    ('Aston Martin', 'DB11'), ('Aston Martin', 'DB9'), ('Aston Martin', 'DBS'),
    ('Aston Martin', 'One-77'), ('Aston Martin', 'Valkyrie'), ('Aston Martin', 'Vantage'),
    ('McLaren', '720S'), ('Bugatti', 'Chiron'), ('Bugatti', 'Veyron'),
]

result = []
for brand, model in TARGETS:
    pages = []
    for p in find_pages(brand, model):
        t = p.read_text(encoding='utf-8', errors='ignore')
        pages.append({
            'path': str(p.relative_to(BASE)),
            'bytes': p.stat().st_size,
            'nodes': count_nodes(t),
            'hp_fields': hp_fields(t),
            'generator_flat': p.parent.parent == SERIES,
        })
    # generator probes: try both brand spellings + richer model token
    probes = {}
    for slug in [brand.lower().replace(' ', '-'), brand.lower().replace(' ', '_'), brand.lower()]:
        for tok in [model, model.split()[0]]:
            key = f'{slug}|{tok}'
            if key in probes:
                continue
            probes[key] = gen_probe(slug, tok)
    # generation layer
    gen_slugs = [brand.lower().replace(' ', '-')]
    gen_files = []
    for p in GENS.rglob('*.md'):
        rel = str(p.relative_to(GENS)).lower()
        stem = p.stem.lower()
        toks = [w for w in re.split(r'[^a-z0-9]+', model.lower()) if w and w not in GENERIC]
        if rel.startswith(brand.lower().replace(' ', '-') + '/') or rel.startswith(brand.lower().replace(' ', '_') + '/'):
            gen_files.append(str(p.relative_to(BASE)))
        elif toks and any(t in stem for t in toks):
            gen_files.append(str(p.relative_to(BASE)))
    result.append({
        'brand': brand, 'model': model,
        'series_pages': pages,
        'generator_probes': probes,
        'generation_files': sorted(set(gen_files)),
    })

print('=== THREE-LAYER READINESS ===')
for r in result:
    pg = '; '.join(f"{p['path']}({p['bytes']}B,n={p['nodes']},hp={p['hp_fields']},flat={p['generator_flat']})"
                    for p in r['series_pages']) or 'NO PAGE'
    print(f"\n{r['brand']} {r['model']}")
    print(f"  series: {pg}")
    print(f"  gens  : {r['generation_files'] or 'NONE'}")
    for k, v in r['generator_probes'].items():
        if v['nodes'] or v['file_read']:
            print(f"  gen[{k}] -> file={v['file_read']} nodes={v['nodes']} prod={v['production']} eng={v['engine']}")

(AGENT / 'topic_priority_readiness_2026-12-15.json').write_text(
    json.dumps(result, indent=1, ensure_ascii=False), encoding='utf-8')
print('\nsaved:', AGENT / 'topic_priority_readiness_2026-12-15.json')
