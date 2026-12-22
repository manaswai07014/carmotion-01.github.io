#!/usr/bin/env python3
"""Read-only audit for topic_priority_v2 Top 8 delivery (2026-12-07).

Does NOT modify production code. Recomputes:
  1. model-level news hits (word boundary + shared-code exclusion)
  2. live competitor counts (report table + cache fallback)
  3. wiki coverage via rglob + node counts in 3 formats
  4. script_generator.read_series_page() reachability
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

CANDIDATES = [
    ("Ferrari", "458 Italia"),
    ("Ferrari", "488 GTB"),
    ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"),
    ("Ferrari", "812 Superfast"),
    ("McLaren", "720S"),
    ("McLaren", "570S"),
    ("McLaren", "600LT"),
    ("Porsche", "911"),
    ("Porsche", "718 Cayman"),
    ("Porsche", "Boxster"),
    ("Porsche", "Panamera"),
    ("Porsche", "Taycan"),
    ("Lamborghini", "Huracan"),
    ("Lamborghini", "Aventador"),
    ("Lamborghini", "Gallardo"),
    ("Lamborghini", "Murcielago"),
    ("BMW", "M3"),
    ("Tesla", "Model 3"),
    ("Tesla", "Model S"),
    ("Tesla", "Roadster"),
    ("Bugatti", "Chiron"),
    ("Bugatti", "Divo"),
    ("Bugatti", "Veyron"),
    ("Nissan", "GT-R R35"),
    ("Honda", "NSX"),
    ("Toyota", "Supra"),
    ("Mazda", "RX-7"),
    ("Aston Martin", "Vanquish"),
    ("McLaren", "McL 6GT"),
    ("Mercedes", "G-Wagon"),
]

# shared numeric code tokens: model code belongs to one model only
SHARED_CODES = {
    "718": {"boxster"},
    "911": {"911"},
}

def word_boundary_hit(brand, model, text):
    """Return True if model phrase or distinctive token appears with word boundaries."""
    low = text.lower()
    model_l = model.lower()
    brand_l = brand.lower()

    # full model phrase
    pat = re.escape(model_l).replace(r"\ ", r"[\s\-]+")
    if re.search(r"(?<![a-z0-9])" + pat + r"(?![a-z0-9])", low):
        return True

    tokens = [t for t in re.findall(r"[a-z0-9]+", model_l) if t not in {"r35", "gt", "s"}]
    # shared code: only count if that code belongs to THIS model
    if len(tokens) == 1 and tokens[0].isdigit():
        allowed = SHARED_CODES.get(tokens[0], set())
        if allowed and model_l.split()[0] not in allowed:
            return False
        if not allowed:
            return False
    if not tokens:
        return False
    for t in tokens:
        if t.isdigit() and len(t) <= 2:
            continue
        if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            return True
    return False


def load_brief_items():
    p = BASE / "agent-meta/daily-brief.md"
    txt = p.read_text()
    items = []
    cur = None
    for line in txt.splitlines():
        m = re.match(r"^\*\*(\d+)\.\s+\[(.+?)\]\s*(.+?)\*\*\s*$", line.strip())
        if m:
            if cur:
                items.append(cur)
            cur = {"n": int(m.group(1)), "source": m.group(2), "title": m.group(3)}
        elif cur is not None and line.startswith("🔗"):
            cur["url"] = line.strip().lstrip("🔗 ").strip()
    if cur:
        items.append(cur)
    return items


def competitor_live():
    p = BASE / "agent-meta/competitor-analysis-phase2-enhanced.md"
    out = {}
    early = []
    if not p.exists():
        return out, early
    txt = p.read_text()
    in_early = False
    for line in txt.splitlines():
        if line.startswith("## 🚨 Early Warning"):
            in_early = True
            continue
        if line.startswith("## ") and not line.startswith("## 🚨 Early Warning"):
            in_early = False
        if in_early and line.strip().startswith("•"):
            early.append(line.strip().lstrip("•").strip())
        m = re.match(r"^\|\s*([^|]+?)\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|$", line)
        if m:
            brand = m.group(1).strip()
            if brand.lower() in {"channel", "brand", "------"} or set(brand) <= set("-"):
                continue
            out[brand.lower()] = {"kiz": int(m.group(2)), "moto": int(m.group(3)),
                                 "total": int(m.group(2)) + int(m.group(3))}
    return out, early


def cache_counts():
    p = BASE / "agent-meta/competitor-cache.json"
    if not p.exists():
        return {}, None
    d = json.loads(p.read_text())
    counts = defaultdict(int)
    for chan, block in d.items():
        if not isinstance(block, dict):
            continue
        for v in block.get("videos", []) or []:
            t = (v.get("title") or "").lower()
            for b in ["bugatti", "ferrari", "mclaren", "porsche", "lamborghini",
                      "aston martin", "maserati", "bentley", "rolls-royce", "bmw",
                      "mercedes", "nissan", "toyota", "honda", "audi", "tesla",
                      "ford", "volkswagen", "mazda", "subaru", "dodge", "jeep",
                      "chevrolet", "fiat", "alpine", "koenigsegg", "pagani", "bmw"]:
                if b in t:
                    counts[b] += 1
    return dict(counts), d.get("timestamp")


def wiki_find(brand, model):
    """rglob search for pages matching brand+model."""
    slug_brand = brand.lower().replace(" ", "-").replace("_", "-")
    slug_model = model.lower().replace(" ", "-").replace("_", "-")
    roots = [BASE / "wiki/series", BASE / "wiki/generations"]
    hits = []
    for root in roots:
        if not root.exists():
            continue
        for f in root.rglob("*.md"):
            rel = str(f.relative_to(BASE)).lower()
            parts = rel.split("/")
            has_brand = any(slug_brand == p or slug_brand.replace("-", "") == p.replace("-", "")
                            for p in parts)
            if not has_brand:
                continue
            fname = f.stem.lower()
            if slug_model in fname or slug_model.replace("-", "") in fname.replace("-", ""):
                hits.append(f)
    return hits


NODE_PATTERNS = [
    re.compile(r"Node\s+\d+\s*:"),
    re.compile(r"#\d+\s*:"),
    re.compile(r"^\|\s*\d+\s*\|", re.M),
]


def count_nodes(txt):
    best = 0
    for pat in NODE_PATTERNS:
        best = max(best, len(pat.findall(txt)))
    return best


def hp_count(txt):
    return len(re.findall(r"\d{3,4}\s*(?:hp|PS\b|bhp)", txt, re.I))


def main():
    print("=" * 70)
    print("TOPIC PRIORITY V2 — READ-ONLY DELIVERY AUDIT 2026-12-07")
    print("=" * 70)

    items = load_brief_items()
    print(f"\n[BRIEF] {len(items)} items loaded")
    for it in items:
        print(f"  #{it['n']:>2} [{it['source']}] {it['title'][:80]}")

    live, early = competitor_live()
    cache, cache_ts = cache_counts()
    print(f"\n[COMPETITOR LIVE] {len(live)} brand rows")
    for k, v in sorted(live.items(), key=lambda x: -x[1]["total"]):
        print(f"  {k:<16} kiz={v['kiz']:>3} moto={v['moto']:>3} total={v['total']:>3}")
    print(f"[COMPETITOR EARLY WARNING] {len(early)} titles")
    for e in early:
        print(f"  - {e[:90]}")
    print(f"[CACHE] ts={cache_ts} counts={cache}")

    # script_generator reachability
    try:
        import script_generator as sg
        have_sg = True
    except Exception as e:
        have_sg = False
        print(f"\n[script_generator] import failed: {e}")

    print("\n" + "=" * 70)
    print("CANDIDATE AUDIT")
    print("=" * 70)
    for brand, model in CANDIDATES:
        hits = [it for it in items if word_boundary_hit(brand, model, it["title"] + " " + it.get("url", ""))]
        titles_only = [it for it in items if word_boundary_hit(brand, model, it["title"])]
        pages = wiki_find(brand, model)
        page_info = []
        for p in pages:
            t = p.read_text(errors="ignore")
            page_info.append((p.relative_to(BASE), len(t), count_nodes(t), hp_count(t)))
        gen = ""
        if have_sg:
            try:
                res = sg.read_series_page(brand, model)
                if res is None:
                    gen = "NO_PAGE"
                else:
                    nodes = res.get("nodes", []) if isinstance(res, dict) else []
                    gen = f"reachable nodes={len(nodes)}"
                    if isinstance(res, dict):
                        gen += f" path={res.get('path', res.get('file', '?'))}"
            except Exception as e:
                gen = f"ERROR {type(e).__name__}: {e}"
        print(f"\n### {brand} {model}")
        print(f"  news(title-only, word-boundary): {len(titles_only)} -> {[i['n'] for i in titles_only]}")
        print(f"  news(title+url):                {len(hits)} -> {[i['n'] for i in hits]}")
        for i in titles_only:
            print(f"      #{i['n']} [{i['source']}] {i['title'][:90]}")
        print(f"  wiki rglob pages: {len(pages)}")
        for rel, size, nodes, hp in page_info:
            print(f"      {rel}  {size}B  nodes={nodes}  hp_refs={hp}")
        print(f"  generator: {gen}")

    print("\n" + "=" * 70)
    print("TREND SOURCES")
    print("=" * 70)
    tr = (BASE / "agent-meta/trend-report.md").read_text()
    print("pytrends main table (Top5):")
    for m in re.finditer(r"^\d+\.\s+\*\*(.+?)\*\*\s+—\s+score:\s*(\d+)", tr, re.M):
        print(f"   {m.group(1):<18} {m.group(2)}")
    print("All Keywords section:")
    sec = tr.split("## All Keywords", 1)[1].split("_Report generated", 1)[0] if "## All Keywords" in tr else ""
    for m in re.finditer(r"^-\s+(.+?):\s*(\d+)", sec, re.M):
        print(f"   {m.group(1):<18} {m.group(2)}")
    if "RSS v3 Real Velocity" in tr:
        rsec = tr.split("### 全部 16 個 keyword", 1)[1] if "### 全部 16 個 keyword" in tr else ""
        print("RSS v3 real (appendix):")
        for m in re.finditer(r"^-\s+(.+?):\s*(\d+)\s+\S+([\d.]+)x\s+src=(\d+)", rsec, re.M):
            print(f"   {m.group(1):<18} score={m.group(2):>3} vel={m.group(3):>5}x src={m.group(4)}")

    # wiki layer census
    series = list((BASE / "wiki/series").rglob("*.md"))
    gens = list((BASE / "wiki/generations").rglob("*.md"))
    with_nodes = 0
    stub = 0
    for f in series:
        t = f.read_text(errors="ignore")
        if count_nodes(t) > 0:
            with_nodes += 1
        else:
            stub += 1
    print("\n[WIKI CENSUS]")
    print(f"  wiki/series: {len(series)} files | with-nodes={with_nodes} | zero-node={stub}")
    print(f"  wiki/generations: {len(gens)} files")
    brand_dirs = sorted([p.name for p in (BASE / "wiki/series").iterdir() if p.is_dir()]) if (BASE / "wiki/series").exists() else []
    print(f"  brand folders in wiki/series ({len(brand_dirs)}): {brand_dirs}")

    # BRAND_SERIES mapping check for structurally invisible stories
    print("\n[STRUCTURAL VISIBILITY CHECK]")
    try:
        import topic_priority_v2 as tpv
        bs = getattr(tpv, "BRAND_SERIES", {})
        print(f"  BRAND_SERIES brands: {sorted(bs.keys())}")
        for brand, model in [("Ford", "GT41"), ("Aston Martin", "Vanquish"), ("McLaren", "McL 6GT"),
                             ("Mercedes", "G-Wagon"), ("Honda", "NSX"), ("Porsche", "911"),
                             ("Toyota", "Supra"), ("Nissan", "GT-R")]:
            models = bs.get(brand, [])
            hit = any(model.lower() in str(m).lower() for m in models)
            print(f"    {brand} {model:<12} -> {'IN candidate table' if hit else 'NOT in candidate table'}")
    except Exception as e:
        print(f"  could not import topic_priority_v2: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
