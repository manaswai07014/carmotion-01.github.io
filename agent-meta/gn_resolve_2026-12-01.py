#!/usr/bin/env python3
"""Resolve Google News RSS redirect URLs to original article URLs (2026-12-01)."""
import sys, json, re
sys.path.insert(0, '/home/hermes/car-evolution-project/scripts')
from gnews_url_decoder import decode_google_news_url

BRIEF = '/home/hermes/car-evolution-project/agent-meta/daily-brief.md'
OUT = '/home/hermes/car-evolution-project/agent-meta/gnews-resolved-2026-12-01.json'

text = open(BRIEF, encoding='utf-8').read()
# Grab numbered entries
blocks = re.split(r'\n(?=\*\*\d+\. \[)', text)
results = {}
for b in blocks:
    m = re.match(r'\*\*(\d+)\. \[([^\]]+)\] (.+?)\*\*', b.strip())
    if not m:
        continue
    num, source, title = m.group(1), m.group(2), m.group(3)
    lm = re.search(r'🔗 (\S+)', b)
    link = lm.group(1) if lm else ''
    entry = {'num': int(num), 'source': source, 'title': title, 'brief_link': link}
    if 'news.google.com' in link:
        r = decode_google_news_url(link)
        entry['resolved'] = r.get('decoded_url') if r.get('status') else None
        entry['resolve_msg'] = None if r.get('status') else r.get('message')
    else:
        entry['resolved'] = link
    results[num] = entry

json.dump(results, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
for k in sorted(results, key=int):
    e = results[k]
    print(f"{k}. [{e['source']}] {e['title'][:70]}")
    print(f"   -> {e['resolved'] or 'FAILED: ' + str(e.get('resolve_msg'))}")
print(f"\nWrote {OUT}")
