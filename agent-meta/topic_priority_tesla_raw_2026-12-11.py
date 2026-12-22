#!/usr/bin/env python3
"""Grep the raw Tesla Model S Plaid wikitext for power/torque figures — 2026-12-11.

Read-only. Confirms the 1,020 hp / 1,050 lb-ft figures used by
wiki/series/tesla/tesla-models.md node #2.
"""
import re, ssl, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py / scripts/topic_priority_v2.py. Read-only public
# Wikipedia API reads; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = "CarEvolutionAudit/1.0 (read-only verification)"

title = "Tesla Model S Plaid"
url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
       "&rvslots=main&rvprop=content&titles=" + urllib.parse.quote(title))
req = urllib.request.Request(url, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
    data = __import__("json").loads(r.read())

wt = ""
for _, p in data.get("query", {}).get("pages", {}).items():
    revs = p.get("revisions") or []
    if revs:
        wt = revs[0].get("slots", {}).get("main", {}).get("*", "")

print(f"wikitext length: {len(wt)} chars")
print("\n=== lines containing power figures ===")
for line in wt.split("\n"):
    if re.search(r"(1,?020|1020|760|1,?050|1050|1\.99|322)", line):
        s = line.strip()
        if len(s) < 400:
            print(f"  {s}")
