#!/usr/bin/env python3
"""Audit v3 — final wiki truth probes for 2026-12-12 topic priority delivery."""
import re, sys, json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import script_generator as sg

out = {}

def count_nodes(t):
    n = len(re.findall(r'Node\s+\d+\s*:', t))
    n += len(re.findall(r'(?<![A-Za-z])#\d+\s*:', t))
    n += len(re.findall(r'^\|\s*\d+\s*\|', t, re.M))
    return n

SERIES = BASE / 'wiki/series'

# ── 1. Script's 5 "No Wiki" Lamborghini entries: real existence? ────────────
lam = {}
for name in ['huracan','aventador','gallardo','murcielago','murcilago','diablo','countach','miura','urus','revuelto']:
    d = SERIES / 'lamborghini' / name
    files = []
    if d.is_dir():
        for p in sorted(d.rglob('*.md')):
            t = p.read_text(encoding='utf-8', errors='ignore')
            files.append({'path': str(p.relative_to(BASE)), 'bytes': p.stat().st_size,
                          'nodes': count_nodes(t)})
    lam[name] = {'dir_exists': d.is_dir(), 'files': files}
out['lamborghini_pages'] = lam

# ── 2. Ferrari entries ─────────────────────────────────────────────────────
fer = {}
for p in sorted((SERIES / 'ferrari').rglob('*.md')):
    t = p.read_text(encoding='utf-8', errors='ignore')
    fer[str(p.relative_to(BASE))] = {'bytes': p.stat().st_size, 'nodes': count_nodes(t),
                                     'has_488': '488' in p.name.lower()}
out['ferrari_pages'] = fer

# ── 3. Aston Martin: DB11 + slug mismatch ──────────────────────────────────
am = {}
for dname in ['aston-martin', 'aston_martin']:
    d = SERIES / dname
    fs = []
    if d.is_dir():
        for p in sorted(d.rglob('*.md')):
            t = p.read_text(encoding='utf-8', errors='ignore')
            fs.append({'path': str(p.relative_to(BASE)), 'bytes': p.stat().st_size,
                       'nodes': count_nodes(t)})
    am[dname] = {'exists': d.is_dir(), 'files': fs}
out['aston_martin_pages'] = am

# ── 4. Porsche 911 + model-keyword alias probe ─────────────────────────────
p911 = SERIES / 'porsche/911/911.md'
if p911.exists():
    t = p911.read_text(encoding='utf-8', errors='ignore')
    out['porsche_911_content_head'] = t[:900]
    out['porsche_911_nodes'] = count_nodes(t)

# ── 5. script_generator with alternate model tokens ────────────────────────
probes = [
    ('Ferrari', '458 Italia'), ('Ferrari', '458'), ('Ferrari', '488 GTB'),
    ('Aston Martin', 'DB11'), ('aston-martin', 'DB11'),
    ('Porsche', '911'), ('porsche', '911'),
    ('McLaren', '720S'), ('McLaren', '570S'),
    ('Lamborghini', 'Huracan'), ('Lamborghini', 'Aventador'),
    ('Lamborghini', 'Gallardo'), ('Lamborghini', 'Murcielago'), ('Lamborghini', 'Diablo'),
    ('Tesla', 'Model 3'), ('Tesla', 'Model S'),
    ('Bugatti', 'Chiron'),
]
gp = []
for brand, model in probes:
    reads = []
    orig = Path.read_text
    def tr(self, *a, **k):
        reads.append(str(self))
        return orig(self, *a, **k)
    Path.read_text = tr
    try:
        r = sg.read_series_page(brand, model)
    except Exception as e:
        r = {'error': str(e)}
    finally:
        Path.read_text = orig
    f = next((rr.replace(str(BASE) + '/', '') for rr in reads if 'wiki/series' in rr), None)
    gp.append({'brand': brand, 'model': model,
               'file_read': f,
               'nodes': len(r.get('nodes', []) or []) if isinstance(r, dict) else 0,
               'production': r.get('production') if isinstance(r, dict) else None,
               'engine': r.get('engine') if isinstance(r, dict) else None})
out['generator_probes'] = gp

# ── 6. McLaren 720S page truth (HP fields) ─────────────────────────────────
p720 = SERIES / 'mclaren/mclaren-720s.md'
if p720.exists():
    t = p720.read_text(encoding='utf-8', errors='ignore')
    out['mclaren_720s_snippet'] = t[:1200]
    out['mclaren_720s_hp_questionmarks'] = t.count('?')

# ── 7. Bugatti Chiron page truth ───────────────────────────────────────────
pch = SERIES / 'bugatti/bugatti-chiron.md'
if pch.exists():
    out['bugatti_chiron_content'] = pch.read_text(encoding='utf-8', errors='ignore')[:600]

# ── 8. Porsche 911 script generator content check for wrong years ──────────
if p911.exists():
    t = p911.read_text(encoding='utf-8', errors='ignore')
    yrs = re.findall(r'(1[89]\d\d|20\d\d)\s*[–-]\s*(1[89]\d\d|20\d\d|present)', t)
    out['porsche_911_year_pairs'] = yrs

print(json.dumps(out, indent=2, ensure_ascii=False))
