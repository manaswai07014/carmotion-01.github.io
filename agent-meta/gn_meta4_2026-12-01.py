#!/usr/bin/env python3
"""Fourth-pass: pull first substantive paragraphs for items with thin/no descriptions."""
import json, re, ssl, urllib.request, urllib.error, gzip, zlib

SRC = '/home/hermes/car-evolution-project/agent-meta/gnews-meta3-2026-12-01.json'
OUT = '/home/hermes/car-evolution-project/agent-meta/gnews-meta4-2026-12-01.json'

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

BAD = {'china', 'china.', 'china news', 'the', ''}

res = []
for r in data:
    rec = dict(r)
    rec['paras'] = []
    d = (r.get('desc') or '').strip()
    if d.lower() in BAD or len(d) < 60:
        url = r['url']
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
            raw = decode_body(resp.read(900000), resp.headers.get('Content-Encoding'))
            text = raw.decode('utf-8', 'ignore')
            body = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', text, flags=re.I | re.S)
            paras = re.findall(r'<p[^>]*>(.*?)</p>', body, re.I | re.S)
            clean_paras = []
            for p in paras:
                c = re.sub(r'<[^>]+>', '', p)
                c = re.sub(r'&[a-z]+;|&#\d+;', ' ', c)
                c = re.sub(r'\s+', ' ', c).strip()
                if len(c) > 80 and c.lower() not in BAD:
                    clean_paras.append(c)
            rec['paras'] = clean_paras[:6]
        except Exception as ex:
            rec['fetch_err'] = f'{type(ex).__name__}: {str(ex)[:120]}'
    res.append(rec)
    print(f"#{rec['num']} [{rec['source']}] desc_len={len(r.get('desc') or '')} paras={len(rec['paras'])}")
    for p in rec['paras'][:4]:
        print(f"   - {p[:300]}")
    print()

json.dump(res, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(f"Wrote {OUT}")
