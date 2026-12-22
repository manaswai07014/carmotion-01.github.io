#!/usr/bin/env python3
"""Wikipedia infobox verification for the corrected Top 8 candidates — 2026-12-11.

Read-only: fetches wikitext via the Wikipedia API (action=query&prop=revisions)
and prints production / engine / power fields for ground-truthing the wiki
pages before recommending them.
"""
import json, ssl, urllib.parse, urllib.request
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
CTX = ssl.create_default_context()
# TLS verification disabled on purpose: matches the project's existing convention in
# scripts/trend_monitor_v3.py / scripts/topic_priority_v2.py. Read-only public
# Wikipedia API reads; no credentials are sent to a custom host.
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
UA = "CarEvolutionAudit/1.0 (read-only verification)"

PAGES = {
    "Tesla Model S": "Tesla Model S",
    "Tesla Plaid": "Tesla Model S Plaid",
    "Tesla Model 3": "Tesla Model 3",
    "BMW M3": "BMW M3",
    "Porsche 911": "Porsche 911",
    "Aston Martin DBS": "Aston Martin DBS",
    "Aston Martin DB11": "Aston Martin DB11",
    "McLaren 720S": "McLaren 720S",
    "Bugatti Chiron": "Bugatti Chiron",
    "Ferrari 458 Italia": "Ferrari 458",
}


def fetch(title):
    url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
           "&rvslots=main&rvprop=content&titles=" + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        data = json.loads(r.read())
    pages = data.get("query", {}).get("pages", {})
    for _, p in pages.items():
        if p.get("missing"):
            return {"missing": True}
        revs = p.get("revisions") or []
        if not revs:
            return {"missing": True}
        return {"title": p.get("title"), "wikitext": revs[0].get("slots", {}).get("main", {}).get("*", "")}
    return {"missing": True}


def fields(txt):
    out = {}
    for key in ("production", "engine", "engine_make", "power", "hp", "layout", "weight"):
        m = re.search(r"\|\s*" + key + r"\s*=\s*([^\n|]+)", txt, re.I)
        if m:
            out[key] = m.group(1).strip()
    m = re.search(r"\|\s*production\s*=\s*([^\n]+)", txt, re.I)
    if m:
        out["production_raw"] = m.group(1).strip()[:200]
    m = re.search(r"\|\s*engine\s*=\s*([^\n]+)", txt, re.I)
    if m:
        out["engine_raw"] = m.group(1).strip()[:200]
    m = re.search(r"\|\s*power\s*=\s*([^\n]+)", txt, re.I)
    if m:
        out["power_raw"] = m.group(1).strip()[:250]
    return out


import re  # noqa: E402

res = {}
for label, title in PAGES.items():
    try:
        d = fetch(title)
        if d.get("missing"):
            print(f"{label:<22} -> Wikipedia page MISSING for '{title}'")
            res[label] = {"missing": True}
            continue
        f = fields(d["wikitext"])
        res[label] = {"page": d["title"], **f}
        print(f"{label:<22} page={d['title']}")
        print(f"{'':<22} prod={f.get('production_raw')!r}")
        print(f"{'':<22} eng ={f.get('engine_raw')!r}")
        print(f"{'':<22} power={f.get('power_raw')!r}")
    except Exception as e:
        print(f"{label:<22} -> ERROR {type(e).__name__}: {e}")
        res[label] = {"error": str(e)}

(BASE / "agent-meta" / "topic_priority_wiki_verify_2026-12-11.json").write_text(
    json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
