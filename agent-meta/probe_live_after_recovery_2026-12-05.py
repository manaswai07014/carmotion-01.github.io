#!/usr/bin/env python3
"""Post-recovery evidence: homepage shows today's posts."""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import verify_live_deploy as v  # noqa: E402

st, body = v.http_text(v.LIVE_BASE + "/")
links = re.findall(r'href="(/news/2026/12/05/[^"]+)"', body)
print(f"homepage {st} bytes={len(body)}")
print(f"today links on homepage: {len(links)}")
for l in links:
    print(f"   {l}")

for slug in ("1982-delorean-dmc-12-driving-the-car-of-1980s-dreams",
             "why-its-so-easy-for-nascar-drivers-to-speed-on-pit-lane"):
    url = f"{v.LIVE_BASE}/news/2026/12/05/{slug}/"
    s, b = v.http_text(url)
    t = re.search(r"<title>(.*?)</title>", b or "", re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", b or "", re.S)
    print(f"\n{url}\n  status={s} bytes={len(b)}")
    print(f"  title={ (t.group(1).strip()[:110] if t else None) }")
    print(f"  h1={(re.sub(r'<[^>]+>','',h1.group(1)).strip()[:110] if h1 else None)}")

st, body = v.http_text(v.LIVE_BASE + "/sitemap.xml")
print(f"\nsitemap 2026/12/05 entries: {len(re.findall(r'/news/2026/12/05/', body or ''))}")
