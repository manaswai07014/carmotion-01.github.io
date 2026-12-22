#!/usr/bin/env python3
"""Read-only audit for topic_priority_v2 Top 8 (2026-12-01).
Does NOT modify production code. Recomputes:
  1. model-level word-boundary news hits (with shared-code-token exclusion)
  2. live blue-ocean counts from competitor report markdown table
  3. wiki readiness via rglob + node count (regex 'Node\\s+\\d+:')
  4. script_generator.read_series_page() reachable page
"""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

NODE_RE = re.compile(r"Node\s+\d+\s*:", re.IGNORECASE)


def load_brief_items():
    """Return list of (idx, title, url)."""
    txt = (BASE / "agent-meta/daily-brief.md").read_text(encoding="utf-8")
    items = []
    cur_idx = None
    cur_title = None
    for line in txt.splitlines():
        m = re.match(r"^\*\*(\d+)\.\s+\[(?P<src>[^\]]+)\]\s*(?P<title>.+?)\*\*\s*$", line)
        if m:
            if cur_idx is not None:
                items.append((cur_idx, cur_title, cur_url))
            cur_idx = int(m.group(1))
            cur_title = m.group("title").strip()
            cur_url = ""
            continue
        if cur_idx is not None and line.startswith("\U0001F517"):
            cur_url = line.strip()
            items.append((cur_idx, cur_title, cur_url))
            cur_idx = None
            cur_title = None
    if cur_idx is not None:
        items.append((cur_idx, cur_title, cur_url))
    return items


def load_live_blue_ocean():
    """Parse the live competitor report markdown brand table."""
    p = BASE / "agent-meta/competitor-analysis-phase2-enhanced.md"
    if not p.exists():
        return {}, None
    txt = p.read_text(encoding="utf-8")
    out = {}
    for line in txt.splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 4:
            continue
        brand = cells[0]
        if brand.lower() in ("brand", "----", "-----"):
            continue
        try:
            k = int(cells[1])
            m = int(cells[2])
        except ValueError:
            continue
        out[brand.lower()] = {"kizzombie": k, "motomorfosis": m, "total": k + m}
    return out, p


def load_trend_rss():
    """Parse RSS v3 full ranking from trend-report.md."""
    p = BASE / "agent-meta/trend-report.md"
    txt = p.read_text(encoding="utf-8")
    out = {}
    for line in txt.splitlines():
        m = re.match(r"^-\s+(?P<kw>[^:]+):\s+(?P<score>\d+)\s+(?P<arrow>[^\s]+)\s+(?P<vel>[\d.]+)x\s+src=(?P<src>\d+)", line.strip())
        if m:
            out[m.group("kw").strip()] = {
                "score": int(m.group("score")),
                "vel": m.group("vel"),
                "src": int(m.group("src")),
            }
    return out


def word_boundary_hit(needle, text):
    pat = r"(?<![a-z0-9])" + re.escape(needle.lower()) + r"(?![a-z0-9])"
    return re.search(pat, text.lower()) is not None


# model -> (brand, distinctive tokens, shared tokens to exclude)
CANDIDATES = {
    "Porsche 911": ("porsche", ["911"], []),
    "Porsche 718 Cayman": ("porsche", ["cayman"], ["718"]),
    "Porsche Boxster": ("porsche", ["boxster"], ["718"]),
    "Porsche Panamera": ("porsche", ["panamera"], []),
    "Porsche Taycan": ("porsche", ["taycan"], []),
    "Tesla Roadster": ("tesla", ["roadster"], []),
    "Tesla Model S": ("tesla", ["model s", "model-s"], []),
    "BMW M3": ("bmw", ["m3"], []),
    # extras for corrected ranking
    "McLaren 720S": ("mclaren", ["720s"], []),
    "McLaren 570S": ("mclaren", ["570s"], []),
    "McLaren 600LT": ("mclaren", ["600lt"], []),
    "McLaren P1": ("mclaren", ["p1"], []),
    "Bugatti Chiron": ("bugatti", ["chiron"], []),
    "Bugatti Veyron": ("bugatti", ["veyron"], []),
    "Bugatti Divo": ("bugatti", ["divo"], []),
    "Ferrari 458 Italia": ("ferrari", ["458"], []),
    "Ferrari 488 GTB": ("ferrari", ["488"], ["gtb"]),
    "Ferrari F40": ("ferrari", ["f40"], []),
    "Ferrari LaFerrari": ("ferrari", ["laferrari"], []),
    "Ferrari 812 Superfast": ("ferrari", ["812"], []),
    "Lamborghini Huracan": ("lamborghini", ["huracan"], []),
    "Lamborghini Aventador": ("lamborghini", ["aventador"], []),
    "Mercedes AMG GT": ("mercedes", ["amg gt"], []),
    "Honda NSX": ("honda", ["nsx"], []),
    "Nissan GT-R R35": ("nissan", ["gt-r", "gtr"], []),
    "Toyota Supra": ("toyota", ["supra"], []),
    "Tesla Model 3": ("tesla", ["model 3", "model-3"], []),
    "Ford GT41": ("ford", ["gt41"], []),
}


def news_recount(items, model):
    brand, toks, shared = CANDIDATES[model]
    hits = []
    brand_only = []
    for idx, title, url in items:
        t = (title or "").lower()
        u = (url or "").lower()
        blob = t + " " + u
        # distinctive model token
        tok_hit = any(word_boundary_hit(tok, blob) for tok in toks)
        # shared code token (e.g. 718 for cayman) -> NOT a model hit
        shared_hit = any(word_boundary_hit(s, blob) for s in shared)
        brand_hit = word_boundary_hit(brand, blob)
        if tok_hit:
            hits.append((idx, title, url))
        elif brand_hit and not shared_hit:
            brand_only.append((idx, title))
    return hits, brand_only


def wiki_probe(model):
    brand = model.split()[0].lower()
    root = BASE / "wiki" / "series"
    hits = []
    for p in root.rglob("*.md"):
        stem = p.stem.lower()
        rel = str(p.relative_to(root)).lower()
        mdl = model.lower()
        # match brand in path AND model token in filename or path
        if brand not in rel:
            continue
        tokens = [t for t in re.split(r"[^a-z0-9]+", mdl) if t not in ("porsche", "ferrari", "tesla", "bmw", "mclaren", "bugatti", "lamborghini", "mercedes", "honda", "nissan", "toyota", "ford", "amg", "gt", "r35", "model", "s", "roadster", "italia")]
        if all(t in rel for t in tokens):
            hits.append(p)
    return hits


def node_info(p):
    try:
        txt = p.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return 0, 0, 0
    nodes = len(NODE_RE.findall(txt))
    q = txt.count("?")
    return nodes, len(txt), q


def main():
    items = load_brief_items()
    print(f"[brief] parsed items: {len(items)}")
    blue, blue_path = load_live_blue_ocean()
    print(f"[blue ocean] live rows parsed: {len(blue)} from {blue_path.name if blue_path else 'MISSING'}")
    print(f"[blue ocean] live = {blue}")
    trend = load_trend_rss()
    print(f"[trend] RSS v3 keywords parsed: {len(trend)}")
    print()

    print("=" * 100)
    print("MODEL-LEVEL NEWS RECOUNT (word-boundary, distinctive tokens only)")
    print("=" * 100)
    for model in CANDIDATES:
        hits, brand_only = news_recount(items, model)
        tag = "MODEL-HIT" if hits else ("BRAND-ONLY" if brand_only else "none")
        print(f"\n{model:26s} [{tag}] model_hits={len(hits)} brand_only={len(brand_only)}")
        for idx, title, url in hits:
            print(f"    #{idx}: {title[:95]}")
            print(f"         {url[:110]}")
        if brand_only and not hits:
            for idx, title in brand_only:
                print(f"    brand-only #{idx}: {title[:90]}")
    print()

    print("=" * 100)
    print("WIKI READINESS (rglob) + NODE COUNT + GENERATOR PROBE")
    print("=" * 100)
    try:
        import script_generator as sg
        have_gen = True
    except Exception as e:
        have_gen = False
        print(f"[generator] import failed: {e}")
    for model in CANDIDATES:
        pages = wiki_probe(model)
        print(f"\n{model}")
        if not pages:
            print("    WIKI: NONE (true gap)")
            continue
        for p in pages:
            n, size, q = node_info(p)
            rel = p.relative_to(BASE)
            print(f"    WIKI: {rel} ({size} B, {n} nodes, '?' count={q})")
        if have_gen:
            try:
                res = sg.read_series_page(model)
                if res is None:
                    print("    GENERATOR: NO PAGE (cannot reach)")
                else:
                    # res may be tuple
                    if isinstance(res, tuple):
                        body = res[0] if res else ""
                        src = res[1] if len(res) > 1 else "?"
                    else:
                        body = str(res)
                        src = "?"
                    nn = len(NODE_RE.findall(body))
                    print(f"    GENERATOR: reached, source={src}, nodes_in_body={nn}")
            except Exception as e:
                print(f"    GENERATOR: ERROR {type(e).__name__}: {e}")
    print()

    print("=" * 100)
    print("TREND RSS v3 (real velocity) — top 10")
    print("=" * 100)
    for kw, v in sorted(trend.items(), key=lambda kv: -kv[1]["score"])[:10]:
        print(f"    {kw:18s} score={v['score']:3d} vel={v['vel']}x src={v['src']}")


if __name__ == "__main__":
    main()
