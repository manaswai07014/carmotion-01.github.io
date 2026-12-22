#!/usr/bin/env python3
"""Check Evo item #8 — RSS headline mentions Porsche 911 GT3 but resolved URL is a Corvette Z06 review."""
import re, ssl, urllib.request, gzip, zlib

URL = "https://www.evo.co.uk/corvette/z06/209313/chevrolet-corvette-z06-review-americas-911-gt3-is-unruly-and-not-in-a-good-way"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

req = urllib.request.Request(URL, headers={
    'User-Agent': UA, 'Accept': 'text/html,application/xhtml+xml,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9', 'Accept-Encoding': 'gzip, deflate'})
try:
    resp = urllib.request.urlopen(req, timeout=25, context=ssl.create_default_context())
except ssl.SSLError:
    resp = urllib.request.urlopen(req, timeout=25, context=CTX)
raw = resp.read(900000)
enc = (resp.headers.get('Content-Encoding') or '').lower()
if 'br' in enc:
    import brotli; raw = brotli.decompress(raw)
elif 'gzip' in enc:
    raw = gzip.decompress(raw)
elif 'deflate' in enc:
    try: raw = zlib.decompress(raw)
    except zlib.error: raw = zlib.decompress(raw, -zlib.MAX_WBITS)
text = raw.decode('utf-8', 'ignore')

for pat, label in [(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', 'og:title'),
                   (r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']', 'og:desc'),
                   (r'<title[^>]*>(.*?)</title>', '<title>')]:
    m = re.search(pat, text, re.I | re.S)
    print(f"{label}: {re.sub(chr(10),' ',m.group(1)).strip()[:300] if m else 'NONE'}")
m = re.search(r'<h1[^>]*>(.*?)</h1>', text, re.I | re.S)
print(f"h1: {re.sub(r'<[^>]+>','',m.group(1)).strip()[:250] if m else 'NONE'}")
body = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', text, flags=re.I | re.S)
paras = [re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', p)).strip()
         for p in re.findall(r'<p[^>]*>(.*?)</p>', body, re.I | re.S)]
good = [p for p in paras if len(p) > 110]
print("\n--- content paragraphs ---")
for p in good[:6]:
    print("*", p[:330], "\n")
