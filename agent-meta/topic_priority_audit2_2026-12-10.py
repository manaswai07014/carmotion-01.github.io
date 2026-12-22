#!/usr/bin/env python3
"""Topic Priority V2 read-only audit v2 — 2026-12-10.
Fixes v1 token-matching false positives. Adds real script_generator.read_series_page() probe.
Read-only: does not write trend-history, wiki, DB, or reports.
"""
import json, re, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
WIKI = BASE / "wiki" / "series"

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:)", re.M)
NODE_EMOJI = "\U0001F17F\uFE0F"
HP_LINE_RE = re.compile(r"(?mi)^\s*(?:[•\-*]\s*)?(?:馬力資料|Horsepower|Power|HP)\s*[:：]?\s*([^\n|]+)")
HP_NUM_RE = re.compile(r"\d{2,4}\s*(?:hp|PS\b|bhp|cv)", re.I)

out = {}

# ---------- TREND ----------
trend_txt = (AGENT / "trend-report.md").read_text(encoding="utf-8", errors="replace")
rss_blocks = re.findall(r"### All Keywords \(RSS v3\)(.*?)(?=\n_|\n##|\Z)", trend_txt, re.S)
rss_v3 = {}
if rss_blocks:
    for line in rss_blocks[-1].strip().splitlines():
        m = re.match(r"-\s*(.+?):\s*(\d+)\s*\|\s*vel=([\d.]+)x\s*\|\s*src=(\d+)\s*\|\s*recent=(\d+)", line.strip())
        if m:
            rss_v3[m.group(1).strip()] = {"score": int(m.group(2)), "vel": float(m.group(3)),
                                         "src": int(m.group(4)), "recent": int(m.group(5))}
out["trend_rss_v3"] = rss_v3

# ---------- NEWS items ----------
brief = (AGENT / "daily-brief.md").read_text(encoding="utf-8", errors="replace")
items = []
for m in re.finditer(r"\*\*(\d+)\.\s*\[([^\]]+)\]\s*(.+?)\*\*\s*\n(?:\s*🇨🇳[^\n]*\n)?\s*🔗\s*(\S+)(?:\n\s*📝\s*(.*?))?(?=\n\n|\n---|\Z)", brief, re.S):
    n, source, title, url, desc = m.groups()
    items.append({"n": int(n), "source": source.strip(), "title": title.strip(),
                  "url": url.strip(), "desc": (desc or "").strip()})
out["news_item_count"] = len(items)

def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()

# tokens that are chassis codes shared across sibling models -> exclude from model match
SHARED_CODES = {"718", "911", "959", "gt", "s", "r", "m"}

def model_match(brand, model):
    """Strict model-level match on title + URL slug.
    Requires the FULL model phrase, OR all distinctive tokens (len>1, not shared code).
    Brand alone never counts."""
    phrase = norm(model)
    phrase_tokens = [t for t in phrase.split() if len(t) > 1 and t not in SHARED_CODES]
    hits = []
    for it in items:
        hay = norm(it["title"] + " " + it["url"])
        hay_tokens = set(hay.split())
        if phrase and phrase in hay:
            hits.append({"n": it["n"], "source": it["source"], "title": it["title"], "how": "phrase"})
        elif len(phrase_tokens) >= 2 and all(t in hay_tokens for t in phrase_tokens):
            hits.append({"n": it["n"], "source": it["source"], "title": it["title"], "how": "tokens"})
        elif len(phrase_tokens) == 1 and len(phrase) > 2 and phrase_tokens[0] in hay_tokens:
            # single distinctive token, but require it not be a generic word
            if phrase_tokens[0] not in {"one", "three", "gt3", "road"}:
                hits.append({"n": it["n"], "source": it["source"], "title": it["title"], "how": "token"})
    return hits

# ---------- COMPETITOR ----------
comp_txt = (AGENT / "competitor-analysis-phase2-enhanced.md").read_text(encoding="utf-8", errors="replace")
live_counts = {}
for m in re.finditer(r"^\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*[^|]+\|\s*$", comp_txt, re.M):
    brand = m.group(1).strip().lower()
    if brand in ("channel", "brand") or brand.startswith("-"):
        continue
    live_counts[brand] = {"kizzombie": int(m.group(2)), "motomorfosis": int(m.group(3)),
                          "total": int(m.group(2)) + int(m.group(3))}
out["competitor_live"] = live_counts

cache_counts = {}
cache_path = AGENT / "competitor-cache.json"
if cache_path.exists():
    cache = json.loads(cache_path.read_text(encoding="utf-8"))
    for ch, block in cache.items():
        if not isinstance(block, dict):
            continue
        for v in block.get("videos", []) or []:
            t = (v.get("title") or "").lower()
            for b in ["audi", "tesla", "ford", "mazda", "volkswagen", "dodge", "chevrolet",
                      "jeep", "subaru", "porsche", "ferrari", "lamborghini", "bmw", "mercedes",
                      "toyota", "honda", "nissan", "mclaren", "bugatti", "aston martin",
                      "maserati", "bentley", "rolls royce", "alpine", "koenigsegg", "pagani",
                      "range rover", "ktm"]:
                if b in t:
                    cache_counts[b] = cache_counts.get(b, 0) + 1
out["competitor_cache_counts"] = cache_counts

# ---------- WIKI layers ----------
def node_count(txt):
    return len(NODE_RE.findall(txt)) + len(re.findall(re.escape(NODE_EMOJI), txt))

def hp_count(txt):
    n = 0
    for m in HP_LINE_RE.finditer(txt):
        if HP_NUM_RE.search(m.group(1)):
            n += 1
    return n

series_files = sorted(WIKI.rglob("*.md"))
out["wiki_series_total"] = len(series_files)
node_bearing = []
flat_reachable = {}
for f in series_files:
    txt = f.read_text(encoding="utf-8", errors="replace")
    nc, hc = node_count(txt), hp_count(txt)
    if nc > 0:
        node_bearing.append({"path": str(f.relative_to(BASE)), "nodes": nc, "hp": hc, "bytes": f.stat().st_size})
    if f.parent.parent == WIKI:  # wiki/series/<brand>/<file>.md  (flat, generator-reachable)
        flat_reachable[str(f.relative_to(BASE))] = {"nodes": nc, "hp": hc}
out["wiki_node_bearing"] = len(node_bearing)
out["wiki_stub_count"] = len(series_files) - len(node_bearing)
out["generator_flat_reachable"] = flat_reachable
out["generator_flat_with_nodes"] = {k: v for k, v in flat_reachable.items() if v["nodes"] > 0}

# wiki/generations layer
gen_dir = BASE / "wiki" / "generations"
gen_files = sorted(gen_dir.rglob("*.md")) if gen_dir.exists() else []
gen_nodes = 0
for f in gen_files:
    gen_nodes += node_count(f.read_text(encoding="utf-8", errors="replace"))
out["wiki_generations"] = {"files": len(gen_files), "nodes": gen_nodes}

# ---------- BRAND_SERIES ----------
src = (BASE / "scripts" / "topic_priority_v2.py").read_text(encoding="utf-8", errors="replace")
bs_block = re.search(r"BRAND_SERIES\s*=\s*\{(.*?)\n\}", src, re.S)
brand_series = {}
for m in re.finditer(r"'([^']+)'\s*:\s*\[([^\]]*)\]", bs_block.group(1)):
    brand_series[m.group(1)] = re.findall(r"'([^']+)'", m.group(2))
out["brand_series"] = brand_series

# ---------- TREND mapping ----------
def trend_for(brand, model):
    """Model-specific keyword -> applies ONLY to that model.
    Brand-level keyword (single-word brand name) -> propagates to all models of brand."""
    m = norm(model)
    b = norm(brand)
    # 1. exact model keyword
    for k, v in rss_v3.items():
        if norm(k) == m:
            return v["score"], f"RSSv3 model '{k}'"
    # 2. model keyword that contains the brand+model e.g. "Mercedes AMG" for brand Mercedes model AMG GT
    if " " in m:
        bmodel = f"{b} {m}"
        for k, v in rss_v3.items():
            if norm(k) == bmodel:
                return v["score"], f"RSSv3 brand+model '{k}'"
    # 3. brand-level keyword (single word == brand name)
    for k, v in rss_v3.items():
        nk = norm(k)
        if nk == b:
            return v["score"], f"RSSv3 brand '{k}'"
        # brand prefix word (Mercedes -> 'Mercedes AMG')
        if b and nk.startswith(b + " ") and b not in ("a", "the"):
            return v["score"], f"RSSv3 brand-family '{k}'"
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
    bdir = WIKI / brand_slug
    if not bdir.exists():
        return None
    toks = [t for t in norm(model).split() if len(t) > 1]
    best = None
    for f in bdir.rglob("*.md"):
        st = norm(f.stem + " " + str(f.parent.relative_to(bdir)))
        if toks and all(t in st.split() for t in toks):
            txt = f.read_text(encoding="utf-8", errors="replace")
            cand = {"path": str(f.relative_to(BASE)), "bytes": f.stat().st_size,
                    "nodes": node_count(txt), "hp": hp_count(txt),
                    "generator_flat": f.parent.parent == WIKI}
            if best is None or (cand["nodes"], cand["bytes"]) > (best["nodes"], best["bytes"]):
                best = cand
    return best

# ---------- generator probe (real import) ----------
sys.path.insert(0, str(BASE / "scripts"))
gen_probe = {}
try:
    import importlib
    sg = importlib.import_module("script_generator")
    for brand, models in brand_series.items():
        for model in models:
            try:
                res = sg.read_series_page(brand.lower(), model)
            except Exception as e:
                res = {"error": str(e)}
            if res is None:
                gen_probe[f"{brand}|{model}"] = {"reachable": False}
            else:
                nodes = res.get("nodes") or res.get("generations") or []
                gen_probe[f"{brand}|{model}"] = {
                    "reachable": True,
                    "node_count": len(nodes) if isinstance(nodes, list) else None,
                    "keys": sorted(res.keys())[:8] if isinstance(res, dict) else None,
                }
except Exception as e:
    out["generator_probe_error"] = str(e)
out["generator_probe"] = gen_probe

# ---------- SCORING ----------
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
        rows.append({
            "brand": brand, "model": model, "slug": slug,
            "trend_pts": trend_pts, "trend_src": tsrc, "trend_raw": tscore,
            "news_hits": hits, "news_pts": news_pts, "news_count": len(hits),
            "blue_total": bo, "blue_src": bosrc, "blue_pts": bpts, "blue_note": bnote,
            "wiki": page,
            "gen_reachable": gp.get("reachable", False),
            "gen_nodes": gp.get("node_count"),
            "total": round(trend_pts + 25 + news_pts + bpts, 1),
        })
rows.sort(key=lambda r: (-r["total"], -r["news_count"], r["brand"], r["model"]))
out["corrected_top"] = rows[:20]

# YT totals from today's saved report (live API already called by script)
yt = {}
rep = (BASE / "exports" / "topic-priority" / "priority-2026-12-10.md").read_text(encoding="utf-8")
for m in re.finditer(r"###\s*\d+\S*\s*(.+?)\n\*\*Score.*?\*\*YT Search:\*\*\s*(\d+)", rep, re.S):
    yt[m.group(1).strip()] = int(m.group(2))
out["yt_from_report"] = yt

print(json.dumps(out, ensure_ascii=False, indent=1))
