#!/usr/bin/env python3
"""Topic Priority V2 — invisible-story Wikipedia verification — 2026-12-11.

Checks Wikipedia existence + infobox facts for today's real news stories that
are structurally invisible to BRAND_SERIES (so they cannot enter the ranking),
plus powerout for the corrected Top 8 candidates.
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

PAGES = {
    # powerout for corrected Top 8
    "Tesla Model S": "Tesla Model S",
    "Tesla Plaid": "Tesla Model S Plaid",
    "Tesla Model 3": "Tesla Model 3",
    "BMW M3": "BMW M3",
    # invisible stories from today's brief
    "Mercedes-AMG C53": "Mercedes-AMG C53",
    "Shelby Super Snake": "Shelby Super Snake",
    "Rivian R2": "Rivian R2",
    "Lucid Gravity": "Lucid Gravity",
    "Lucid Cosmos": "Lucid Cosmos",
    "Dodge Neon": "Dodge Neon",
    "Kia Seltos": "Kia Seltos",
    "Subaru Outback": "Subaru Outback",
    "Mazda CX-50": "Mazda CX-50",
    "Rolls-Royce Spectre": "Rolls-Royce Spectre",
    "Dodge Challenger TRX": "Dodge Challenger SRT Hellcat",
    "BMW E39 M5 Touring": "BMW M5",
}


def fetch(title):
    url = ("https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions"
           "&rvslots=main&rvprop=content&titles=" + urllib.parse.quote(title))
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        data = json.loads(r.read())
    for _, p in data.get("query", {}).get("pages", {}).items():
        if p.get("missing"):
            return None
        revs = p.get("revisions") or []
        if not revs:
            return None
        return p.get("title"), revs[0].get("slots", {}).get("main", {}).get("*", "")
    return None


def infobox(txt):
    i = txt.find("{{Infobox")
    if i < 0:
        return ""
    depth = 0
    for j in range(i, len(txt) - 1):
        if txt[j:j + 2] == "{{":
            depth += 1
        elif txt[j:j + 2] == "}}":
            depth -= 1
            if depth == 0:
                return txt[i:j + 2]
    return txt[i:i + 5000]


def field(box, name):
    m = re.search(r"\|\s*" + name + r"\s*=\s*", box, re.I)
    if not m:
        return None
    start = m.end()
    depth = 0
    out = []
    k = start
    while k < len(box):
        if box[k:k + 2] == "{{":
            depth += 1
        elif box[k:k + 2] == "}}":
            if depth == 0:
                break
            depth -= 1
        if box[k] == "\n" and depth == 0:
            if re.match(r"\|\s*\w+\s*=", box[k + 1:k + 8]):
                break
        out.append(box[k])
        k += 1
    v = "".join(out).strip()
    v = re.sub(r"<ref[^>]*>.*?</ref>", "", v, flags=re.S)
    v = re.sub(r"<[^>]+>", "", v)
    v = v.replace("&nbsp;", " ")
    v = re.sub(r"\s+", " ", v).strip()
    return v[:280] or None


res = {}
for label, title in PAGES.items():
    try:
        got = fetch(title)
        if not got:
            print(f"{label:<24} -> Wikipedia MISSING for '{title}'")
            res[label] = {"missing": True}
            continue
        page, wt = got
        box = infobox(wt)
        f = {k: field(box, k) for k in ("production", "engine", "engine_make", "power",
                                       "powerout", "horsepower", "torque", "layout")}
        res[label] = {"page": page, **f}
        print(f"{label:<24} page={page}")
        for k in ("production", "engine", "power", "powerout", "horsepower", "torque"):
            if f[k]:
                print(f"{'':<24} {k:<9}= {f[k]}")
    except Exception as e:
        print(f"{label:<24} -> ERROR {type(e).__name__}: {e}")
        res[label] = {"error": str(e)}

(BASE / "agent-meta" / "topic_priority_invisible_verify_2026-12-11.json").write_text(
    json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
