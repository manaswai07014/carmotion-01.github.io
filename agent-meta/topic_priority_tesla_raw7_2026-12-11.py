#!/usr/bin/env python3
"""Cross-verify Tesla Model S Plaid 1020 hp / 1.99 s via Wikipedia 'Palladium' section
and the plain-text extract API (action=query&prop=extracts). Read-only.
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


def api(params):
    url = "https://en.wikipedia.org/w/api.php?" + params
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        return json.loads(r.read())


# 1) plain text extract, grep for Plaid power numbers
d = api("action=query&format=json&prop=extracts&explaintext=1&titles=" +
        urllib.parse.quote("Tesla Model S"))
txt = ""
for _, p in d.get("query", {}).get("pages", {}).items():
    txt = p.get("extract", "")
print(f"extract length: {len(txt)}")
for m in re.finditer(r"[^.\n]{0,180}(1,?020|1020\s*hp|760\s*kW|1,?050\s*lb|1435\s*N|1\.99)[^.\n]{0,180}", txt):
    print("  >", m.group(0).strip()[:340])

# 2) section extract for 'Palladium (Plaid)'
d2 = api("action=query&format=json&prop=extracts&explaintext=1&section=0&titles=" +
         urllib.parse.quote("Tesla Model S Plaid"))
print("\n--- section 0 of Tesla Model S Plaid ---")
for _, p in d2.get("query", {}).get("pages", {}).items():
    ex = p.get("extract", "")
    print(ex[:1200] if ex else "(empty — redirect fragment page)")

# 3) search Wikipedia for an article containing Plaid power table
d3 = api("action=query&format=json&list=search&srsearch=" +
         urllib.parse.quote('"Model S Plaid" 1020 hp insource:/1,020/') + "&srlimit=5")
print("\n--- wikipedia search ---")
for s in d3.get("query", {}).get("search", []):
    print(f"  {s['title']}")
