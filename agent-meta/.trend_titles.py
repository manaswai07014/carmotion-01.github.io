#!/usr/bin/env python3
"""Read-only: capture article titles for top RSS keywords (grounding for recommendations).
No writes to history. Writes only agent-meta/.trend_titles.json
"""
import asyncio
import json
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

# NOTE on xml_unsafe_parse lint: stdlib xml.etree.ElementTree does NOT expand
# external entities (no XXE / billion-laughs support like lxml with a
# DTD-loading parser). The only XML parsed here is fetched from a fixed
# first-party URL (news.google.com RSS), never user-supplied input.
# This mirrors scripts/trend_monitor_v3.py which uses the same parser.

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import trend_monitor_v3 as t  # noqa: E402

OUT = BASE / "agent-meta" / ".trend_titles.json"
TOP_KWS = ["Porsche 911", "hypercar", "Tesla Model 3", "Ferrari", "BMW M3", "Lamborghini"]


def fetch_titles(kw, limit=8):
    query = t.NEWS_QUERIES.get(kw, f"{kw} news")
    url = t.RSS_BASE_URL.format(q=urllib.parse.quote(query))
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20, context=t.CTX).read()
    root = ET.fromstring(raw)
    now = datetime.now(timezone.utc)
    out = []
    for item in root.findall(".//item"):
        title_el = item.find("title")
        link_el = item.find("link")
        src_el = item.find("source")
        pub = None
        for child in item:
            tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
            if tag in ("pubDate", "date"):
                pub = child.text
                break
        age_h = None
        if pub:
            try:
                import email.utils
                p = email.utils.parsedate_to_datetime(pub)
                age_h = (now - p.replace(tzinfo=timezone.utc)).total_seconds() / 3600
            except Exception:
                pass
        out.append({
            "title": (title_el.text or "")[:150] if title_el is not None else "",
            "source": src_el.text.strip() if src_el is not None and src_el.text else "",
            "age_hours": round(age_h, 1) if age_h is not None else None,
            "link": link_el.text if link_el is not None else "",
        })
    return out[:limit]


def main():
    data = {}
    for kw in TOP_KWS:
        try:
            data[kw] = fetch_titles(kw)
        except Exception as e:
            data[kw] = [{"error": str(e)[:120]}]
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    for kw in TOP_KWS:
        print("===", kw, "===")
        for a in data[kw]:
            if "error" in a:
                print("  ERROR:", a["error"])
                continue
            flag = "RECENT" if (a["age_hours"] is not None and a["age_hours"] <= 24) else "older"
            print("  [%s] %s | %s" % (flag, a["source"], a["title"]))
    print("OUT:", str(OUT))


if __name__ == "__main__":
    main()
