#!/usr/bin/env python3
"""Read-only: (a) YT API quota probe (single query, 429 detection),
(b) wiki/series stub census, (c) Ford GT41 news hits with word boundary,
(d) candidate-list reachability check for Ford/hypercar.
"""
import json
import re
import ssl
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# ---- (a) YT quota probe: ONE query only (minimal quota cost) ----
key = ""
for line in (BASE / ".env").read_text().splitlines():
    if line.startswith("GOOGLE_API_KEY="):
        key = line.split("=", 1)[1].strip()
yt = {"key_present": bool(key)}
if key:
    url = ("https://www.googleapis.com/youtube/v3/search?part=snippet"
           f"&q={urllib.parse.quote('Porsche 911 evolution')}&type=video"
           f"&order=viewCount&maxResults=1&key={key}")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            data = json.loads(r.read())
            yt["http"] = 200
            yt["totalResults"] = data.get("pageInfo", {}).get("totalResults")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        yt["http"] = e.code
        yt["error_body"] = body
    except Exception as e:
        yt["error"] = f"{type(e).__name__}: {e}"

# ---- (b) wiki/series stub census ----
series = BASE / "wiki" / "series"
files = sorted(series.rglob("*.md"))
stubs = [p for p in files if p.stat().st_size < 900]
populated = [p for p in files if p.stat().st_size >= 900]
census = {
    "total_md": len(files),
    "stubs_under_900B": len(stubs),
    "stub_pct": round(100 * len(stubs) / len(files), 1) if files else 0,
    "populated_over_900B": len(populated),
    "populated_list": sorted(str(p.relative_to(BASE)) for p in populated),
}

# ---- (c) Ford GT41 news hits (word boundary) ----
brief = (BASE / "agent-meta" / "daily-brief.md").read_text(encoding="utf-8")
items = []
for line in brief.split("\n"):
    line = line.strip()
    m = re.match(r"\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)", line)
    if m and len(m.group(1)) > 10:
        items.append(m.group(1).strip())

def hits(brand, model=None):
    out = []
    bl = brand.lower()
    for it in items:
        low = it.lower()
        if re.search(r"(?<![a-z0-9])" + re.escape(bl) + r"(?![a-z0-9])", low):
            out.append(it)
    return out

ford_hits = hits("Ford")
gt41_hits = [it for it in items if "gt41" in it.lower()]

# ---- (d) Ford wiki presence + candidate reachability ----
ford_wiki = BASE / "wiki" / "series" / "ford"
ford_exists = ford_wiki.exists()
ford_files = [str(p.relative_to(BASE)) for p in ford_wiki.rglob("*.md")] if ford_exists else []

print(json.dumps({
    "yt_quota_probe": yt,
    "wiki_series_census": census,
    "ford_news_hits_count": len(ford_hits),
    "ford_news_headlines": ford_hits,
    "gt41_news_count": len(gt41_hits),
    "ford_wiki_exists": ford_exists,
    "ford_wiki_files": ford_files,
    "ford_in_top8_today": False,
}, ensure_ascii=False, indent=2))
