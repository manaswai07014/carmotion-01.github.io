#!/usr/bin/env python3
"""Grep Tesla Model S wikitext for Plaid power figures + print all infobox field names.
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

# locate the automobile infobox
i = wt.find("{{Infobox")
print("=== infobox field names (Tesla Model S) ===")
if i >= 0:
    seg = wt[i:i + 6000]
    for m in re.finditer(r"^\|\s*([a-zA-Z_0-9 ]+)\s*=", seg, re.M):
        name = m.group(1).strip()
        if name in ("powerout", "power", "horsepower", "torque", "engine", "engine_make",
                    "production", "battery", "electric_range", "layout", "weight"):
            start = m.end()
            val = seg[start:start + 320].split("\n|")[0].split("\n")[0].strip()
            print(f"  {name:<16}= {val[:250]}")

print("\n=== lines mentioning Plaid power ===")
for line in wt.split("\n"):
    if re.search(r"Plaid", line) and re.search(r"(hp|kW|PS|torque|lb)", line, re.I):
        s = line.strip()
        if len(s) < 450:
            print(f"  > {s}")
