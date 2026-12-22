#!/usr/bin/env python3
"""Read-only probe: production candidate expansion + raw Top 8 news-hit attribution."""
import re
import sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import topic_priority_v2 as tp

trend = tp.load_trend_report()
print('=== PARSED TREND DICT (production) ===')
for k, v in trend.items():
    print(f'  {k}: {v}')

cands = tp.expand_candidates(trend)
print()
print('=== PRODUCTION CANDIDATE POOL ===')
for i, (b, m, s) in enumerate(cands, 1):
    print(f'  {i:>2}. {b} {m} (trend={s})')

print()
print('=== RAW TOP 8 — WHICH BRIEF ITEMS EACH NEWS HIT COMES FROM ===')
news = tp.load_daily_news()
raw = [
    ('Tesla', 'Model S'), ('Tesla', 'Roadster'), ('Ferrari', '458 Italia'),
    ('Ferrari', '488 GTB'), ('Ferrari', 'F40'), ('Ferrari', 'LaFerrari'),
    ('Ferrari', '812 Superfast'), ('BMW', 'M3'),
]
for brand, model in raw:
    ml, bl = model.lower(), brand.lower()
    hits = [n for n in news if ml in n.lower() or bl in n.lower()]
    print(f'-- {brand} {model}: {len(hits)} raw hit(s)')
    for h in hits:
        which = []
        if ml in h.lower():
            which.append('model-token')
        if bl in h.lower():
            which.append('brand-only')
        print(f'     [{"/".join(which)}] {h[:110]}')
