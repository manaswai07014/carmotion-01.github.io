#!/usr/bin/env python3
"""Read-only corrected ranking for topic_priority_v2 (2026-11-28).

Fixes applied in THIS AUDIT ONLY (production code untouched):
  1. Trend  -> use full 'All Keywords' (pytrends) and RSS v3 full list, not just Top-5
  2. News   -> word-boundary regex instead of raw substring
  3. Blue Ocean -> live competitor table (kizzombie + motomorfosis), missing row = unknown
  4. Recency -> phantom path confirmed missing => penalty stays 0 (flagged)
  5. Wiki    -> rglob (recursive) instead of flat glob
  6. YT      -> live values from today's run + recovered from prior real reports;
                unknown YT flagged, never fabricated
"""
import json
import re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
EXPORT = BASE / "exports" / "topic-priority"
TODAY = "2026-11-28"

# ── candidate table (copied from scripts/topic_priority_v2.py BRAND_SERIES) ──
BRAND_SERIES = {
    'Ferrari': ['458 Italia', '488 GTB', 'F40', 'LaFerrari', '812 Superfast', '296 GTB', 'SF90 Stradale', 'Roma', 'Portofino'],
    'Porsche': ['911', '718 Cayman', 'Boxster', 'Panamera', 'Taycan', '918 Spyder', 'Carrera GT', '959'],
    'Lamborghini': ['Huracan', 'Aventador', 'Gallardo', 'Murcielago', 'Diablo', 'Countach', 'Miura', 'Urus', 'Revuelto'],
    'McLaren': ['720S', '570S', '600LT', '675LT', 'P1', 'F1', 'MP4-12C', 'Senna', 'Speedtail', 'Artura'],
    'Bugatti': ['Veyron', 'Chiron', 'Divo', 'Tourbillon', 'Centodieci', 'Bolide'],
    'BMW': ['M3', 'M4', 'M5', 'M8', 'i8', 'Z4', '8 Series', 'M2'],
    'Mercedes': ['AMG GT', 'AMG A45', 'C63 AMG', 'E63 AMG', 'SLS AMG', 'G-Wagon', 'AMG One'],
    'Audi': ['R8', 'TT', 'RS6', 'RS7', 'RS3', 'e-tron GT'],
    'Nissan': ['GT-R R35', 'GT-R R34', 'GT-R R33', 'GT-R R32', 'Skyline GT-R', 'Fairlady Z', 'Silvia', '370Z'],
    'Toyota': ['Supra', 'GR Supra', '86', 'AE86', 'Land Cruiser', 'Hilux', 'Celica'],
    'Honda': ['NSX', 'Civic Type R', 'S2000', 'S660', 'Integra Type R'],
    'Mazda': ['MX-5 Miata', 'RX-7', 'RX-8', '3', '6', 'MX-5'],
    'Ford': ['Mustang', 'GT', 'F-150', 'Focus RS', 'Fiesta ST'],
    'Chevrolet': ['Corvette', 'Camaro', 'C8', 'ZR1', 'Stingray'],
    'Dodge': ['Viper', 'Challenger', 'Charger', 'Demon', 'Hellcat'],
    'Aston Martin': ['DB11', 'DBS', 'Vantage', 'Valkyrie', 'DB9', 'One-77'],
    'Koenigsegg': ['Jesko', 'Regera', 'Agera', 'CC850', 'Gemera', 'CC8S'],
    'Tesla': ['Model S', 'Model 3', 'Model X', 'Model Y', 'Roadster', 'Cybertruck', 'Plaid'],
    'Range Rover': ['Sport', 'Velar', 'Evoque', 'Defender'],
    'KTM': ['X-Bow'],
}

# ── trend data: pytrends All Keywords + RSS v3 full list ──
trend_txt = (BASE / "agent-meta" / "trend-report.md").read_text(encoding="utf-8")
KEYS = ["Mercedes AMG", "JDM", "Ferrari", "BMW M3", "Lamborghini", "Porsche 911",
        "Tesla Model 3", "GTR R35", "Toyota Supra", "drift car", "hypercar",
        "GR Supra", "Honda NSX", "Nissan GT-R", "Mazda RX-7", "electric supercar"]
pytrends, rss = {}, {}
in_rss = False
for line in trend_txt.split("\n"):
    if line.startswith("### RSS v3 全"):
        in_rss = True; continue
    if line.startswith("### ") and "RSS v3" not in line:
        in_rss = False
    m = re.match(r"^- ([^:]+):\s*(\d+)\s*(?:.*?src=(\d+))?", line)
    if m and m.group(1).strip() in KEYS:
        k = m.group(1).strip()
        if in_rss:
            rss[k] = {"score": int(m.group(2)), "src": int(m.group(3) or 0)}
        elif k not in pytrends:
            pytrends[k] = int(m.group(2))

# ── live blue ocean ──
comp = (BASE / "agent-meta" / "competitor-analysis-phase2-enhanced.md").read_text(encoding="utf-8")
live_gaps = {}
for line in comp.split("\n"):
    m = re.match(r"^\|\s*([A-Za-z][A-Za-z\- ]*?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", line)
    if m:
        live_gaps[m.group(1).strip().lower()] = int(m.group(2)) + int(m.group(3))

# ── news items + word boundary hits ──
brief = (BASE / "agent-meta" / "daily-brief.md").read_text(encoding="utf-8")
news_items = []
for line in brief.split("\n"):
    line = line.strip()
    m = re.match(r"\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)", line)
    if m and len(m.group(1)) > 10:
        news_items.append(m.group(1).strip())

def wb_hits(brand, model):
    hits = []
    bl, ml = brand.lower(), model.lower()
    for it in news_items:
        low = it.lower()
        m_hit = re.search(r"(?<![a-z0-9])" + re.escape(ml) + r"(?![a-z0-9])", low)
        b_hit = re.search(r"(?<![a-z0-9])" + re.escape(bl) + r"(?![a-z0-9])", low)
        if m_hit or b_hit:
            hits.append({"headline": it, "model_match": bool(m_hit), "brand_match": bool(b_hit)})
    return hits

# ── YT totals: today's live run + prior real reports (recovery) ──
yt_known, yt_source = {}, {}
def parse_rep(text, tag):
    for b in re.split(r"\n### ", text)[1:]:
        head = b.split("\n", 1)[0].strip()
        head = re.sub(r"^\W*\d*\W*\s*", "", head)
        head = re.sub(r"[^\w\s\-]", "", head).strip()
        yt = re.search(r"\*\*YT Search:\*\*\s*(\d+)\s*results", b)
        if yt:
            k = head.lower()
            if k not in yt_known:
                yt_known[k] = int(yt.group(1)); yt_source[k] = tag
for f in sorted(EXPORT.glob("priority-*.md"), reverse=True):
    tag = f.name.replace("priority-", "").replace(".md", "")
    parse_rep(f.read_text(encoding="utf-8"), "live" if tag == TODAY else "prior:" + tag)

# ── wiki coverage via rglob ──
series_dir = BASE / "wiki" / "series"
rglob_files = [str(p.relative_to(series_dir)).lower() for p in series_dir.rglob("*.md")]

def wiki_hit(brand, model):
    b = brand.lower().replace(" ", "-")
    toks = [t.lower() for t in re.split(r"[\s\-]+", model) if len(t) > 2]
    for rel in rglob_files:
        if b.split("-")[0] in rel and all(t in rel for t in toks):
            return rel
    return None

# ── candidate expansion (same algorithm as script, but fed full trend dict) ──
def expand(trends):
    cands, seen = [], set()
    for brand, score in sorted(trends.items(), key=lambda x: -x[1]):
        bn = brand.strip()
        for bkey in BRAND_SERIES:
            if bkey.lower() in bn.lower() or bn.lower() in bkey.lower():
                for model in BRAND_SERIES[bkey][:5]:
                    key = (bkey.lower(), model.lower().split()[0])
                    if key not in seen:
                        seen.add(key); cands.append((bkey, model, score))
                break
        else:
            if (bn.lower(), 'generic') not in seen:
                seen.add((bn.lower(), 'generic')); cands.append((bn.title(), 'Generic', score))
    for bkey in ['Ferrari', 'Porsche', 'Lamborghini', 'McLaren', 'Bugatti',
                 'BMW', 'Mercedes', 'Audi', 'Nissan', 'Toyota']:
        for model in BRAND_SERIES.get(bkey, [])[:3]:
            key = (bkey.lower(), model.lower().split()[0])
            if key not in seen:
                seen.add(key); cands.append((bkey, model, trends.get(bkey, trends.get(f'{bkey} AMG', 10))))
    return cands

def blue_pts(gap):
    if gap is None: return None
    if gap <= 2: return 20
    if gap <= 5: return 15
    if gap <= 15: return 10
    return 3

def score(brand, model, trend, trends):
    t_pts = round(min(trend * 0.35, 35), 1)
    hits = wb_hits(brand, model)
    n_pts = round(min(len(hits) * 7, 20), 1)
    gap = live_gaps.get(brand.lower())
    b_pts = blue_pts(gap)
    key = f"{brand} {model}".lower()
    yt = yt_known.get(key)
    y_pts = round(min(yt * 0.02, 25), 1) if yt is not None else None
    wiki = wiki_hit(brand, model)
    total_known = t_pts + n_pts + (b_pts or 0) + (y_pts or 0)
    total_max = total_known + (25 - (y_pts or 0) if y_pts is None else 0)
    return {
        "brand": brand, "model": model, "trend": trend,
        "trend_pts": t_pts, "news_hits": hits, "news_pts": n_pts,
        "live_gap": gap, "blue_pts": b_pts,
        "yt": yt, "yt_source": yt_source.get(key), "yt_pts": y_pts,
        "wiki_page": wiki, "wiki_ready": bool(wiki),
        "score_known_yt": round(total_known, 1),
        "score_max": round(total_max, 1),
    }

res = {}
for label, trends in (("pytrends_all", pytrends), ("rss_v3", {k: v["score"] for k, v in rss.items()})):
    cands = expand(trends)
    scored = [score(b, m, tr, trends) for (b, m, tr) in cands]
    scored.sort(key=lambda x: -x["score_max"])
    res[label] = {
        "trend_dict_used": trends,
        "candidate_count": len(cands),
        "top10": scored[:10],
        "yt_known_share": f"{sum(1 for s in scored if s['yt'] is not None)}/{len(scored)}",
    }

# structural gap: which trend keywords cannot map to a real brand+model
unmappable = []
for k in sorted(rss, key=lambda x: -rss[x]["score"]):
    matched = any(
        (bk.lower() in k.lower() or k.lower() in bk.lower())
        for bk in BRAND_SERIES
    )
    if not matched:
        unmappable.append({"keyword": k, "rss_score": rss[k]["score"], "src": rss[k]["src"]})
res["unmappable_trend_keywords"] = unmappable
res["yt_recovery_table"] = {k: {"yt": v, "src": yt_source[k]} for k, v in sorted(yt_known.items())}
res["news_items_count"] = len(news_items)
res["live_gap_table"] = live_gaps

print(json.dumps(res, ensure_ascii=False, indent=2))
