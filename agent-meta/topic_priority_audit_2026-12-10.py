#!/usr/bin/env python3
"""Topic Priority V2 read-only audit — 2026-12-10.
Recomputes the ranking with: RSS v3 real trend, strict model-level news,
LIVE competitor table (+cache fallback for missing brands), rglob wiki gate,
three-layer readiness (page exists / node count / generator-reachable).
Does NOT write to trend-history, wiki, DB, or any report file.
"""
import json, re, sys
from pathlib import Path
from collections import defaultdict

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
WIKI = BASE / "wiki" / "series"

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:|^\|\s*\d+\s*\|)", re.M | re.I)
HP_RE = re.compile(r"\d{2,4}\s*(?:hp|PS\b|bhp)", re.I)

out = {}

# ---------- 1. TREND: RSS v3 real table (last "All Keywords (RSS v3)" block) ----------
trend_txt = (AGENT / "trend-report.md").read_text(encoding="utf-8", errors="replace")
rss_blocks = re.findall(r"### All Keywords \(RSS v3\)(.*?)(?=\n_|\n##|\Z)", trend_txt, re.S)
rss_v3 = {}
if rss_blocks:
    for line in rss_blocks[-1].strip().splitlines():
        m = re.match(r"-\s*(.+?):\s*(\d+)\s*\|\s*vel=([\d.]+)x\s*\|\s*src=(\d+)\s*\|\s*recent=(\d+)", line.strip())
        if m:
            rss_v3[m.group(1).strip()] = {
                "score": int(m.group(2)), "vel": float(m.group(3)),
                "src": int(m.group(4)), "recent": int(m.group(5)),
            }
# pytrends main table (placeholder velocity/src)
pyr = {}
for m in re.finditer(r"^-\s*(.+?):\s*(\d+)\s*(?:🟡|⚪|🟢|🔴)", trend_txt, re.M):
    pyr.setdefault(m.group(1).strip(), int(m.group(2)))
out["trend_rss_v3"] = rss_v3
out["trend_pytrends"] = pyr

# ---------- 2. NEWS: strict model-level match over brief titles + URL slugs ----------
brief = (AGENT / "daily-brief.md").read_text(encoding="utf-8", errors="replace")
items = []
for m in re.finditer(r"\*\*(\d+)\.\s*\[([^\]]+)\]\s*(.+?)\*\*\s*\n(?:\s*🇨🇳[^\n]*\n)?\s*🔗\s*(\S+)(?:\n\s*📝\s*(.*?))?(?=\n\n|\n---|\Z)", brief, re.S):
    n, source, title, url, desc = m.groups()
    items.append({"n": int(n), "source": source.strip(), "title": title.strip(),
                  "url": url.strip(), "desc": (desc or "").strip()})
out["news_item_count"] = len(items)

def strict_hits(brand, model):
    """Model-level match: full model phrase OR distinctive multi-char token.
    Excludes brand-only hits and single-char tokens (Model S -> 's')."""
    toks = [t for t in re.split(r"[^a-z0-9]+", model.lower()) if len(t) > 1]
    hits = []
    for it in items:
        hay = (it["title"] + " " + it["url"]).lower()
        hay = re.sub(r"[^a-z0-9]+", " ", hay)
        phrase = re.sub(r"[^a-z0-9]+", " ", model.lower()).strip()
        phrase_hit = phrase in hay
        # distinct token hit: token must appear, and if model is multi-token,
        # at least one token that is NOT a shared chassis code
        shared = {"718", "911", "m3", "m4", "m5", "m8", "gt", "s"}
        distinct = [t for t in toks if t not in shared] or toks
        tok_hit = all(t in hay.split() for t in distinct[:2]) if len(distinct) >= 2 else (distinct[0] in hay.split() if distinct else False)
        if phrase_hit or tok_hit:
            hits.append({"n": it["n"], "source": it["source"], "title": it["title"]})
    return hits

# ---------- 3. COMPETITOR: LIVE table + cache fallback ----------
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
                      "maserati", "bentley", "rolls royce", "alpine", "koenigsegg", "pagani"]:
                if b in t:
                    cache_counts[b] = cache_counts.get(b, 0) + 1
out["competitor_cache_counts"] = cache_counts

# ---------- 4. WIKI three-layer readiness ----------
NODE_EMOJI = "\U0001F17F\uFE0F"
def node_count(txt):
    return len(NODE_RE.findall(txt)) + len(re.findall(re.escape(NODE_EMOJI), txt))

def hp_count(txt):
    return len([m for m in re.finditer(r"(?m)^\s*[•\-*]?\s*(?:馬力|Horsepower|Power|HP)\s*[:：]?\s*([^\n|]+)", txt) if HP_RE.search(m.group(1))])

series_files = sorted(WIKI.rglob("*.md"))
out["wiki_series_total"] = len(series_files)
node_bearing = []
for f in series_files:
    txt = f.read_text(encoding="utf-8", errors="replace")
    n = node_count(txt)
    if n > 0:
        node_bearing.append({"path": str(f.relative_to(BASE)), "nodes": n, "bytes": f.stat().st_size,
                             "hp": hp_count(txt)})
out["wiki_node_bearing"] = len(node_bearing)
out["wiki_stub_count"] = len(series_files) - len(node_bearing)

# generator-reachable (flat files only, as script_generator does)
flat_reachable = {}
for f in series_files:
    if f.parent == WIKI or f.parent.parent == WIKI:  # wiki/series/<brand>/<file>.md
        txt = f.read_text(encoding="utf-8", errors="replace")
        flat_reachable[str(f.relative_to(BASE))] = {"nodes": node_count(txt), "hp": hp_count(txt)}
out["generator_reachable_count"] = len(flat_reachable)

def find_page(brand_slug, model):
    """rglob search for a page matching brand + model tokens."""
    bdir = WIKI / brand_slug
    if not bdir.exists():
        return None
    toks = [t for t in re.split(r"[^a-z0-9]+", model.lower()) if len(t) > 1]
    best = None
    for f in bdir.rglob("*.md"):
        stem = f.stem.lower() + " " + str(f.parent.relative_to(bdir)).lower()
        st = re.sub(r"[^a-z0-9]+", " ", stem)
        if all(t in st.split() for t in toks):
            txt = f.read_text(encoding="utf-8", errors="replace")
            cand = {"path": str(f.relative_to(BASE)), "bytes": f.stat().st_size,
                    "nodes": node_count(txt), "hp": hp_count(txt)}
            if best is None or cand["nodes"] > best["nodes"]:
                best = cand
    return best

# ---------- 5. CANDIDATE POOL from BRAND_SERIES in the script ----------
sys.path.insert(0, str(BASE / "scripts"))
src = (BASE / "scripts" / "topic_priority_v2.py").read_text(encoding="utf-8", errors="replace")
bs_block = re.search(r"BRAND_SERIES\s*=\s*\{(.*?)\n\}", src, re.S)
brand_series = {}
if bs_block:
    for m in re.finditer(r"'([^']+)'\s*:\s*\[([^\]]*)\]", bs_block.group(1)):
        brand_series[m.group(1)] = re.findall(r"'([^']+)'", m.group(2))
out["brand_series"] = brand_series

# ---------- 6. SCORING (corrected basis) ----------
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def blue_ocean(brand):
    b = brand.lower()
    if b in live_counts:
        return live_counts[b]["total"], "LIVE"
    if b in cache_counts:
        return cache_counts[b], "cache"
    return None, "UNKNOWN"

def trend_for(brand, model):
    """Model-specific keyword first; brand-level keyword propagates to all models
    of that brand (per doctrine). Model-specific does NOT boost siblings."""
    m = model.lower()
    # exact model keyword match
    for k, v in rss_v3.items():
        if k.lower() == m:
            return v["score"], f"RSSv3 exact '{k}'"
    # brand-level keyword in rss_v3
    for k, v in rss_v3.items():
        kl = k.lower()
        if kl in (brand.lower(), brand.lower().replace("-", " ")) and " " not in m:
            # brand keyword -> applies to all models of brand
            return v["score"], f"RSSv3 brand '{k}'"
        if kl == brand.lower() and " " in m:
            return v["score"], f"RSSv3 brand '{k}'"
    # brand keyword may be more specific than brand name (e.g. 'Mercedes AMG' for brand Mercedes)
    for k, v in rss_v3.items():
        if k.lower().startswith(brand.lower().split()[0]) and brand.lower().split()[0] not in ("the",):
            return v["score"], f"RSSv3 brand-ish '{k}'"
    return 0, "none"

rows = []
for brand, models in brand_series.items():
    slug = slugify(brand)
    for model in models:
        tscore, tsrc = trend_for(brand, model)
        hits = strict_hits(brand, model)
        bo, bosrc = blue_ocean(brand)
        # blue ocean: <=5 -> 15, <=10 -> 12, <=20 -> 9, <=30 -> 6, else 3 ; unknown -> 8 (neutral)
        if bo is None:
            bo_pts, bo_note = 8, "unknown"
        elif bo <= 5:
            bo_pts, bo_note = 15, "deep blue ocean"
        elif bo <= 10:
            bo_pts, bo_note = 12, "blue ocean"
        elif bo <= 20:
            bo_pts, bo_note = 9, "moderate"
        elif bo <= 30:
            bo_pts, bo_note = 6, "crowded"
        else:
            bo_pts, bo_note = 3, "saturated"
        trend_pts = round(tscore * 25 / 100, 1)
        news_pts = min(len(hits) * 7, 20)
        page = find_page(slug, model)
        # YT demand proxy: read from the saved report (script already called the live API today)
        rows.append({
            "brand": brand, "model": model, "slug": slug,
            "trend_pts": trend_pts, "trend_src": tsrc, "trend_raw": tscore,
            "news_hits": hits, "news_pts": news_pts,
            "blue_total": bo, "blue_src": bosrc, "blue_pts": bo_pts, "blue_note": bo_note,
            "wiki": page,
            "total": round(trend_pts + 25 + news_pts + bo_pts, 1),
        })

rows.sort(key=lambda r: (-r["total"], r["brand"], r["model"]))
out["corrected_top"] = rows[:16]

# report YT totals from today's saved report
yt = {}
rep = (BASE / "exports" / "topic-priority" / "priority-2026-12-10.md").read_text(encoding="utf-8")
for m in re.finditer(r"###\s*\d+️?\s*(.+?)\n\*\*Score.*?\*\*YT Search:\*\*\s*(\d+)", rep, re.S):
    yt[m.group(1).strip()] = int(m.group(2))
out["yt_from_report"] = yt

print(json.dumps(out, ensure_ascii=False, indent=1))
