#!/usr/bin/env python3
"""Fifth-pass: print full paragraphs + real h1/og:title for the items with thin descriptions."""
import json, re, ssl, urllib.request, gzip, zlib

SRC = '/home/hermes/car-evolution-project/agent-meta/gnews-meta4-2026-12-01.json'
OUT = '/home/hermes/car-evolution-project/agent-meta/gnews-meta5-2026-12-01.json'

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

res = []
for r in data:
    rec = dict(r)
    rec['real_title'] = None
    rec['h1'] = None
    rec['content_paras'] = []
    try:
        req = urllib.request.Request(r['url'], headers={
            'User-Agent': UA,
            'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
        })
        try:
            resp = urllib.request.urlopen(req, timeout=25, context=ssl.create_default_context())
        except ssl.SSLError:
            resp = urllib.request.urlopen(req, timeout=25, context=CTX)
        raw = decode_body(resp.read(900000), resp.headers.get('Content-Encoding'))
        text = raw.decode('utf-8', 'ignore')
        mt = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', text, re.I)
        if not mt:
            mt = re.search(r'<title[^>]*>(.*?)</title>', text, re.I | re.S)
        if mt:
            rec['real_title'] = re.sub(r'\s+', ' ', mt.group(1)).strip()
        mh = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.I | re.S)
        if mh:
            rec['h1'] = re.sub(r'<[^>]+>', '', mh.group(1)).strip()
        body = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', text, flags=re.I | re.S)
        paras = re.findall(r'<p[^>]*>(.*?)</p>', body, re.I | re.S)
        clean = []
        for p in paras:
            c = re.sub(r'<[^>]+>', '', p)
            c = re.sub(r'&[a-z]+;|&#\d+;', ' ', c)
            c = re.sub(r'\s+', ' ', c).strip()
            if len(c) > 110:
                clean.append(c)
        rec['content_paras'] = clean[:8]
    except Exception as ex:
        rec['fetch_err'] = f'{type(ex).__name__}: {str(ex)[:120]}'
    res.append(rec)
    print(f"### #{rec['num']} [{rec['source']}]")
    print(f"   real_title: {rec['real_title']}")
    print(f"   h1: {rec['h1']}")
    for p in rec['content_paras'][:5]:
        print(f"   * {p[:330]}")
    print()

json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(f"Wrote {OUT}")
