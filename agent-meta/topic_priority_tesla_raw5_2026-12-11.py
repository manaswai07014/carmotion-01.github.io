#!/usr/bin/env python3
"""Grep Tesla Model S wikitext for bare '1020' / 'Plaid' power context. Read-only."""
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
print("=== bare 1020 occurrences ===")
n = 0
for i, line in enumerate(lines):
    if "1020" in line.replace(",", ""):
        print(f"  L{i}: {line.strip()[:400]}")
        n += 1
        if n > 8:
            break
if not n:
    print("  none")

print("\n=== 'Plaid' lines containing a 3-4 digit number ===")
n = 0
for i, line in enumerate(lines):
    if "Plaid" in line and re.search(r"\d{3,4}", line):
        print(f"  L{i}: {line.strip()[:400]}")
        n += 1
        if n > 12:
            break
if not n:
    print("  none")

print("\n=== Plaid section header area (context) ===")
for i, line in enumerate(lines):
    if re.search(r"^==.*Plaid", line):
        for j in range(i, min(i + 14, len(lines))):
            print(f"  L{j}: {lines[j].strip()[:220]}")
        break
