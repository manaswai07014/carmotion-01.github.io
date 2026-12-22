#!/usr/bin/env python3
"""Extract the full Plaid performance sentence from the Wikipedia Tesla Model S extract.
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

url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=extracts"
       "&explaintext=1&titles=" + urllib.parse.quote("Tesla Model S"))
req = urllib.request.Request(url, headers={"User-Agent": UA})
with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
    d = json.loads(r.read())
txt = ""
for _, p in d.get("query", {}).get("pages", {}).items():
    txt = p.get("extract", "")

idx = txt.find("760 kW")
print("=== context around the Plaid power sentence ===")
print(txt[max(0, idx - 700): idx + 900].replace("\n", " "))
