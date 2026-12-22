#!/usr/bin/env python3
"""Grep Tesla Model S wikitext for Plaid variant-table power row. Read-only."""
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

title = "Tesla Model S"
url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
       "&rvslots=main&rvprop=content&titles=" + urllib.parse.quote(title))
req = urllib.request.Request(url, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
    data = json.loads(r.read())
wt = ""
for _, p in data.get("query", {}).get("pages", {}).items():
    revs = p.get("revisions") or []
    if revs:
        wt = revs[0].get("slots", {}).get("main", {}).get("*", "")

lines = wt.split("\n")
hits = 0
for n, line in enumerate(lines):
    if re.search(r"(1,?020|1020\s*hp|760\s*kW|1,?050\s*lb|1435\s*N)", line):
        s = line.strip()
        if len(s) < 500:
            print(f"  L{n}: {s}")
            hits += 1
            if hits > 12:
                break
if not hits:
    print("  no 1020 hp / 760 kW / 1050 lb-ft row found in wikitext")
    # fall back: print any line with 'Plaid' and 'hp'
    for n, line in enumerate(lines):
        if "Plaid" in line and re.search(r"\d{3,4}\s*(hp|PS|kW)", line):
            print(f"  L{n}: {line.strip()[:400]}")
