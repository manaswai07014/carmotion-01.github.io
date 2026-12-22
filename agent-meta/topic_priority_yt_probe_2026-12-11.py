#!/usr/bin/env python3
"""YouTube API quota probe — 2026-12-11 (post topic_priority_v2 run).

Purpose: verify HTTP 200 vs 429 for a small set of queries used by the
corrected Top 8, so we never quote a silent total=0 as "no demand".
Read-only.
"""
import json, ssl, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py and scripts/topic_priority_v2.py (same Google/YouTube
# endpoints). Read-only public API calls only; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def load_api_key():
    for line in (BASE / ".env").read_text().splitlines():
        if line.startswith("GOOGLE_API_KEY="):
            return line.split("=", 1)[1].strip()
    return ""


KEY = load_api_key()
QUERIES = [
    "Mercedes C63 AMG evolution",
    "Aston Martin DB11 evolution",
    "Aston Martin DBS evolution",
    "Aston Martin Vantage evolution",
    "Bugatti Chiron evolution",
    "Tesla Model S evolution",
    "BMW M3 evolution",
    "Porsche 911 evolution",
    "McLaren 720S evolution",
    "Nissan GT-R R35 evolution",
]

out = []
for q in QUERIES:
    url = ("https://www.googleapis.com/youtube/v3/search"
           f"?part=snippet&q={urllib.parse.quote(q)}&type=video"
           f"&order=viewCount&maxResults=3&key={KEY}")
    rec = {"query": q}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15, context=CTX) as r:
            data = json.loads(r.read())
            rec["status"] = r.status
            rec["total"] = data.get("pageInfo", {}).get("totalResults", 0)
    except urllib.error.HTTPError as e:
        rec["status"] = e.code
        rec["total"] = None
        rec["error"] = "HTTPError"
    except Exception as e:
        rec["status"] = "exception"
        rec["total"] = None
        rec["error"] = type(e).__name__
    out.append(rec)
    print(f"  {rec['status']}  total={rec['total']}  {q}")

(BASE / "agent-meta" / "topic_priority_yt_probe_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
codes = [r["status"] for r in out]
print("429 count:", codes.count(429), "| statuses:", codes)
