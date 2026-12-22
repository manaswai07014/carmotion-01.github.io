#!/usr/bin/env python3
"""Topic Priority V2 — Tesla Model S Plaid node data verification — 2026-12-11.

Compares the wiki node (wiki/series/tesla/tesla-models.md, "Tesla Model S Plaid")
against the Wikipedia infobox for Tesla Model S Plaid, because the wiki page
uses the "🅿️ #N:" node format that script_generator cannot parse (NEW DEFECT 12/13).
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

wiki = (BASE / "wiki" / "series" / "tesla" / "tesla-models.md").read_text(encoding="utf-8")

# extract the Model S Plaid node block
m = re.search(r"(🅿️ #\d+: Tesla Model S Plaid.*?)(?=🅿️ #\d+:|§|\Z)", wiki, re.S)
node = m.group(1) if m else "NOT FOUND"
print("=== wiki node (Tesla Model S Plaid) ===")
print(node.strip()[:900])

# also list every node header in the page
heads = re.findall(r"🅿️ #(\d+):\s*([^\n—]+?)\s*—\s*([^\n]+)", wiki)
print("\n=== all node headers in tesla-models.md ===")
for n, name, hp in heads:
    print(f"  #{n} {name} — {hp}")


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
        if box[k] == "\n" and depth == 0 and re.match(r"\|\s*\w+\s*=", box[k + 1:k + 8]):
            break
        out.append(box[k])
        k += 1
    v = "".join(out).strip()
    v = re.sub(r"<ref[^>]*>.*?</ref>", "", v, flags=re.S)
    v = re.sub(r"<[^>]+>", "", v).replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", v).strip()[:300] or None


got = fetch("Tesla Model S Plaid")
if got:
    page, wt = got
    box = infobox(wt)
    print(f"\n=== Wikipedia infobox: {page} ===")
    for k in ("production", "powerout", "horsepower", "torque", "layout", "weight",
              "battery", "electric_range"):
        val = field(box, k)
        if val:
            print(f"  {k:<14}= {val}")
else:
    print("\nWikipedia page MISSING")
