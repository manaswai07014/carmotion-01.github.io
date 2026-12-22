#!/usr/bin/env python3
"""Probe YouTube Data API for the candidate set, record HTTP status per query."""
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv  # noqa: E402

key = tpv.load_api_key()
trends = tpv.load_trend_report()
cands = tpv.expand_candidates(trends)

# candidate set: all models of the brands that matter for the corrected top band
WANT_BRANDS = {"Ferrari", "Porsche", "Lamborghini", "McLaren", "Bugatti", "BMW",
               "Mercedes", "Toyota", "Nissan", "Honda", "Tesla", "Audi", "Ford",
               "Aston Martin", "Koenigsegg", "Range Rover", "Chevrolet", "Dodge"}

results = {}
for brand, model, _t in cands:
    if brand not in WANT_BRANDS:
        continue
    q = f"{brand} {model} evolution"
    url = ("https://www.googleapis.com/youtube/v3/search?"
           + urllib.parse.urlencode({"part": "snippet", "q": q, "maxResults": 5,
                                     "key": key, "type": "video"}))
    entry = {}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read())
            entry["status"] = r.status
            entry["total"] = data.get("pageInfo", {}).get("totalResults", 0)
    except urllib.error.HTTPError as e:
        entry["status"] = e.code
        entry["total"] = 0
        entry["err"] = e.reason
    except Exception as e:
        entry["status"] = "EXC"
        entry["total"] = 0
        entry["err"] = f"{type(e).__name__}: {e}"
    results[f"{brand}|{model}"] = entry
    print(f"{brand} {model}: status={entry['status']} total={entry['total']}")

out = BASE / "agent-meta/topic_priority_yt_probe_2026-12-08.json"
out.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
codes = {}
for v in results.values():
    codes[str(v["status"])] = codes.get(str(v["status"]), 0) + 1
print("STATUS_CODES:", json.dumps(codes))
print("WROTE:", out)
