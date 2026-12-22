#!/usr/bin/env python3
"""
Topic Priority V2 — FINAL corrected audit for 2026-12-08 (v3).
Read-only. Does not modify production code, wiki/, or DB.

8 production defects corrected:
 D1 trend: production mixes pytrends Top-5 + RSS-v3 Top-5 (last-write-wins)
           -> TRUE RSS v3 All Keywords, model-qualifier matching (brand keyword
              only propagates to a model if the keyword has NO model qualifier)
 D2 news: production is brand-level substring -> strict model-level, word boundary,
          generic model tokens excluded ("GT"/"Sport" no longer self-match)
 D3 blue ocean: production uses 2026-04-29 hardcode -> LIVE table + word-boundary cache
 D4 wiki gate: production flat glob (32) -> rglob (139) + 3-format node count + HP check
 D5 recency: production reads phantom path -> scoped to Early Warning upload titles
 D6 candidate pool: production truncates to [:5]/brand AND dedups on
           model.lower().split()[0] (collapses Model S/3/X/Y/Cybertruck/Plaid/Roadster)
 D7 generator: read_series_page() returns dict -> check node count + HP presence
 D8 script_generator cannot parse the "Node N:" vs "#N:" vs table formats
"""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
TREND = BASE / "agent-meta/trend-report.md"
BRIEF = BASE / "agent-meta/daily-brief.md"
COMP = BASE / "agent-meta/competitor-analysis-phase2-enhanced.md"
CACHE = BASE / "agent-meta/competitor-cache.json"
SERIES = BASE / "wiki/series"
YT_PROBE = BASE / "agent-meta/topic_priority_yt_probe_2026-12-08.json"

sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv  # noqa: E402

OUT = {}


def norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", s.lower())


def tokens(s):
    return [t for t in norm(s).split() if t]


def wb(needle, haystack):
    n = re.escape(needle.lower().strip())
    return re.search(r"(?<![a-z0-9])" + n + r"(?![a-z0-9])", haystack.lower()) is not None


# model names too generic to be model-specific evidence on their own
GENERIC_MODEL_WORDS = {
    "gt", "sport", "tt", "r8", "one", "type", "series", "model", "gr", "e", "s",
    "r", "gtr", "sv", "roadster",
}


def model_distinctive(model):
    """Tokens that can identify this model specifically."""
    return {t for t in tokens(model)
            if len(t) >= 3 and t not in GENERIC_MODEL_WORDS}


def model_is_specific(model):
    """A model name must carry at least one distinctive token (or a numeric code)."""
    toks = tokens(model)
    if any(re.fullmatch(r"\d+", t) and len(t) >= 2 for t in toks):
        return True
    return bool(model_distinctive(model))


# ── D1 TREND ─────────────────────────────────────────────────────────────
trend_txt = TREND.read_text(encoding="utf-8")
prod_trends = tpv.load_trend_report()
OUT["D1_prod_trend_dict_mixed"] = prod_trends

rss3, in_rss = {}, False
for line in trend_txt.split("\n"):
    if line.startswith("## True RSS v3 All Keywords"):
        in_rss = True
        continue
    if in_rss:
        if line.startswith("## ") or line.startswith("---"):
            break
        m = re.match(r"-\s*(.+?):\s*(\d+)\s*\|", line)
        if m:
            rss3[m.group(1).strip()] = int(m.group(2))
OUT["D1_true_rss_v3"] = rss3

py_all, seen_p = {}, False
for line in trend_txt.split("\n"):
    if line.startswith("## All Keywords"):
        seen_p = True
        continue
    if seen_p:
        if line.startswith("## ") or line.startswith("---"):
            break
        m = re.match(r"-\s*(.+?):\s*(\d+)\s", line)
        if m:
            py_all[m.group(1).strip()] = int(m.group(2))
OUT["D1_pytrends_main_table"] = py_all

# ── D2 NEWS ──────────────────────────────────────────────────────────────
brief_txt = BRIEF.read_text(encoding="utf-8")
news_items = []
for line in brief_txt.split("\n"):
    line = line.strip()
    m = re.match(r"\*\*\d+\.\*?\s*(?:\[.*?\])?\s*(.+)", line)
    if m and len(m.group(1)) > 10:
        news_items.append(m.group(1).strip())
OUT["D2_news_item_count"] = len(news_items)


def strict_hits(brand, model):
    """Model-level hits: full model phrase OR a distinctive model token.
    Brand-only hits tracked separately."""
    hits, brand_only = [], []
    if not model_is_specific(model):
        for t in news_items:
            if wb(brand, t):
                brand_only.append(t)
        return hits, brand_only
    ml = model.lower()
    dtoks = model_distinctive(model)
    for t in news_items:
        if wb(ml, t):
            hits.append(t)
        elif any(wb(tk, t) for tk in dtoks):
            hits.append(t)
        elif wb(brand, t):
            brand_only.append(t)
    return hits, brand_only


# ── D3 COMPETITOR ────────────────────────────────────────────────────────
comp_txt = COMP.read_text(encoding="utf-8")
live, live_rows = {}, []
for line in comp_txt.split("\n"):
    m = re.match(r"\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", line)
    if not m:
        continue
    b = m.group(1).strip()
    if b.lower() in {"channel", "brand"} or b.startswith("@") or not b:
        continue
    if set(b) <= set("-: "):
        continue
    live[b.lower()] = int(m.group(2)) + int(m.group(3))
    live_rows.append((b, int(m.group(2)), int(m.group(3))))
OUT["D3_live_competitor"] = live

cache = json.loads(CACHE.read_text(encoding="utf-8"))
cache_brands, cache_examples = {}, {}
SCAN = sorted(set(live.keys()) | {
    "audi", "tesla", "ford", "mazda", "volkswagen", "dodge", "chevrolet", "jeep",
    "subaru", "hummer", "land rover", "gmc", "mack", "volvo", "scania", "iveco",
    "koenigsegg", "range rover", "ktm", "mitsubishi", "suzuki", "yamaha",
    "lada", "renault", "peugeot", "alfa romeo", "skoda", "seat", "genesis",
    "cadillac", "lincoln", "buick"})
for ch, blk in cache.items():
    if not isinstance(blk, dict) or "videos" not in blk:
        continue
    for v in blk["videos"]:
        title = (v.get("title") or "")
        for b in SCAN:
            if wb(b, title):
                cache_brands[b] = cache_brands.get(b, 0) + 1
                cache_examples.setdefault(b, []).append(title)
OUT["D3_cache_timestamp"] = cache.get("timestamp")
OUT["D3_cache_brand_counts"] = dict(sorted(cache_brands.items(), key=lambda x: -x[1]))


def blue_for(brand):
    lb = brand.lower()
    if lb in live:
        return live[lb], "LIVE"
    if lb in cache_brands:
        return cache_brands[lb], "cache"
    return None, "UNKNOWN"


# ── D4 WIKI ──────────────────────────────────────────────────────────────
rglob_files = list(SERIES.rglob("*.md"))
OUT["D4_wiki_flat_glob_series"] = len(tpv.get_wiki_coverage())
OUT["D4_wiki_rglob_files"] = len(rglob_files)


def count_nodes(txt):
    n1 = len(re.findall(r"Node\s+\d+\s*:", txt))
    n2 = len(re.findall(r"#\d+\s*:", txt))
    n3 = len(re.findall(r"^\|\s*\d+\s*\|", txt, re.M))
    return max(n1, n2, n3)


def wiki_page_for(brand, model):
    bdir = SERIES / brand.lower().replace(" ", "-")
    if not bdir.exists():
        bdir = SERIES / brand.lower().replace(" ", "_")
    if not bdir.exists():
        cands = [d for d in SERIES.iterdir() if d.is_dir() and d.name.startswith(brand.lower()[:5])]
        bdir = cands[0] if cands else None
    if not bdir or not bdir.exists():
        return None, 0, 0, ""
    model_norm = norm(model)
    dtoks = model_distinctive(model)
    best = None
    for f in bdir.rglob("*.md"):
        stem = norm(f.stem)
        ftoks = set(tokens(f.stem))
        parent = norm(f.parent.name)
        ptoks = set(tokens(f.parent.name))
        score = 0
        if model_norm and model_norm in stem:
            score += 10
        if model_norm and model_norm in parent:
            score += 8
        score += len(dtoks & ftoks) * 3
        score += len(dtoks & ptoks) * 2
        if score > 0 and (best is None or score > best[0]):
            best = (score, f)
    if not best:
        return None, 0, 0, ""
    f = best[1]
    txt = f.read_text(encoding="utf-8", errors="replace")
    return f, f.stat().st_size, count_nodes(txt), txt


# ── D5 RECENCY ───────────────────────────────────────────────────────────
ew_titles, in_ew = [], False
for line in comp_txt.split("\n"):
    if line.startswith("## 🚨 Early Warning"):
        in_ew = True
        continue
    if in_ew:
        if line.startswith("## "):
            break
        m = re.search(r"•\s*(.+?)\s*\|", line)
        if m:
            ew_titles.append(m.group(1).strip())
OUT["D5_early_warning_titles"] = ew_titles


def recency_penalty(brand, model):
    for t in ew_titles:
        if wb(brand, t) or wb(model, t):
            return -10, t
    return 0, None


# ── YT ───────────────────────────────────────────────────────────────────
yt_raw = json.loads(YT_PROBE.read_text(encoding="utf-8"))
yt = {tuple(k.split("|", 1)): v for k, v in yt_raw.items()}
codes = {}
for v in yt_raw.values():
    codes[str(v["status"])] = codes.get(str(v["status"]), 0) + 1
OUT["D_yt_probe_status_codes"] = codes
OUT["D_yt_probe_count"] = len(yt_raw)

# ── D6 CANDIDATE POOL ────────────────────────────────────────────────────
BRANDS_IN_TRENDS = []
for brand, _s in sorted(prod_trends.items(), key=lambda x: -x[1]):
    hit = None
    for bkey in tpv.BRAND_SERIES:
        if bkey.lower() in brand.strip().lower() or brand.strip().lower() in bkey.lower():
            hit = bkey
            break
    if hit and hit not in BRANDS_IN_TRENDS:
        BRANDS_IN_TRENDS.append(hit)
TOP_BRANDS = ["Ferrari", "Porsche", "Lamborghini", "McLaren", "Bugatti", "BMW",
              "Mercedes", "Audi", "Nissan", "Toyota", "Honda", "Tesla", "Ford",
              "Chevrolet", "Dodge", "Aston Martin", "Koenigsegg", "Range Rover"]
pool, seen = [], set()
for b in BRANDS_IN_TRENDS + TOP_BRANDS:
    for model in tpv.BRAND_SERIES.get(b, []):
        key = (b.lower(), model.lower())
        if key in seen:
            continue
        seen.add(key)
        pool.append((b, model))
OUT["D6_pool_size_full"] = len(pool)
OUT["D6_pool_size_production"] = len(tpv.expand_candidates(prod_trends))
OUT["D6_models_lost_by_prod_dedup"] = sorted(
    set(f"{b} {m}" for b, m in pool) - set(f"{b} {m}" for b, m, _ in tpv.expand_candidates(prod_trends)))


def trend_for(brand, model):
    """TRUE RSS v3. Model qualifier must be present in the model name.
    A pure brand keyword propagates to all models of that brand."""
    btok = set(tokens(brand))
    mtok = set(tokens(model))
    dtok = model_distinctive(model)
    best = None
    for k, v in rss3.items():
        ktok = set(tokens(k))
        qual = ktok - btok
        if qual and qual <= mtok:
            cand = (v, 100, k, "rss3-model")
        elif qual and qual <= (mtok | dtok) and not (qual - {"gt", "r"}):
            cand = (v, 90, k, "rss3-model")
        else:
            continue
        if best is None or (cand[1], cand[0]) > (best[1], best[0]):
            best = cand
    if best:
        return best[0], best[2], best[3]
    bn = norm(brand)
    for k, v in rss3.items():
        if set(tokens(k)) <= btok:
            return v, k, "rss3-brand"
    for k, v in py_all.items():
        if set(tokens(k)) <= btok:
            return v, k, "pytrends-brand"
    return 0, None, "none"


rows = []
for brand, model in pool:
    tscore, tsrc, tkind = trend_for(brand, model)
    yt_entry = yt.get((brand, model))
    yt_total = yt_entry["total"] if yt_entry else 0
    nhits, bhits = strict_hits(brand, model)
    blue, blue_src = blue_for(brand)
    if blue is None:
        blue_pts = 10
    elif blue <= 2:
        blue_pts = 20
    elif blue <= 5:
        blue_pts = 15
    elif blue <= 15:
        blue_pts = 10
    else:
        blue_pts = 3
    rec, rec_t = recency_penalty(brand, model)
    news_pts = min(len(nhits) * 7, 20)
    trend_pts = min(tscore * 0.35, 35)
    yt_pts = min(yt_total * 0.02, 25)
    total = trend_pts + yt_pts + news_pts + blue_pts + rec
    wp, wsz, wnodes, wtxt = wiki_page_for(brand, model)
    hp_known = len(re.findall(r"\d{3,4}\s*hp", wtxt, re.I)) if wnodes else 0
    rows.append({
        "brand": brand, "model": model,
        "total": round(total, 1),
        "trend": round(trend_pts, 1), "trend_src": tsrc, "trend_kind": tkind,
        "yt": round(yt_pts, 1), "yt_total": yt_total,
        "news": round(news_pts, 1), "news_hits": nhits,
        "brand_news_only": bhits,
        "blue": blue_pts, "blue_count": blue, "blue_src": blue_src,
        "recency": rec, "recency_title": rec_t,
        "wiki_page": str(wp.relative_to(BASE)) if wp else None,
        "wiki_bytes": wsz, "wiki_nodes": wnodes, "wiki_hp_count": hp_known,
        "wiki_ready": bool(wp and wnodes > 0 and hp_known > 0),
    })

rows.sort(key=lambda r: (-r["total"], r["brand"], r["model"]))
OUT["corrected_top_12"] = rows[:12]
OUT["D2_model_level_news_hits_all"] = {
    f"{r['brand']} {r['model']}": r["news_hits"] for r in rows if r["news_hits"]
}
OUT["D2_brand_level_only"] = {
    f"{r['brand']} {r['model']}": r["brand_news_only"]
    for r in rows[:30] if r["brand_news_only"] and not r["news_hits"]
}

# ── D7/D8 GENERATOR probe over the WHOLE pool ───────────────────────────
try:
    import script_generator as sg
    gen = []
    for r in rows:
        res = sg.read_series_page(r["brand"], r["model"])
        nodes = res.get("nodes", []) if res else []
        hp_ok = sum(1 for n in nodes if re.search(r"\d{3,4}\s*hp", str(n), re.I))
        gen.append({
            "model": f"{r['brand']} {r['model']}",
            "reachable": bool(res),
            "nodes": len(nodes),
            "nodes_with_hp": hp_ok,
            "sample": [str(n)[:90] for n in nodes[:2]],
        })
    OUT["D7_generator_probe_pool"] = gen
    OUT["D7_script_ready_usable_hp"] = [g["model"] for g in gen
                                        if g["reachable"] and g["nodes_with_hp"] > 0]
    OUT["D7_script_ready_nodes_only"] = [g["model"] for g in gen
                                         if g["reachable"] and g["nodes"] > 0
                                         and g["nodes_with_hp"] == 0]
except Exception as e:
    OUT["D7_generator_probe_error"] = f"{type(e).__name__}: {e}"

# ── brand_exists ─────────────────────────────────────────────────────────
try:
    import auto_wiki_ingestion as awi
    be = {}
    for b in sorted({r["brand"] for r in rows[:20]}):
        try:
            be[b] = bool(awi.brand_exists(b))
        except Exception as ex:
            be[b] = f"err:{ex}"
    OUT["brand_exists"] = be
except Exception as e:
    OUT["brand_exists_error"] = f"{type(e).__name__}: {e}"

OUT["D5_phantom_recency_path_exists"] = (BASE / "exports/competitor/latest-report.md").exists()

with_nodes = stubs = 0
for f in rglob_files:
    t = f.read_text(encoding="utf-8", errors="replace")
    if count_nodes(t) > 0:
        with_nodes += 1
    else:
        stubs += 1
OUT["D4_wiki_node_census"] = {"with_nodes": with_nodes, "stubs": stubs, "total": len(rglob_files)}

print(json.dumps(OUT, indent=2, ensure_ascii=False))
