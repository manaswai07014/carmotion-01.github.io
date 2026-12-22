#!/usr/bin/env python3
"""Corrected Top-8 ranking for 2026-12-07 (read-only; production code untouched).

Method (per skill doctrine references/topic-priority-ranking-defects-2026-11-20.md):
  Trend   : RSS v3 real table (appendix of trend-report.md), model-specific where a
            model keyword exists, else brand-level, else 10 (script default).
  YT      : live YouTube API totals from probe log (min(total*0.02, 25)).
  News    : strict word-boundary MODEL-level hits on today's 20 brief titles (+URL),
            shared numeric codes excluded (718 -> Boxster only).
  Blue    : LIVE competitor table (2026-12-07 09:02) summed over both channels;
            cache fallback ONLY for brands with no LIVE row (label source).
  Recency : scoped to the competitor report Early Warning upload titles only.
  Wiki    : rglob over wiki/series + wiki/generations, node count in 3 formats.
"""
import re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = Path("/home/hermes/.hermes/cache/terminal-output/out-1796612904-1680253-2b10.log")

# ── trend: RSS v3 real appendix ───────────────────────────────
RSS_V3 = {
    "Porsche 911": 40, "BMW M3": 29, "hypercar": 23, "Nissan GT-R": 22,
    "GTR R35": 22, "Toyota Supra": 21, "Mercedes AMG": 21,
    "electric supercar": 21, "Ferrari": 20, "Lamborghini": 20, "Honda NSX": 20,
    "Tesla Model 3": 20, "GR Supra": 20, "drift car": 20,
    "Mazda RX-7": 0, "JDM": 0,
}
PYTRENDS = {
    "Ferrari": 64, "Lamborghini": 64, "Mercedes AMG": 51, "JDM": 48,
    "BMW M3": 42, "Porsche 911": 40, "Tesla Model 3": 19, "hypercar": 17,
    "Toyota Supra": 15, "GTR R35": 11, "drift car": 8, "GR Supra": 4,
    "Honda NSX": 2, "Nissan GT-R": 0, "Mazda RX-7": 0, "electric supercar": 0,
}

# ── YT live totals ────────────────────────────────────────────
yt_txt = LOG.read_text(errors="ignore")
YT = {}
for m in re.finditer(r"^\s{2}(.+?)\s+->\s+\{'total':\s*(\d+)", yt_txt, re.M):
    YT[m.group(1).strip()] = int(m.group(2))

# ── competitor LIVE (2026-12-07 09:02) + cache fallback ───────
LIVE = {"toyota": 48, "mercedes": 34, "honda": 30, "bmw": 29, "nissan": 25,
        "ferrari": 6, "porsche": 6, "lamborghini": 6, "rolls-royce": 3,
        "bugatti": 2, "mclaren": 1, "aston martin": 1, "maserati": 1, "bentley": 1}
CACHE = {"audi": 10, "tesla": 1, "ford": 55, "mazda": 8, "volkswagen": 16,
         "dodge": 26, "chevrolet": 30, "jeep": 7, "subaru": 8}

# ── early-warning upload titles (recency penalty scope) ───────
EARLY = ["Dodge Is Back: 7 Generations of NASCAR (2026-12-06)",
         "Iconic Cars vs Their OFFICIAL Concepts (2026-12-05)",
         "Fast & Furious: All of Dom’s Chargers (2026-12-03)",
         "Nissan Record Holders (2026-11-30)"]

SHARED_CODES = {"718": {"boxster"}}


def wb_hit(model, text):
    low = text.lower()
    ml = model.lower()
    pat = re.escape(ml).replace(r"\ ", r"[\s\-]+")
    if re.search(r"(?<![a-z0-9])" + pat + r"(?![a-z0-9])", low):
        return True
    toks = [t for t in re.findall(r"[a-z0-9]+", ml) if t not in {"r35", "gt", "s"}]
    if not toks:
        return False
    if len(toks) == 1 and toks[0].isdigit():
        allowed = SHARED_CODES.get(toks[0], set())
        return bool(allowed) and ml.split()[0] in allowed
    for t in toks:
        if t.isdigit() and len(t) <= 2:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            return True
    return False


def brief_items():
    txt = (BASE / "agent-meta/daily-brief.md").read_text()
    out, cur = [], None
    for line in txt.splitlines():
        m = re.match(r"^\*\*(\d+)\.\s+\[(.+?)\]\s*(.+?)\*\*\s*$", line.strip())
        if m:
            if cur:
                out.append(cur)
            cur = {"n": int(m.group(1)), "src": m.group(2), "title": m.group(3)}
        elif cur is not None and line.startswith("🔗"):
            cur["url"] = line.strip()[1:].strip()
    if cur:
        out.append(cur)
    return out


NODE_PATS = [re.compile(r"Node\s+\d+\s*:"), re.compile(r"#\d+\s*:"),
             re.compile(r"^\|\s*\d+\s*\|", re.M)]


def count_nodes(t):
    return max(len(p.findall(t)) for p in NODE_PATS)


def wiki_pages(brand, model):
    sb = brand.lower().replace(" ", "-")
    sm = model.lower().replace(" ", "-")
    hits = []
    for root in [BASE / "wiki/series", BASE / "wiki/generations"]:
        if not root.exists():
            continue
        for f in root.rglob("*.md"):
            rel = str(f.relative_to(BASE)).lower()
            parts = rel.split("/")
            if not any(sb == p or sb.replace("-", "") == p.replace("-", "") for p in parts):
                continue
            st = f.stem.lower()
            if sm in st or sm.replace("-", "") in st.replace("-", ""):
                hits.append(f)
    return hits


CAND = [
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
    ("Porsche", "Panamera"), ("Porsche", "Taycan"),
    ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"),
    ("Lamborghini", "Gallardo"), ("Lamborghini", "Murcielago"),
    ("BMW", "M3"), ("Tesla", "Model 3"), ("Tesla", "Model S"),
    ("Tesla", "Roadster"), ("Bugatti", "Chiron"), ("Bugatti", "Divo"),
    ("Bugatti", "Veyron"), ("Nissan", "GT-R R35"), ("Honda", "NSX"),
    ("Toyota", "Supra"), ("Mazda", "RX-7"), ("Aston Martin", "Vanquish"),
    ("McLaren", "McL 6GT"), ("Mercedes", "G-Wagon"),
]

TREND_MAP = {  # model-specific keyword when one exists
    "Porsche 911": ("Porsche 911", 40), "718 Cayman": (None, 0),
    "Boxster": (None, 0), "Panamera": (None, 0), "Taycan": (None, 0),
    "BMW M3": ("BMW M3", 29), "Honda NSX": ("Honda NSX", 20),
    "Tesla Model 3": ("Tesla Model 3", 20), "Tesla Model S": (None, 0),
    "Tesla Roadster": (None, 0), "Nissan GT-R R35": ("Nissan GT-R", 22),
    "Toyota Supra": ("Toyota Supra", 21), "Mazda RX-7": ("Mazda RX-7", 0),
    "G-Wagon": ("Mercedes AMG", 21),
}
BRAND_TREND = {"Ferrari": 20, "Porsche": 40, "Lamborghini": 20, "McLaren": None,
               "Bugatti": None, "BMW": None, "Tesla": None, "Nissan": None,
               "Honda": None, "Toyota": None, "Mazda": None,
               "Aston Martin": None, "Mercedes": None}

items = brief_items()
rows = []
for brand, model in CAND:
    key = f"{brand} {model}"
    # trend
    if model in TREND_MAP and TREND_MAP[model][0]:
        tsrc, ts = TREND_MAP[model]
    else:
        bt = BRAND_TREND.get(brand)
        ts, tsrc = (bt, "brand") if bt is not None else (10, "default")
    trend_pts = min(ts * 0.35, 35)
    # yt
    yt_total = YT.get(key, 0)
    yt_pts = min(yt_total * 0.02, 25)
    # news (model level, strict)
    hits = [i for i in items if wb_hit(model, i["title"] + " " + i.get("url", ""))]
    news_pts = min(len(hits) * 7, 20)
    # blue ocean
    bl = brand.lower()
    if bl in LIVE:
        gap, gsrc = LIVE[bl], "LIVE"
    elif bl in CACHE:
        gap, gsrc = CACHE[bl], "cache"
    else:
        gap, gsrc = None, "unknown"
    if gap is None:
        bo_pts = 3
    elif gap <= 2:
        bo_pts = 20
    elif gap <= 5:
        bo_pts = 15
    elif gap <= 15:
        bo_pts = 10
    else:
        bo_pts = 3
    # recency (early warning only)
    rec = -10 if any(bl in t.lower() or model.lower() in t.lower() for t in EARLY) else 0
    # wiki
    pages = wiki_pages(brand, model)
    best_nodes, best_size, best_path = 0, 0, None
    for p in pages:
        t = p.read_text(errors="ignore")
        n = count_nodes(t)
        if n > best_nodes or (n == best_nodes and len(t) > best_size):
            best_nodes, best_size, best_path = n, len(t), p.relative_to(BASE)
    total = trend_pts + yt_pts + news_pts + bo_pts + rec
    rows.append({
        "brand": brand, "model": model, "total": round(total, 1),
        "trend": round(trend_pts, 1), "tsrc": tsrc, "traw": ts,
        "yt": round(yt_pts, 1), "yt_total": yt_total,
        "news": round(news_pts, 1), "news_hits": hits,
        "bo": round(bo_pts, 1), "gap": gap, "gsrc": gsrc,
        "rec": rec, "nodes": best_nodes, "size": best_size, "path": best_path,
    })

rows.sort(key=lambda r: (-r["total"], r["brand"], r["model"]))

print("=" * 108)
print("CORRECTED TOP 8 — RSS v3 real trend + strict model-level news + LIVE/cache gaps + rglob wiki + scoped recency")
print("=" * 108)
for i, r in enumerate(rows[:8], 1):
    print(f"{i}. {r['brand']} {r['model']}  =  {r['total']}")
    print(f"   trend {r['trend']} (raw {r['traw']}, {r['tsrc']}) | yt {r['yt']} (total {r['yt_total']}) | "
          f"news {r['news']} ({len(r['news_hits'])} hits {[h['n'] for h in r['news_hits']]}) | "
          f"blue {r['bo']} (gap={r['gap']}, {r['gsrc']}) | recency {r['rec']}")
    print(f"   wiki: {r['path']} ({r['size']}B, nodes={r['nodes']})" if r["path"] else "   wiki: NONE")
    for h in r["news_hits"]:
        print(f"      news #{h['n']} [{h['src']}] {h['title'][:85]}")

print("\n" + "=" * 108)
print("JUST OUTSIDE (9-14)")
print("=" * 108)
for i, r in enumerate(rows[8:14], 9):
    print(f"{i}. {r['brand']} {r['model']} = {r['total']} | trend {r['trend']}({r['traw']}) | news {r['news']}"
          f"({[h['n'] for h in r['news_hits']]}) | blue {r['bo']}(gap={r['gap']},{r['gsrc']}) | "
          f"wiki nodes={r['nodes']} {r['path']}")

print("\n" + "=" * 108)
print("WIKI READY vs SCRIPT-READY among corrected Top 8")
print("=" * 108)
for i, r in enumerate(rows[:8], 1):
    print(f"  {i}. {r['brand']} {r['model']:<14} page={'YES' if r['path'] else 'NO '} "
          f"nodes={r['nodes']} hp_fields_usable={'NO' if r['nodes'] else 'N/A'}")

# full pool script-ready check
import sys
sys.path.insert(0, str(BASE / "scripts"))
try:
    import script_generator as sg
    ready = []
    for r in rows:
        res = sg.read_series_page(r["brand"], r["model"])
        if res and res.get("nodes"):
            ready.append((r["brand"], r["model"], len(res["nodes"])))
    print(f"\n  generator-reachable WITH nodes across full {len(rows)}-candidate pool: {ready}")
except Exception as e:
    print(f"\n  generator probe error: {type(e).__name__}: {e}")
