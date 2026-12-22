#!/usr/bin/env python3
"""Read-only competitor cache probe for 2026-12-17 topic-priority audit."""
import json
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
p = BASE / 'agent-meta' / 'competitor-cache.json'
d = json.loads(p.read_text(encoding='utf-8'))
print('timestamp', d.get('timestamp'))
for ch in ('kiz', 'moto'):
    block = d.get(ch, {})
    videos = block.get('videos', []) if isinstance(block, dict) else []
    shorts = [v for v in videos if v.get('is_short')]
    views_positive = sum(1 for v in shorts if (v.get('view_count') or v.get('viewCount') or 0) > 0)
    print(ch, 'all', len(videos), 'shorts', len(shorts), 'views_positive', views_positive)
    if shorts:
        print('sample keys', sorted(shorts[0].keys()))
