#!/usr/bin/env python3
"""Read-only probe: verify auto_wiki_ingestion.load_trends() corruption (BUG #5)
and recompute the true trend ranking from trend-report.md 'All Keywords'."""
import re
import sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))

report = (BASE / 'agent-meta' / 'trend-report.md').read_text(encoding='utf-8')

# 1) actual script output (import the real function)
try:
    import auto_wiki_ingestion as awi
    script_trends = awi.load_trends()
    brand_models = awi.BRAND_MODELS
except Exception as e:
    print('IMPORT_ERROR', repr(e))
    script_trends = {}
    brand_models = []

print('=== SCRIPT load_trends() OUTPUT (what the pipeline actually used) ===')
for k, v in sorted(script_trends.items(), key=lambda kv: -kv[1]):
    print(f'{k}: {v}')

# 2) TRUE values: strict regex on the 'All Keywords' section only
true_all = {}
in_all = False
for line in report.split('\n'):
    if line.startswith('## All Keywords'):
        in_all = True
        continue
    if in_all and line.startswith('## '):
        break
    if in_all:
        m = re.match(r'^- (.+?): (\d+)\s', line)
        if m:
            true_all[m.group(1).strip()] = int(m.group(2))

print('\n=== TRUE trend values (All Keywords section, strict regex) ===')
for k, v in true_all.items():
    print(f'{k}: {v}')

# 3) True brand-level trend for BRAND_MODELS keys (full-keyword match)
print('\n=== BRAND_MODELS true trend (full keyword match) ===')
true_brand = {}
for brand in brand_models:
    best = 0
    for kw, score in true_all.items():
        if brand.lower() in kw.lower() or kw.lower() in brand.lower():
            best = max(best, score)
    true_brand[brand] = best

for brand in brand_models:
    got = script_trends.get(brand, 0)
    want = true_brand.get(brand, 0)
    flag = 'OK' if got == want else 'CORRUPT'
    print(f'{brand}: script={got} true={want} [{flag}]')

# 4) inflate ratio of the top corrupted value vs true max
if script_trends:
    top_key = max(script_trends, key=script_trends.get)
    top_val = script_trends[top_key]
    true_max = max(true_all.values()) if true_all else 0
    ratio = (top_val / true_max) if true_max else 0
    print(f'\nTOP script trend key={top_key} value={top_val}; true max in report={true_max}; inflate={ratio:.2f}x')
