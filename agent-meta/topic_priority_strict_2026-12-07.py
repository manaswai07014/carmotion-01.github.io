#!/usr/bin/env python3
"""STRICT trend basis (model-keyword only, no brand-level propagation) — 2026-12-07."""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = Path("/home/hermes/.hermes/cache/terminal-output/out-1796612904-1680253-2b10.log")
sys.path.insert(0, str(BASE / "scripts"))

# RSS v3 real appendix — only keyword entries that literally name a model
RSS_V3 = {"Porsche 911": 40, "BMW M3": 29, "Nissan GT-R": 22, "GTR R35": 22,
          "Toyota Supra": 21, "Mercedes AMG": 21, "Honda NSX": 20,
          "Tesla Model 3": 20, "GR Supra": 20, "Mazda RX-7": 0}
# brand-only keywords (Ferrari/Lamborghini/JDM/hypercar/electric supercar/drift car)
RSS_BRAND = {"Ferrari": 20, "Lamborghini": 20, "JDM": 0, "hypercar": 23,
             "electric supercar": 21, "drift car": 20}

MODEL_KEYWORD = {
    "911": "Porsche 911", "718 Cayman": None, "Boxster": None, "Panamera": None,
    "Taycan": None, "M3": "BMW M3", "Model 3": "Tesla Model 3", "Model S": None,
    "Roadster": None, "GT-R R35": "Nissan GT-R", "NSX": "Honda NSX",
    "Supra": "Toyota Supra", "RX-7": "Mazda RX-7", "G-Wagon": "Mercedes AMG",
}
BRAND_OF = {"911": "Porsche", "718 Cayman": "Porsche", "Boxster": "Porsche",
            "Panamera": "Porsche", "Taycan": "Porsche", "M3": "BMW",
            "Model 3": "Tesla", "Model S": "Tesla", "Roadster": "Tesla",
            "GT-R R35": "Nissan", "NSX": "Honda", "Supra": "Toyota",
            "RX-7": "Mazda", "G-Wagon": "Mercedes"}

yt_txt = LOG.read_text(errors="ignore")
YT = {}
for m in re.finditer(r"^\s{2}(.+?)\s+->\s+\{'total':\s*(\d+)", yt_txt, re.M):
    YT[m.group(1).strip()] = int(m.group(2))

LIVE = {"toyota": 48, "mercedes": 34, "honda": 30, "bmw": 29, "nissan": 25,
        "ferrari": 6, "porsche": 6, "lamborghini": 6, "rolls-royce": 3,
        "bugatti": 2, "mclaren": 1, "aston martin": 1, "maserati": 1, "bentley": 1}
CACHE = {"audi": 10, "tesla": 1, "ford": 55, "mazda": 8, "volkswagen": 16,
         "dodge": 26, "chevrolet": 30, "jeep": 7, "subaru": 8}
EARLY = ["Dodge Is Back: 7 Generations of NASCAR (2026-12-06)",
         "Iconic Cars vs Their OFFICIAL Concepts (2026-12-05)",
         "Fast & Furious: All of Dom's Chargers (2026-12-03)",
         "Nissan Record Holders (2026-11-30)"]
SHARED = {"718": {"boxster"}}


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
        allowed = SHARED.get(toks[0], set())
        return bool(allowed) and ml.split()[0] in allowed
    for t in toks:
        if t.isdigit() and len(t) <= 2:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            return True
    return False


def brief():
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


def cnodes(t):
    return max(len(p.findall(t)) for p in NODE_PATS)


def pages(brand, model):
    sb, sm = brand.lower().replace(" ", "-"), model.lower().replace(" ", "-")
    out = []
    for root in [BASE / "wiki/series", BASE / "wiki/generations"]:
        if not root.exists():
            continue
        for f in root.rglob("*.md"):
            rel = str(f.relative_to(BASE)).lower()
            if not any(sb == p or sb.replace("-", "") == p.replace("-", "") for p in rel.split("/")):
                continue
            st = f.stem.lower()
            if sm in st or sm.replace("-", "") in st.replace("-", ""):
                out.append(f)
    return out


CAND = [("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
        ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
        ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
        ("Porsche", "Panamera"), ("Porsche", "Taycan"),
        ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"),
        ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"),
        ("BMW", "M3"), ("Tesla", "Model 3"), ("Tesla", "Model S"),
        ("Tesla", "Roadster"), ("Bugatti", "Chiron"), ("Bugatti", "Divo"),
        ("Bugatti", "Veyron"), ("Nissan", "GT-R R35"), ("Honda", "NSX"),
        ("Toyota", "Supra"), ("Mazda", "RX-7"), ("Mercedes", "G-Wagon")]

items = brief()
rows = []
for brand, model in CAND:
    key = f"{brand} {model}"
    # STRICT trend: model keyword only; brand keyword only if no model keyword exists at all
    kw = MODEL_KEYWORD.get(model)
    if kw and kw in RSS_V3:
        ts, tsrc = RSS_V3[kw], f"model:{kw}"
    elif brand in RSS_BRAND:
        ts, tsrc = RSS_BRAND[brand], f"brand:{brand}"
    else:
        ts, tsrc = 0, "none"
    trend_pts = min(ts * 0.35, 35)
    yt_total = YT.get(key, 0)
    yt_pts = min(yt_total * 0.02, 25)
    hits = [i for i in items if wb_hit(model, i["title"] + " " + i.get("url", ""))]
    news_pts = min(len(hits) * 7, 20)
    bl = brand.lower()
    gap, gsrc = (LIVE[bl], "LIVE") if bl in LIVE else ((CACHE[bl], "cache") if bl in CACHE else (None, "unknown"))
    bo_pts = 3 if gap is None else (20 if gap <= 2 else 15 if gap <= 5 else 10 if gap <= 15 else 3)
    rec = -10 if any(bl in t.lower() or model.lower() in t.lower() for t in EARLY) else 0
    ps = pages(brand, model)
    best = (0, 0, None)
    for p in ps:
        t = p.read_text(errors="ignore")
        n = cnodes(t)
        if n > best[0] or (n == best[0] and len(t) > best[1]):
            best = (n, len(t), p.relative_to(BASE))
    rows.append(dict(brand=brand, model=model, total=round(trend_pts + yt_pts + news_pts + bo_pts + rec, 1),
                     trend=round(trend_pts, 1), tsrc=tsrc, traw=ts, yt=round(yt_pts, 1),
                     ytt=yt_total, news=round(news_pts, 1), hits=hits, bo=round(bo_pts, 1),
                     gap=gap, gsrc=gsrc, rec=rec, nodes=best[0], size=best[1], path=best[2]))

rows.sort(key=lambda r: (-r["total"], r["brand"], r["model"]))
print("=" * 100)
print("STRICT-TREND CORRECTED TOP 8 (model-keyword trend only, no brand propagation)")
print("=" * 100)
for i, r in enumerate(rows[:8], 1):
    print(f"{i}. {r['brand']} {r['model']} = {r['total']}  | trend {r['trend']}(raw {r['traw']} {r['tsrc']}) "
          f"| yt {r['yt']}({r['ytt']}) | news {r['news']}({len(r['hits'])}{[h['n'] for h in r['hits']]}) "
          f"| blue {r['bo']}(gap={r['gap']},{r['gsrc']}) | rec {r['rec']}")
    print(f"   wiki: {r['path']} ({r['size']}B nodes={r['nodes']})" if r["path"] else "   wiki: NONE")
    for h in r["hits"]:
        print(f"      #{h['n']} [{h['src']}] {h['title'][:85]}")
print("\n9-14:")
for i, r in enumerate(rows[8:14], 9):
    print(f"{i}. {r['brand']} {r['model']} = {r['total']} trend {r['trend']}({r['tsrc']}) news {r['news']}"
          f" blue {r['bo']}({r['gap']},{r['gsrc']}) nodes={r['nodes']} {r['path']}")

print("\nSCRIPT-READY (generator returns nodes) across pool:")
try:
    import script_generator as sg
    for r in rows:
        res = sg.read_series_page(r["brand"], r["model"])
        if res and res.get("nodes"):
            print(f"  {r['brand']} {r['model']} -> {len(res['nodes'])} nodes | hp={res.get('hp')} prod={res.get('production')} eng={res.get('engine')}")
except Exception as e:
    print(f"  ERR {e}")
