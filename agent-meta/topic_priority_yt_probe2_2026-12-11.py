#!/usr/bin/env python3
"""YouTube API quota probe #2 — 2026-12-11 — remaining corrected Top 8 candidates.
Read-only.
"""
import json, ssl, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py / scripts/topic_priority_v2.py. Read-only public
# YouTube Data API calls; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def load_api_key():
    for line in (BASE / ".env").read_text().splitlines():
        if line.startswith("GOOGLE_API_KEY="):
            return line.split("=", 1)[1].strip()
    return ""


KEY = load_api_key()
QUERIES = [
    "Tesla Plaid evolution",
    "Tesla Model 3 evolution",
    "Aston Martin DB9 evolution",
    "Aston Martin One-77 evolution",
    "Aston Martin Valkyrie evolution",
    "Bugatti Bolide evolution",
    "Bugatti Divo evolution",
    "McLaren 720S evolution",
    "Mercedes AMG GT evolution",
    "Tesla Model S Plaid evolution",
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
    except Exception as e:
        rec["status"] = "exception"
        rec["total"] = None
        rec["error"] = type(e).__name__
    out.append(rec)
    print(f"  {rec['status']}  total={rec['total']}  {q}")

(BASE / "agent-meta" / "topic_priority_yt_probe2_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
codes = [r["status"] for r in out]
print("429 count:", codes.count(429), "| statuses:", codes)
