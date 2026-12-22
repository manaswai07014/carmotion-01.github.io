#!/usr/bin/env python3
"""Single YouTube Data API status probe (read-only) after the 11:05 production run.

Prints only HTTP status and totalResults. Never prints the API key.
"""
import json
import ssl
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

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE
url = (
    'https://www.googleapis.com/youtube/v3/search?part=snippet'
    '&q=' + urllib.parse.quote('McLaren 720S evolution')
    + '&type=video&order=viewCount&maxResults=1&key=' + key
)
try:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=20, context=ctx) as r:
        data = json.loads(r.read())
        print('status=HTTP', r.status, 'totalResults=', data.get('pageInfo', {}).get('totalResults'))
except urllib.error.HTTPError as e:
    body = e.read().decode('utf-8', 'replace')[:300]
    try:
        reason = json.loads(body).get('error', {}).get('message', '')
    except Exception:
        reason = body[:200]
    print('status=HTTP', e.code, 'reason=', reason)
except Exception as e:
    print('status=ERROR', type(e).__name__, str(e)[:160])
