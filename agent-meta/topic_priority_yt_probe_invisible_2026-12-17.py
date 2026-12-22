#!/usr/bin/env python3
"""Targeted YouTube probe for today's structurally invisible news stories."""
import json
import ssl
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
key = ''
for line in (BASE / '.env').read_text(encoding='utf-8').splitlines():
    if line.startswith('GOOGLE_API_KEY='):
        key = line.split('=', 1)[1].strip()
        break
if not key:
    print('status=NO_KEY')
    raise SystemExit(0)

QUERIES = [
    'Rivian R2 evolution',
    'BMW iX4 evolution',
    'Citroen 2CV evolution',
    'REO Truck evolution',
    'Microverdi evolution',
    'KTM X-Bow evolution',
]
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
out = []
for q in QUERIES:
    url = (
        'https://www.googleapis.com/youtube/v3/search?part=snippet'
        '&q=' + urllib.parse.quote(q)
        + '&type=video&order=viewCount&maxResults=1&key=' + key
    )
    row = {'query': q}
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
            data = json.loads(r.read())
            row['http'] = r.status
            row['total'] = data.get('pageInfo', {}).get('totalResults')
    except urllib.error.HTTPError as e:
        row['http'] = e.code
    except Exception as e:
        row['http'] = 'ERROR'
        row['reason'] = f'{type(e).__name__}: {str(e)[:120]}'
    out.append(row)
    print(row)

(BASE / 'agent-meta' / 'topic_priority_yt_probe_invisible_2026-12-17.json').write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8'
)
