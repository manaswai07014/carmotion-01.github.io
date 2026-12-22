#!/usr/bin/env python3
"""YT probe — supplement missing candidates (quota-aware, small batch)."""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv  # noqa: E402

OUTF = BASE / "agent-meta/topic_priority_yt_probe_2026-12-08.json"
key = tpv.load_api_key()
existing = json.loads(OUTF.read_text(encoding="utf-8")) if OUTF.exists() else {}

EXTRA = [
    ("Tesla", "Model 3"), ("Tesla", "Model X"), ("Tesla", "Model Y"),
    ("Tesla", "Cybertruck"), ("Tesla", "Plaid"),
    ("Porsche", "918 Spyder"), ("Porsche", "Carrera GT"),
    ("Bugatti", "Tourbillon"), ("Bugatti", "Centodieci"),
    ("McLaren", "675LT"), ("McLaren", "P1"),
    ("Nissan", "GT-R R34"), ("Honda", "NSX"),
    ("Toyota", "Land Cruiser"),
]

for brand, model in EXTRA:
    k = f"{brand}|{model}"
    if k in existing:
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
    existing[k] = entry
    print(f"{brand} {model}: status={entry['status']} total={entry['total']}")

OUTF.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
codes = {}
for v in existing.values():
    codes[str(v["status"])] = codes.get(str(v["status"]), 0) + 1
print("TOTAL entries:", len(existing), "STATUS_CODES:", json.dumps(codes))
