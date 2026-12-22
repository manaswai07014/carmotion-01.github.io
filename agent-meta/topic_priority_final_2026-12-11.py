#!/usr/bin/env python3
"""Topic Priority V2 — FINAL corrected ranking — 2026-12-11 (v2, stricter).

Fixes over v1 of this same-day script:
 (a) model-level news matching tightened: generic family tokens (amg/gt/rs/model/
     series/car) are NOT distinctive; a single distinctive token must appear
     together with the brand; models with no distinctive token require the
     full normalized model phrase. This removes the "Mercedes AMG GT" <-> "C53"
     false positive (C53 articles contain 'Mercedes' + 'AMG' but never 'AMG GT').
 (b) wiki page finder now also matches by CONTENT (model phrase present in the
     page), not only by path tokens — fixes Tesla 'Model S' vs tesla-models.md.
Read-only: no writes to wiki, DB, reports, trend history.
"""
import json, re, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
WIKI = BASE / "wiki" / "series"

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:)", re.M)
NODE_EMOJI_RE = re.compile(re.escape("\U0001F17F\uFE0F"))
HP_LINE_RE = re.compile(r"(?mi)^\s*(?:[•\-*]\s*)?(?:馬力資料|Horsepower|Power|HP)\s*[:：]?\s*([^\n|]+)")
HP_NUM_RE = re.compile(r"\d{2,4}\s*(?:hp|PS\b|bhp|cv)", re.I)

audit = json.loads((AGENT / "topic_priority_audit_2026-12-11.json").read_text(encoding="utf-8"))
rss_probe = json.loads((AGENT / "topic_priority_rss_probe_2026-12-11.json").read_text(encoding="utf-8"))
yt_probe = json.loads((AGENT / "topic_priority_yt_probe_2026-12-11.json").read_text(encoding="utf-8"))

rss_v3 = {k["keyword"]: k for k in rss_probe["keywords"]}
live_counts = audit["competitor_live"]
cache_counts = audit["competitor_cache_counts"]
items = audit["news_titles"]
gen_probe = audit["generator_probe"]
brand_exists = audit["brand_exists"]

comp_txt = (AGENT / "competitor-analysis-phase2-enhanced.md").read_text(encoding="utf-8", errors="replace")
ew = re.search(r"## 🚨 Early Warning \(Past 7 Days\)(.*?)(\n## |\Z)", comp_txt, re.S)
ew_txt = ew.group(1) if ew else ""
recent_uploads = re.findall(r"•\s*([^(\n]+?)\s*\(\d{4}-\d{2}-\d{2}\)", ew_txt)
recent_brands = set()
for t in recent_uploads:
    for b in ["bugatti", "mclaren", "ferrari", "porsche", "lamborghini", "bmw", "mercedes",
              "nissan", "toyota", "honda", "audi", "tesla", "ford", "chevrolet", "dodge",
              "aston martin", "maserati", "bentley", "rolls-royce", "pontiac"]:
        if b in t.lower():
            recent_brands.add(b)

SHARED_CODES = {"718", "911", "959", "gt", "r", "s", "m"}
GENERIC_TOKENS = {"model", "models", "series", "car", "cars", "amg", "gt", "rs", "gr",
                   "one", "twin", "turbo", "super", "works", "performance", "type"}
FAMILY_TOKENS = {"amg", "gt", "rs", "r", "gr", "sport", "works", "performance", "series"}


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def node_count(txt):
    return max(len(NODE_RE.findall(txt)), len(NODE_EMOJI_RE.findall(txt)))


def hp_count(txt):
    return sum(1 for m in HP_LINE_RE.finditer(txt) if HP_NUM_RE.search(m.group(1)))


src = (BASE / "scripts" / "topic_priority_v2.py").read_text(encoding="utf-8", errors="replace")
bs_block = re.search(r"BRAND_SERIES\s*=\s*\{(.*?)\n\}", src, re.S)
brand_series = {}
for m in re.finditer(r"'([^']+)'\s*:\s*\[([^\]]*)\]", bs_block.group(1)):
    brand_series[m.group(1)] = re.findall(r"'([^']+)'", m.group(2))


def model_match(brand, model):
    """Strict model-level news match. Brand alone NEVER counts."""
    phrase = norm(model)
    if not phrase:
        return []
    toks = phrase.split()
    distinctive = [t for t in toks if t not in SHARED_CODES and t not in GENERIC_TOKENS]
    b = norm(brand)
    hits = []
    for it in items:
        hay = norm((it["title"] + " " + it.get("url", "")).lower())
        hay_tokens = set(hay.split())
        if len(distinctive) >= 2:
            ok = all(t in hay_tokens for t in distinctive)
        elif len(distinctive) == 1:
            ok = distinctive[0] in hay_tokens and b in hay_tokens
        else:
            ok = phrase in hay
        if ok:
            hits.append(it)
    return hits


def trend_for(brand, model):
    m, b = norm(model), norm(brand)
    models_norm = {norm(x) for x in brand_series.get(brand, [])}
    for k, v in rss_v3.items():
        if norm(k) == m:
            return v["score"], f"RSSv3 model '{k}'"
    for k, v in rss_v3.items():
        nk = norm(k)
        if not nk.startswith(b + " "):
            continue
        remainder = nk[len(b) + 1:]
        if remainder in models_norm and remainder != m:
            continue
        if remainder in FAMILY_TOKENS:
            return v["score"], f"RSSv3 brand-family '{k}'"
        if remainder == m:
            return v["score"], f"RSSv3 brand+model '{k}'"
    for k, v in rss_v3.items():
        if norm(k) == b:
            return v["score"], f"RSSv3 brand '{k}'"
    return 0, "none"


def blue_ocean(brand):
    b = norm(brand)
    if b in live_counts:
        return live_counts[b]["total"], "LIVE"
    if b in cache_counts:
        return cache_counts[b], "cache"
    return None, "UNKNOWN"


def blue_pts(n):
    if n is None:
        return 8, "unknown"
    if n <= 5:
        return 15, "deep blue ocean"
    if n <= 10:
        return 12, "blue ocean"
    if n <= 20:
        return 9, "moderate"
    if n <= 30:
        return 6, "crowded"
    return 3, "saturated"


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def find_page(brand_slug, model):
    """rglob page lookup: match by path tokens OR by model phrase inside content."""
    bdir = WIKI / brand_slug
    if not bdir.exists():
        return None
    toks = [t for t in norm(model).split() if len(t) > 1 and t not in GENERIC_TOKENS]
    phrase = norm(model)
    best = None
    for f in bdir.rglob("*.md"):
        txt = f.read_text(encoding="utf-8", errors="replace")
        st = norm(f.stem + " " + str(f.parent.relative_to(bdir)))
        path_hit = bool(toks) and all(t in st.split() for t in toks)
        content_hit = phrase in norm(txt)
        if not (path_hit or content_hit):
            continue
        cand = {"path": str(f.relative_to(BASE)), "bytes": f.stat().st_size,
                "nodes": node_count(txt), "hp": hp_count(txt),
                "generator_flat": f.parent.parent == WIKI,
                "matched_by": "path" if path_hit else "content"}
        if best is None or (cand["nodes"], cand["bytes"]) > (best["nodes"], best["bytes"]):
            best = cand
    return best


yt_map = {r["query"]: r for r in yt_probe}


def yt_for(brand, model):
    q = f"{brand} {model} evolution"
    r = yt_map.get(q)
    if r:
        return r.get("total"), r.get("status"), "probe"
    return None, None, "not-probed"


rows = []
for brand, models in brand_series.items():
    slug = slugify(brand)
    for model in models:
        tscore, tsrc = trend_for(brand, model)
        hits = model_match(brand, model)
        bo, bosrc = blue_ocean(brand)
        bpts, bnote = blue_pts(bo)
        trend_pts = round(tscore * 25 / 100, 1)
        news_pts = min(len(hits) * 7, 20)
        page = find_page(slug, model)
        gp = gen_probe.get(f"{brand}|{model}", {})
        recency = -10 if norm(brand) in recent_brands else 0
        yt_total, yt_status, yt_src = yt_for(brand, model)
        rows.append({
            "brand": brand, "model": model,
            "trend_pts": trend_pts, "trend_raw": tscore, "trend_src": tsrc,
            "news_count": len(hits), "news_pts": news_pts, "news_hits": hits,
            "blue_total": bo, "blue_src": bosrc, "blue_pts": bpts, "blue_note": bnote,
            "recency": recency,
            "yt_total": yt_total, "yt_status": yt_status, "yt_src": yt_src,
            "yt_pts": 25,
            "wiki": page,
            "gen_reachable": gp.get("reachable", False),
            "gen_nodes": gp.get("node_count"),
            "brand_exists": brand_exists.get(brand),
            "total": round(trend_pts + 25 + news_pts + bpts + recency, 1),
        })

rows.sort(key=lambda r: (-r["total"], -r["news_count"], -r["trend_raw"], r["brand"], r["model"]))

print("=== recent-upload brands (recency -10) ===")
print(sorted(recent_brands))
print()
print("=== FINAL CORRECTED TOP 15 (v2 stricter) ===")
for i, r in enumerate(rows[:15], 1):
    wiki = r["wiki"]
    wtxt = "NONE"
    if wiki:
        wtxt = (f"{wiki['path'].split('wiki/series/')[-1]} nodes={wiki['nodes']} hp={wiki['hp']} "
                f"flat={wiki['generator_flat']} by={wiki['matched_by']}")
    print(f"{i:>2}. {r['brand']} {r['model']} | total={r['total']} | trend={r['trend_pts']}({r['trend_src']}) | "
          f"news={r['news_count']}({r['news_pts']}) [{','.join(str(h['n']) for h in r['news_hits']) or '-'}] | "
          f"blue={r['blue_total']}({r['blue_src']},{r['blue_pts']},{r['blue_note']}) | recency={r['recency']} | "
          f"gen={r['gen_reachable']}/{r['gen_nodes']} | exists={r['brand_exists']} | wiki: {wtxt}")

print("\n=== news hit detail for top 12 ===")
for r in rows[:12]:
    for h in r["news_hits"]:
        print(f"  {r['brand']} {r['model']} <- brief #{h['n']} [{h['source']}] {h['title']}")

(AGENT / "topic_priority_final_2026-12-11.json").write_text(
    json.dumps({"recent_brands": sorted(recent_brands), "top": rows[:20]}, ensure_ascii=False, indent=1),
    encoding="utf-8")
