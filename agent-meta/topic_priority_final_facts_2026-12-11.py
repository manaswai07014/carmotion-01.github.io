#!/usr/bin/env python3
"""Topic Priority V2 — final fact checks for the 3 recommended picks. Read-only."""
import json, re, ssl, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py / scripts/topic_priority_v2.py. Read-only public
# Wikipedia API reads; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = "CarEvolutionAudit/1.0 (read-only verification)"

PAGES = {
    "Aston Martin DBS Superleggera": "Aston Martin DBS Superleggera",
    "Aston Martin Vantage": "Aston Martin Vantage",
    "Porsche 911 GT3 RS": "Porsche 911 GT3 RS",
    "Ferrari 458 (F136 engine ref)": "Ferrari F136 engine",
}


def extract(title):
    url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=extracts"
           "&explaintext=1&redirects=1&titles=" + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        d = json.loads(r.read())
    q = d.get("query", {})
    red = q.get("redirects") or []
    for _, p in q.get("pages", {}).items():
        if p.get("missing"):
            return None, red, ""
        return p.get("title"), red, p.get("extract", "")
    return None, red, ""


PATTERNS = {
    "Aston Martin DBS Superleggera": [r"[^.\n]{0,200}production[^.\n]{0,160}",
                                      r"[^.\n]{0,160}power[^.\n]{0,160}",
                                      r"[^.\n]{0,160}\b\d{3}\s*(?:bhp|PS|hp)\b[^.\n]{0,120}"],
    "Aston Martin Vantage": [r"[^.\n]{0,200}production[^.\n]{0,160}",
                             r"[^.\n]{0,160}\b\d{3}\s*(?:bhp|PS|hp)\b[^.\n]{0,120}"],
    "Porsche 911 GT3 RS": [r"[^.\n]{0,200}production[^.\n]{0,160}",
                           r"[^.\n]{0,160}\b\d{3}\s*(?:bhp|PS|hp)\b[^.\n]{0,120}"],
    "Ferrari 458 (F136 engine ref)": [r"[^.\n]{0,200}\b465\b[^.\n]{0,160}",
                                      r"[^.\n]{0,200}\b570\b[^.\n]{0,160}"],
}

for label, title in PAGES.items():
    page, red, txt = extract(title)
    print(f"### {label} -> page={page} redirects={red} extract={len(txt)}")
    seen = set()
    for pat in PATTERNS[label]:
        for m in re.finditer(pat, txt, re.I):
            s = m.group(0).strip()[:300]
            if s not in seen:
                seen.add(s)
                print(f"   > {s}")
            if len(seen) > 4:
                break
    print()
