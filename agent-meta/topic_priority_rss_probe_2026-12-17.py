#!/usr/bin/env python3
"""Read-only RSS v3 trend probe for 2026-12-17 topic-priority audit.

Uses trend_monitor_v3 helpers only. It never calls save_today_to_history(),
so the 7-day velocity baseline is not modified.
"""
import asyncio
import json
import sys
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
sys.path.insert(0, str(BASE / 'scripts'))
import trend_monitor_v3 as tm

results, source = asyncio.run(tm.fetch_all_rss(tm.KEYWORDS))
history = tm.load_history()
scored = [tm.score_keyword(r, history) for r in results]
scored.sort(key=lambda r: r.get('score', 0), reverse=True)
out = {
    'source': source,
    'history_read_only': True,
    'keywords': [
        {
            'keyword': r.get('keyword'),
            'score': r.get('score', 0),
            'velocity': r.get('velocity'),
            'sources': len(r.get('sources', [])),
            'articles': r.get('articles', 0),
            'recent_articles': r.get('recent_articles', 0),
            'weighted_count': r.get('weighted_count', 0),
            'status': r.get('status'),
            'error': r.get('error'),
        }
        for r in scored
    ],
}
(BASE / 'agent-meta' / 'topic_priority_rss_probe_2026-12-17.json').write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8'
)
for r in out['keywords']:
    print(
        f"{r['keyword']:<20} score={r['score']:>3} vel={r['velocity']}x "
        f"src={r['sources']} articles={r['articles']} status={r['status']}"
    )
