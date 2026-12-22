#!/usr/bin/env python3
"""Grep Tesla Model S wikitext table rows for Plaid / power specs. Read-only."""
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
print("=== table rows (start with |) mentioning Plaid or 1020/760/1050/1435 ===")
n = 0
for i, line in enumerate(lines):
    s = line.strip()
    if not s.startswith("|"):
        continue
    if re.search(r"Plaid", s) or re.search(r"(1020|1,?020|760|1050|1,?050|1435|1,?435)", s):
        if re.search(r"(hp|kW|PS|Nm|lb)", s, re.I):
            print(f"  L{i}: {s[:420]}")
            n += 1
            if n > 15:
                break
if not n:
    print("  none found")

print("\n=== search 'Motor output' / 'Specifications' headers ===")
for i, line in enumerate(lines):
    if re.search(r"^=+.*(Motor output|Specification|Performance)", line):
        print(f"  L{i}: {line.strip()[:160]}")
