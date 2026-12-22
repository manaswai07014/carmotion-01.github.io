#!/usr/bin/env python3
"""Third-pass: fetch with gzip/brotli decompression for sites that compress responses."""
import json, re, ssl, urllib.request, urllib.error, gzip, zlib, io

SRC = '/home/hermes/car-evolution-project/agent-meta/gnews-meta2-2026-12-01.json'
OUT = '/home/hermes/car-evolution-project/agent-meta/gnews-meta3-2026-12-01.json'

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

data = json.load(open(SRC, encoding='utf-8'))

def decode_body(raw, enc):
    enc = (enc or '').lower()
    try:
        if 'br' in enc:
            import brotli
            return brotli.decompress(raw)
        if 'gzip' in enc:
            return gzip.decompress(raw)
        if 'deflate' in enc:
            try:
                return zlib.decompress(raw)
            except zlib.error:
                return zlib.decompress(raw, -zlib.MAX_WBITS)
    except Exception:
        pass
    return raw

def all_metas(raw_text):
    out = {}
    for m in re.finditer(r'<meta\s+([^>]+)>', raw_text, re.I):
        attrs = m.group(1)
        key = re.search(r'(?:property|name)\s*=\s*["\']([^"\']+)["\']', attrs, re.I)
        val = re.search(r'content\s*=\s*["\']([^"\']*)["\']', attrs, re.I)
        if key and val and key.group(1).lower() in (
            'og:description', 'description', 'twitter:description',
            'og:title', 'twitter:title', 'article:description'):
            out.setdefault(key.group(1).lower(), val.group(1))
    return out

def jsonld_desc(raw_text):
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', raw_text, re.I | re.S):
        try:
            obj = json.loads(m.group(1))
        except Exception:
            continue
        stack = obj if isinstance(obj, list) else [obj]
        for o in stack:
            if isinstance(o, dict):
                d = o.get('description')
                if isinstance(d, str) and len(d) > 40:
                    return d
    return None

res = []
for r in data:
    url = r['url']
    rec = {'num': r['num'], 'source': r['source'], 'title': r['title'], 'url': url,
           'status': None, 'http_code': None, 'desc': None, 'meta': {}}
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': UA,
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
        })
        try:
            resp = urllib.request.urlopen(req, timeout=25, context=ssl.create_default_context())
        except ssl.SSLError:
            resp = urllib.request.urlopen(req, timeout=25, context=CTX)
        rec['http_code'] = resp.status
        raw = resp.read(900000)
        raw = decode_body(raw, resp.headers.get('Content-Encoding'))
        text = raw.decode('utf-8', 'ignore')
        rec['status'] = 'LIVE'
        rec['meta'] = all_metas(text)
        d = (rec['meta'].get('og:description') or rec['meta'].get('description')
             or rec['meta'].get('twitter:description') or rec['meta'].get('article:description'))
        if not d:
            d = jsonld_desc(text)
        if not d:
            # last resort: first <p> with substantial text
            paras = re.findall(r'<p[^>]*>(.*?)</p>', text, re.I | re.S)
            for p in paras:
                clean = re.sub(r'<[^>]+>', '', p)
                clean = re.sub(r'\s+', ' ', clean).strip()
                if len(clean) > 90:
                    d = clean
                    break
        if d:
            rec['desc'] = re.sub(r'\s+', ' ', d).strip()[:700]
    except urllib.error.HTTPError as ex:
        rec['http_code'] = ex.code
        rec['status'] = f'HTTP_{ex.code}'
    except Exception as ex:
        rec['status'] = f'ERR_{type(ex).__name__}'
        rec['err'] = str(ex)[:160]
    res.append(rec)
    print(f"#{rec['num']} [{rec['source']}] {rec['status']} http={rec['http_code']}")
    print(f"   desc: {(rec['desc'] or 'NONE')[:380]}")
    print()

json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(f"Wrote {OUT}  ({sum(1 for r in res if r['desc'])}/{len(res)} got desc)")
