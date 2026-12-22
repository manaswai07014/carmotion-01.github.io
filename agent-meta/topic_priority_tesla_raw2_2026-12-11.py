#!/usr/bin/env python3
"""Check Tesla Model S Plaid page: redirect? + pull power figures from Tesla Model S infobox.
Read-only.
"""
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


def fetch(title):
    url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
           "&rvslots=main&rvprop=content&redirects=1&titles=" + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        data = json.loads(r.read())
    q = data.get("query", {})
    red = q.get("redirects") or []
    for _, p in q.get("pages", {}).items():
        if p.get("missing"):
            return None, red
        revs = p.get("revisions") or []
        if not revs:
            return None, red
        return (p.get("title"), revs[0].get("slots", {}).get("main", {}).get("*", "")), red


for title in ["Tesla Model S Plaid", "Tesla Model S"]:
    got, red = fetch(title)
    print(f"### {title}")
    if not got:
        print("   MISSING")
        continue
    page, wt = got
    print(f"   resolved page: {page} (redirects: {red})  wikitext={len(wt)} chars")
    for line in wt.split("\n"):
        if re.search(r"(powerout|power|torque|peak power|1020|1,?020|760|1,?050)", line, re.I):
            s = line.strip()
            if 5 < len(s) < 500:
                print(f"   > {s}")
    print()
