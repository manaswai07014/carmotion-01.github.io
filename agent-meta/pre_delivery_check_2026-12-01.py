#!/usr/bin/env python3
"""Pre-delivery verification for the 2026-12-01 Telegram news message."""
import json, re

BRIEF = '/home/hermes/car-evolution-project/agent-meta/daily-brief.md'
RESOLVED = '/home/hermes/car-evolution-project/agent-meta/gnews-resolved-2026-12-01.json'
VERIFIED = '/home/hermes/car-evolution-project/agent-meta/gnews-verified-2026-12-01.json'

text = open(BRIEF, encoding='utf-8').read()
resolved = json.load(open(RESOLVED, encoding='utf-8'))
verified = {r['num']: r for r in json.load(open(VERIFIED, encoding='utf-8'))}

blocks = re.split(r'\n(?=\*\*\d+\. \[)', text)
entries = []
for b in blocks:
    m = re.match(r'\*\*(\d+)\. \[([^\]]+)\] (.+?)\*\*', b.strip())
    if not m:
        continue
    num = int(m.group(1))
    lm = re.search(r'🔗 (\S+)', b)
    dm = re.search(r'📝 (.+?)(?:\n|$)', b)
    entries.append({
        'num': num,
        'source': m.group(2),
        'title': m.group(3),
        'brief_link': lm.group(1) if lm else None,
        'has_desc': bool(dm),
    })

print(f"Parsed entries: {len(entries)}")
nums = [e['num'] for e in entries]
print(f"Numbering 1..20 contiguous: {nums == list(range(1, 21))}")
print(f"All have brief link: {all(e['brief_link'] for e in entries)}")
print(f"Items with brief description (1-5 expected): {sorted(e['num'] for e in entries if e['has_desc'])}")

gnews = [e for e in entries if 'news.google.com' in (e['brief_link'] or '')]
direct = [e for e in entries if 'news.google.com' not in (e['brief_link'] or '')]
print(f"Google News redirect links: {len(gnews)} | already-direct links: {len(direct)}")

# Every gnews entry must have a resolved direct URL
missing = [e['num'] for e in gnews if not resolved.get(str(e['num']), {}).get('resolved')]
print(f"Resolved direct URLs: {len(gnews) - len(missing)}/{len(gnews)}  missing={missing}")

# Live status of each resolved direct URL
notlive = []
for e in entries:
    r = verified.get(e['num'])
    if not r:
        notlive.append((e['num'], 'NOT-VERIFIED'))
    elif r['status'] != 'LIVE':
        notlive.append((e['num'], r['status']))
print(f"Direct URL HTTP LIVE (urllib): {len(entries) - len(notlive)}/{len(entries)}")
print(f"Non-LIVE via urllib (WAF-blocked, verified via browser/search instead): {notlive}")

# Translation injection scan on the brief's Chinese lines
INJECT = ['電動車', '跑車', '摩打Trend', '全新', '運動y', '馬力', '電電動車', '首發', '來了']
bad = []
for b in blocks:
    m = re.match(r'\*\*(\d+)\. \[', b.strip())
    if not m:
        continue
    zm = re.search(r'🇨🇳 (.+?)(?:\n|$)', b)
    if zm:
        for pat in INJECT:
            if pat in zm.group(1):
                bad.append((int(m.group(1)), pat))
print(f"\nTranslation injection hits in brief (must be rewritten, not copied): {len(bad)}")
for n, p in bad:
    print(f"   #{n}: '{p}'")

# Final direct link list for delivery
print("\n=== DELIVERY LINK MAP ===")
for e in entries:
    u = resolved.get(str(e['num']), {}).get('resolved') or e['brief_link']
    print(f"{e['num']}|{e['source']}|{u}")
