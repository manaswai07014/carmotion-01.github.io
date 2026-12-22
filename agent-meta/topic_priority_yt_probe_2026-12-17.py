#!/usr/bin/env python3
"""Targeted YouTube Data API probe for the unverified-YT candidates (read-only).

Prints HTTP status + totalResults per query. Never prints the API key.
"""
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
    'Tesla Model 3 evolution',
    'Tesla Model X evolution',
    'Tesla Model Y evolution',
    'Tesla Plaid evolution',
    'Aston Martin DBS evolution',
    'Aston Martin Valkyrie evolution',
    'Aston Martin DB11 evolution',
    'Aston Martin DB9 evolution',
    'Mercedes AMG GT evolution',
    'Mercedes C63 AMG evolution',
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
        body = e.read().decode('utf-8', 'replace')[:300]
        try:
            reason = json.loads(body).get('error', {}).get('message', '')
        except Exception:
            reason = body[:200]
        row['http'] = e.code
        row['reason'] = reason
    except Exception as e:
        row['http'] = 'ERROR'
        row['reason'] = f'{type(e).__name__}: {str(e)[:120]}'
    out.append(row)
    print(row)

(BASE / 'agent-meta' / 'topic_priority_yt_probe_2026-12-17.json').write_text(
    json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8'
)
