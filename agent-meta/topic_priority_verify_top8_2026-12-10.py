#!/usr/bin/env python3
"""Manual verification of the script's raw Top 8 + generator probe + YT 429 check.
Read-only except for a single YouTube Data API probe (2 queries) to test for 429.
"""
import json, re, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
WIKI = BASE / "wiki" / "series"
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:)", re.M)
NODE_EMOJI_RE = re.compile(re.escape("\U0001F17F\uFE0F"))
HP_LINE_RE = re.compile(r"(?mi)^\s*(?:[•\-*]\s*)?(?:馬力資料|Horsepower|Power|HP)\s*[:：]?\s*([^\n|]+)")
HP_NUM_RE = re.compile(r"\d{2,4}\s*(?:hp|PS\b|bhp|cv)", re.I)

def nc(t):
    return max(len(NODE_RE.findall(t)), len(NODE_EMOJI_RE.findall(t)))

def hc(t):
    return sum(1 for m in HP_LINE_RE.finditer(t) if HP_NUM_RE.search(m.group(1)))

CANDIDATES = [
    ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
    ("Porsche", "Panamera"), ("Porsche", "Taycan"),
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
]

print("=" * 78)
print("A) MANUAL WIKI CHECK — every rglob page whose path contains the model tokens")
print("=" * 78)
for brand, model in CANDIDATES:
    slug = brand.lower()
    toks = [t for t in re.sub(r"[^a-z0-9]+", " ", model.lower()).split() if len(t) > 1]
    bdir = WIKI / slug
    print(f"\n### {brand} {model}   (tokens={toks}, dir={bdir})")
    if not bdir.exists():
        print("   BRAND DIR MISSING -> true gap")
        continue
    found = []
    for f in bdir.rglob("*.md"):
        st = re.sub(r"[^a-z0-9]+", " ", (f.stem + " " + str(f.parent.relative_to(bdir))).lower())
        # loose: any token match
        if any(t in st.split() for t in toks) or all(t in st.split() for t in toks):
            txt = f.read_text(encoding="utf-8", errors="replace")
            found.append((str(f.relative_to(BASE)), f.stat().st_size, nc(txt), hc(txt),
                          f.parent.parent == WIKI))
    if not found:
        print("   NO MATCHING PAGE -> true gap")
    for p, b, n, h, flat in sorted(found):
        tag = "GENERATOR-FLAT" if flat else "NESTED(gen-unreachable)"
        print(f"   {'*' if flat else ' '} {p:52} {b:>5}B nodes={n} hp={h} [{tag}]")

print("\n" + "=" * 78)
print("B) GENERATOR PROBE — script_generator.read_series_page() real call")
print("=" * 78)
for brand, model in CANDIDATES:
    try:
        res = sg.read_series_page(brand.lower(), model)
    except Exception as e:
        print(f"{brand} {model:14} -> ERROR {e}")
        continue
    if res is None:
        print(f"{brand} {model:14} -> NO PAGE")
        continue
    nodes = res.get("nodes") or res.get("generations") or []
    n = len(nodes) if isinstance(nodes, list) else "?"
    print(f"{brand} {model:14} -> REACHABLE nodes={n} keys={sorted(res.keys())[:6]}")
    if isinstance(nodes, list) and nodes:
        for nd in nodes[:3]:
            if isinstance(nd, dict):
                print(f"       e.g. {str(nd.get('name') or nd.get('model') or nd)[:70]} | "
                      f"hp={nd.get('horsepower') or nd.get('hp') or nd.get('power') or '?'} | "
                      f"years={nd.get('years') or nd.get('year') or nd.get('production') or '?'}")

print("\n" + "=" * 78)
print("C) YOUTUBE API 429 PROBE (2 queries only)")
print("=" * 78)
import os, requests
key = ""
env = BASE / ".env"
if env.exists():
    for line in env.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("GOOGLE_API_KEY="):
            key = line.split("=", 1)[1].strip().strip('"').strip("'")
if not key:
    key = os.environ.get("GOOGLE_API_KEY", "")
print(f"   key present: {bool(key)}")
if key:
    for q in ["Porsche 911 evolution", "BMW M3 evolution"]:
        try:
            r = requests.get("https://www.googleapis.com/youtube/v3/search",
                             params={"key": key, "q": q, "type": "video", "part": "snippet",
                                     "maxResults": 1, "videoDuration": "short"},
                             timeout=20)
            print(f"   {q:28} HTTP {r.status_code} total={r.json().get('pageInfo',{}).get('totalResults','?') if r.status_code==200 else r.text[:120]}")
        except Exception as e:
            print(f"   {q:28} ERROR {e}")
