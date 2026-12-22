#!/usr/bin/env python3
"""Read-only CORRECTED ranking audit for topic_priority_v2 (2026-12-01).

Does NOT modify production code. Recomputes the Top 8 with:
  - trend: RSS v3 real basis (no mixed/last-write-wins corruption)
  - news: model-level word-boundary + shared-code-token exclusion
  - blue ocean: LIVE competitor table (sum both channels), missing row = UNKNOWN
  - wiki gate: rglob + node count (regex 'Node\\s+\\d+:')
  - YT totals: recovered from prior priority-*.md reports (no extra API quota)
  - generator: script_generator.read_series_page(brand, model) reachability

Usage: .venv/bin/python3 agent-meta/audit_corrected_ranking_2026-12-01.py
"""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

NODE_RE = re.compile(r"Node\s+\d+\s*:", re.IGNORECASE)
EXPORT = BASE / "exports" / "topic-priority"


# ── loaders ────────────────────────────────────────────────
def load_trend_sections():
    """Return (api_all, rss_v3_full) from trend-report.md."""
    txt = (BASE / "agent-meta/trend-report.md").read_text(encoding="utf-8")
    api, rss = {}, {}
    in_rss = False
    for line in txt.splitlines():
        if line.startswith("## "):
            in_rss = "RSS v3 Read-Only Supplement" in line
            continue
        if in_rss:
            m = re.match(r"^-\s+(?P<kw>[^:]+):\s+(?P<score>\d+)\s+(?P<arrow>[^\s]+)\s+(?P<vel>[\d.]+)x\s+src=(?P<src>\d+)", line.strip())
            if m:
                rss[m.group("kw").strip()] = {
                    "score": int(m.group("score")),
                    "vel": m.group("vel"),
                    "src": int(m.group("src")),
                }
        else:
            m = re.match(r"^-\s+(?P<kw>[^:]+):\s+(?P<score>\d+)", line.strip())
            if m:
                api[m.group("kw").strip()] = int(m.group("score"))
    return api, rss


def load_brief():
    """[(idx, title)]"""
    txt = (BASE / "agent-meta/daily-brief.md").read_text(encoding="utf-8")
    out = []
    for line in txt.splitlines():
        m = re.match(r"^\*\*(\d+)\.\s+\[(?P<src>[^\]]+)\]\s*(?P<title>.+?)\*\*\s*$", line.strip())
        if m:
            out.append((int(m.group(1)), m.group("title").strip()))
    return out


def load_live_blue():
    txt = (BASE / "agent-meta/competitor-analysis-phase2-enhanced.md").read_text(encoding="utf-8")
    out = {}
    for line in txt.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) != 4:
            continue
        try:
            k, m = int(cells[1]), int(cells[2])
        except ValueError:
            continue
        out[cells[0].lower()] = k + m
    return out


def load_yt_history():
    """Recover YT totals from prior priority-*.md reports (avoid API quota)."""
    yt = {}
    for p in sorted(EXPORT.glob("priority-*.md")):
        txt = p.read_text(encoding="utf-8")
        # blocks like "### 🥇 Porsche 911" ... "**YT Search:** 1000000 results"
        blocks = re.split(r"\n### ", txt)
        for b in blocks[1:]:
            head = b.split("\n", 1)[0].strip()
            name = re.sub(r"^[^\w]+", "", head)
            name = re.sub(r"\s+", " ", name).strip()
            m = re.search(r"\*\*YT Search:\*\*\s*([\d,]+)\s*results", b)
            if m and name:
                v = int(m.group(1).replace(",", ""))
                prev = yt.get(name)
                if prev is None or v > prev:
                    yt[name] = v
    return yt


def prod_blue_hardcode():
    txt = (BASE / "scripts/topic_priority_v2.py").read_text(encoding="utf-8")
    m = re.search(r"KNOWN_COUNTS\s*=\s*\{(.*?)\}", txt, re.S)
    body = m.group(1)
    out = {}
    for mm in re.finditer(r"'([^']+)'\s*:\s*(\d+)", body):
        out[mm.group(1).lower()] = int(mm.group(2))
    return out


# ── helpers ────────────────────────────────────────────────
def wb(needle, text):
    pat = r"(?<![a-z0-9])" + re.escape(needle.lower()) + r"(?![a-z0-9])"
    return re.search(pat, text.lower()) is not None


# brand -> (model tokens that are distinctive, tokens shared with sibling models)
MODEL_TOKENS = {
    ("porsche", "911"): (["911"], []),
    ("porsche", "718 cayman"): (["cayman"], ["718"]),
    ("porsche", "boxster"): (["boxster"], ["718"]),
    ("porsche", "panamera"): (["panamera"], []),
    ("porsche", "taycan"): (["taycan"], []),
    ("porsche", "918 spyder"): (["spyder"], ["918"]),
    ("tesla", "roadster"): (["tesla roadster"], ["roadster"]),
    ("tesla", "model s"): (["model s"], []),
    ("tesla", "model 3"): (["model 3"], []),
    ("bmw", "m3"): (["m3"], []),
    ("bmw", "m4"): (["m4"], []),
    ("bmw", "m5"): (["m5"], []),
    ("bmw", "m8"): (["m8"], []),
    ("bmw", "i8"): (["i8"], []),
    ("mercedes", "amg gt"): (["amg gt"], []),
    ("mercedes", "amg a45"): (["a45"], []),
    ("mercedes", "c63 amg"): (["c63"], []),
    ("mercedes", "e63 amg"): (["e63"], []),
    ("mercedes", "sls amg"): (["sls"], []),
    ("ferrari", "458 italia"): (["458"], []),
    ("ferrari", "488 gtb"): (["488"], ["gtb"]),
    ("ferrari", "f40"): (["f40"], []),
    ("ferrari", "laferrari"): (["laferrari"], []),
    ("ferrari", "812 superfast"): (["812"], []),
    ("mclaren", "720s"): (["720s"], []),
    ("mclaren", "570s"): (["570s"], []),
    ("mclaren", "600lt"): (["600lt"], []),
    ("mclaren", "675lt"): (["675lt"], []),
    ("mclaren", "p1"): (["mclaren p1"], ["p1"]),
    ("mclaren", "f1"): (["mclaren f1"], ["f1"]),
    ("mclaren", "mp4-12c"): (["mp4"], []),
    ("mclaren", "senna"): (["senna"], []),
    ("mclaren", "artura"): (["artura"], []),
    ("bugatti", "veyron"): (["veyron"], []),
    ("bugatti", "chiron"): (["chiron"], []),
    ("bugatti", "divo"): (["divo"], []),
    ("bugatti", "tourbillon"): (["tourbillon"], []),
    ("lamborghini", "huracan"): (["huracan"], []),
    ("lamborghini", "aventador"): (["aventador"], []),
    ("lamborghini", "gallardo"): (["gallardo"], []),
    ("lamborghini", "murcielago"): (["murcielago"], []),
    ("lamborghini", "diablo"): (["diablo"], []),
    ("lamborghini", "countach"): (["countach"], []),
    ("lamborghini", "miura"): (["miura"], []),
    ("honda", "nsx"): (["nsx"], []),
    ("nissan", "gt-r r35"): (["gt-r r35", "r35"], ["gt-r"]),
    ("nissan", "gt-r r34"): (["gt-r r34", "r34"], ["gt-r"]),
    ("nissan", "skyline gt-r"): (["skyline"], []),
    ("toyota", "supra"): (["supra"], []),
    ("toyota", "gr supra"): (["gr supra"], ["supra"]),
    ("audi", "r8"): (["r8"], []),
    ("audi", "tt"): (["audi tt"], ["tt"]),
    ("audi", "rs6"): (["rs6"], []),
}


def news_corrected(brief, brand, model):
    toks, shared = MODEL_TOKENS.get((brand.lower(), model.lower()), ([model.lower()], []))
    hits, brand_only = [], []
    for idx, title in brief:
        t = title.lower()
        if any(wb(tok, t) for tok in toks):
            hits.append((idx, title))
        elif wb(brand.lower(), t) and not any(wb(s, t) for s in shared):
            brand_only.append((idx, title))
    return hits, brand_only


def news_production(brief, brand, model):
    ml, bl = model.lower(), brand.lower()
    return [(i, t) for i, t in brief if ml in t.lower() or bl in t.lower()]


def wiki_rglob(brand, model):
    root = BASE / "wiki" / "series"
    hits = []
    b = brand.lower()
    for p in root.rglob("*.md"):
        rel = str(p.relative_to(root)).lower()
        if b not in rel:
            continue
        tokens = [t for t in re.split(r"[^a-z0-9]+", model.lower()) if t not in
                  ("porsche", "ferrari", "tesla", "bmw", "mclaren", "bugatti",
                   "lamborghini", "mercedes", "honda", "nissan", "toyota", "audi",
                   "amg", "gt", "r35", "model", "s", "roadster", "italia", "spyder",
                   "cayman", "skyline", "artura", "countach", "miura", "countach")]
        if tokens and all(t in rel for t in tokens):
            hits.append(p)
    return hits


def node_info(p):
    try:
        txt = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return 0, 0, 0
    return len(NODE_RE.findall(txt)), len(txt), txt.count("?")


def blue_pts(gap):
    if gap is None:
        return None
    if gap <= 2:
        return 20
    if gap <= 5:
        return 15
    if gap <= 15:
        return 10
    return 3


def main():
    api, rss = load_trend_sections()
    brief = load_brief()
    live_blue = load_live_blue()
    hard_blue = prod_blue_hardcode()
    yt_hist = load_yt_history()

    print("### TREND: API(live) all keywords")
    print("   ", api)
    print("### TREND: RSS v3 full ranking")
    for k, v in sorted(rss.items(), key=lambda kv: -kv[1]["score"]):
        print(f"    {k:18s} {v['score']:3d} vel={v['vel']}x src={v['src']}")
    print()

    # production trend (mixed + last-write-wins) — replicate exactly
    prod_trend = {}
    txt = (BASE / "agent-meta/trend-report.md").read_text(encoding="utf-8")
    for line in txt.splitlines():
        m = re.search(r"\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)", line)
        if m:
            prod_trend[m.group(1).strip()] = int(m.group(2))
    print("### PRODUCTION trend dict (mixed, last-write-wins):")
    print("   ", prod_trend)
    print()

    # brand -> trend lookup for corrected RSS basis
    BRAND_TREND_RSS = {
        "ferrari": "Ferrari", "porsche": "Porsche 911", "lamborghini": "Lamborghini",
        "mclaren": None, "bugatti": None, "bmw": "BMW M3", "mercedes": "Mercedes AMG",
        "audi": None, "nissan": "Nissan GT-R", "toyota": "Toyota Supra", "honda": "Honda NSX",
        "tesla": "Tesla Model 3",
    }
    BRAND_TREND_API = {
        "ferrari": "Ferrari", "porsche": "Porsche 911", "lamborghini": "Lamborghini",
        "mclaren": None, "bugatti": None, "bmw": "BMW M3", "mercedes": "Mercedes AMG",
        "audi": None, "nissan": "Nissan GT-R", "toyota": "Toyota Supra", "honda": "Honda NSX",
        "tesla": "Tesla Model 3",
    }

    import topic_priority_v2 as tpv
    import script_generator as sg

    prod_cands = tpv.expand_candidates(prod_trend)
    print(f"### production candidate universe: {len(prod_cands)}")
    print()

    rows = []
    for brand, model, _t in prod_cands:
        bl = brand.lower()
        ml = model.lower()
        # --- trend
        kw = BRAND_TREND_RSS.get(bl)
        tr_rss = rss.get(kw, {}).get("score", 0) if kw else 0
        kwa = BRAND_TREND_API.get(bl)
        tr_api = api.get(kwa, 0) if kwa else 0
        tr_prod = prod_trend.get(kw if kw else brand, 0)
        # --- news
        nc_hits, nc_brand = news_corrected(brief, brand, model)
        np_hits = news_production(brief, brand, model)
        # --- blue ocean
        live_gap = live_blue.get(bl)
        hard_gap = hard_blue.get(bl)
        live_gap = live_gap if live_gap is not None else live_blue.get(bl.replace("-", " "))
        # --- wiki
        pages = wiki_rglob(brand, model)
        nodes = 0
        best = None
        for p in pages:
            n, sz, q = node_info(p)
            if n > nodes:
                nodes, best = n, p
        # --- yt
        yt = yt_hist.get(f"{brand} {model}", 0)
        # --- generator reach
        try:
            res = sg.read_series_page(brand, model)
        except Exception:
            res = None
        gen_reach = res is not None
        gen_nodes = 0
        gen_src = None
        if isinstance(res, dict):
            txt2 = str(res)
            gen_nodes = len(NODE_RE.findall(txt2))
            gen_src = res.get("_source") or res.get("source") or "?"
        rows.append({
            "brand": brand, "model": model,
            "tr_rss": tr_rss, "tr_api": tr_api, "tr_prod": tr_prod,
            "news_corr": len(nc_hits), "news_corr_items": nc_hits,
            "news_prod": len(np_hits), "news_prod_items": np_hits,
            "brand_only": nc_brand,
            "live_gap": live_gap, "hard_gap": hard_gap,
            "wiki_pages": pages, "wiki_nodes": nodes,
            "yt": yt, "gen_reach": gen_reach, "gen_nodes": gen_nodes, "gen_src": gen_src,
        })

    def score(r, basis, use_live_blue=True, use_corr_news=True):
        tr = r[f"tr_{basis}"]
        s = min(tr * 0.35, 35)
        s += min(r["yt"] * 0.02, 25)
        nh = r["news_corr"] if use_corr_news else r["news_prod"]
        s += min(nh * 7, 20)
        gap = r["live_gap"] if use_live_blue else r["hard_gap"]
        bp = blue_pts(gap)
        if bp is not None:
            s += bp
        return round(s, 1)

    for basis in ("rss", "api"):
        for r in rows:
            r[f"score_{basis}"] = score(r, basis)
        # production score recompute for comparison
        for r in rows:
            s = min(r["tr_prod"] * 0.35, 35) + min(r["yt"] * 0.02, 25) + min(r["news_prod"] * 7, 20)
            bp = blue_pts(r["hard_gap"])
            if bp is not None:
                s += bp
            r["score_prod"] = round(s, 1)

    print("=" * 118)
    print("CORRECTED TOP 8 — RSS v3 real trend basis")
    print("=" * 118)
    top = sorted(rows, key=lambda r: -r["score_rss"])[:8]
    for i, r in enumerate(top, 1):
        gap = r["live_gap"]
        gaptxt = f"{gap}" if gap is not None else "UNKNOWN(no live row)"
        wiki = f"{r['wiki_nodes']} nodes" if r["wiki_pages"] else "NO PAGE"
        gen = "reachable" if r["gen_reach"] else "NO PAGE"
        print(f"{i}. {r['brand']} {r['model']:14s} score={r['score_rss']:5.1f} | "
              f"trend_rss={r['tr_rss']:2d}(api {r['tr_api']:2d}, prod {r['tr_prod']:2d}) | "
              f"news {r['news_corr']}(prod {r['news_prod']}) | gap={gaptxt} (hard {r['hard_gap']}) | "
              f"wiki={wiki} | gen={gen} | yt={r['yt']}")
        if r["news_corr_items"]:
            for idx, t in r["news_corr_items"]:
                print(f"       model-news #{idx}: {t[:88]}")
        if not r["news_corr_items"] and r["news_prod_items"]:
            print(f"       (production claimed {r['news_prod']} news hits — all false positives:)")
            for idx, t in r["news_prod_items"][:4]:
                print(f"          prod-hit #{idx}: {t[:84]}")
        if r["brand_only"]:
            print(f"       brand-only articles ({len(r['brand_only'])}): " +
                  "; ".join(f"#{i} {t[:52]}" for i, t in r["brand_only"][:3]))
        if r["wiki_pages"]:
            for p in r["wiki_pages"]:
                print(f"       page: {p.relative_to(BASE)}")
    print()

    print("=" * 118)
    print("JUST OUTSIDE (9-14) — RSS v3 basis")
    print("=" * 118)
    for r in sorted(rows, key=lambda r: -r["score_rss"])[8:14]:
        print(f"    {r['brand']} {r['model']:14s} {r['score_rss']:5.1f} | news {r['news_corr']} | "
              f"gap {r['live_gap']} | wiki {'yes' if r['wiki_pages'] else 'NO'} ({r['wiki_nodes']} nodes) | "
              f"gen {'OK' if r['gen_reach'] else 'NO'}")
    print()

    print("=" * 118)
    print("CORRECTED TOP 8 — Google Trends API (live) basis")
    print("=" * 118)
    for i, r in enumerate(sorted(rows, key=lambda r: -r["score_api"])[:8], 1):
        print(f"{i}. {r['brand']} {r['model']:14s} score={r['score_api']:5.1f} | "
              f"trend_api={r['tr_api']:2d} | news {r['news_corr']} | gap {r['live_gap']} | "
              f"wiki {'yes' if r['wiki_pages'] else 'NO'} ({r['wiki_nodes']}n) | gen {'OK' if r['gen_reach'] else 'NO'}")
    print()

    print("=" * 118)
    print("PRODUCTION SCORE (as script computed) vs CORRECTED")
    print("=" * 118)
    for r in sorted(rows, key=lambda r: -r["score_prod"])[:10]:
        print(f"    {r['brand']} {r['model']:14s} prod={r['score_prod']:5.1f} -> corr_rss={r['score_rss']:5.1f} "
              f"(delta {r['score_rss']-r['score_prod']:+.1f})")
    print()

    print("=" * 118)
    print("SCRIPT-READY TEST: which candidates can script_generator.py actually use?")
    print("=" * 118)
    ready = [r for r in rows if r["gen_reach"] and r["gen_nodes"] > 0]
    for r in sorted(ready, key=lambda r: -r["score_rss"]):
        print(f"    {r['brand']} {r['model']:14s} score_rss={r['score_rss']:5.1f} | "
              f"gen nodes={r['gen_nodes']} | wiki nodes={r['wiki_nodes']} | yt={r['yt']}")
    print(f"    TOTAL script-ready with nodes: {len(ready)} of {len(rows)}")
    print()

    # save corrected ranking json for the report
    out = BASE / "agent-meta" / "corrected-ranking-2026-12-01.json"
    serial = []
    for r in sorted(rows, key=lambda r: -r["score_rss"]):
        serial.append({
            "brand": r["brand"], "model": r["model"],
            "score_rss": r["score_rss"], "score_api": r["score_api"], "score_prod": r["score_prod"],
            "trend_rss": r["tr_rss"], "trend_api": r["tr_api"], "trend_prod": r["tr_prod"],
            "news_corr": r["news_corr"], "news_prod": r["news_prod"],
            "live_gap": r["live_gap"], "hard_gap": r["hard_gap"],
            "wiki_nodes": r["wiki_nodes"],
            "wiki_pages": [str(p.relative_to(BASE)) for p in r["wiki_pages"]],
            "gen_reach": r["gen_reach"], "gen_nodes": r["gen_nodes"],
            "yt": r["yt"],
        })
    out.write_text(json.dumps(serial, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[saved] {out}")


if __name__ == "__main__":
    main()
