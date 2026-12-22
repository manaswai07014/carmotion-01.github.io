#!/usr/bin/env python3
"""Verify all 20 resolved direct links are LIVE + extract og:description for summaries."""
import json, re, ssl, urllib.request, urllib.error, concurrent.futures

SRC = '/home/hermes/car-evolution-project/agent-meta/gnews-resolved-2026-12-01.json'
OUT = '/home/hermes/car-evolution-project/agent-meta/gnews-verified-2026-12-01.json'

# Some auto-site feeds ship with incomplete cert chains; we try the secure
# default first and only fall back to an unverified context on SSL errors
# (same pattern as scripts/daily_news_fetcher.py).
STRICT_CTX = ssl.create_default_context()
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

data = json.load(open(SRC, encoding='utf-8'))

META_RE = [
    r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\']',
    r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']',
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']description["\']',
]


def check(num):
    e = data[num]
    url = e['resolved']
    rec = {'num': int(num), 'source': e['source'], 'title': e['title'],
           'url': url, 'status': None, 'http_code': None, 'desc': None}
    if not url:
        rec['status'] = 'NO_URL'
        return rec
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': UA,
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        try:
            with urllib.request.urlopen(req, timeout=20, context=STRICT_CTX) as resp:
                rec['http_code'] = resp.status
                raw = resp.read(600000).decode('utf-8', 'ignore')
        except ssl.SSLError:
            with urllib.request.urlopen(req, timeout=20, context=CTX) as resp:
                rec['http_code'] = resp.status
                raw = resp.read(600000).decode('utf-8', 'ignore')
        rec['status'] = 'LIVE'
        for pat in META_RE:
            m = re.search(pat, raw, re.I)
            if m:
                d = re.sub(r'\s+', ' ', m.group(1)).strip()
                if len(d) > 30:
                    rec['desc'] = d[:600]
                    break
        if not rec['desc']:
            rec['desc'] = None
    except urllib.error.HTTPError as ex:
        rec['http_code'] = ex.code
        rec['status'] = f'HTTP_{ex.code}'
    except Exception as ex:
        rec['status'] = f'ERR_{type(ex).__name__}'
        rec['err'] = str(ex)[:160]
    return rec


with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    recs = list(ex.map(check, data.keys()))

recs.sort(key=lambda r: r['num'])
json.dump(recs, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

live = sum(1 for r in recs if r['status'] == 'LIVE')
descs = sum(1 for r in recs if r.get('desc'))
print(f"LIVE {live}/{len(recs)} | with-description {descs}/{len(recs)}")
for r in recs:
    print(f"\n{r['num']}. [{r['source']}] {r['status']} http={r['http_code']}")
    print(f"   T: {r['title'][:100]}")
    print(f"   D: {(r.get('desc') or 'NONE')[:320]}")
print(f"\nWrote {OUT}")
