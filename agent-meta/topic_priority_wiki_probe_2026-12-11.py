#!/usr/bin/env python3
"""Topic Priority V2 — wiki false-negative verification for the SCRIPT's raw Top 8 — 2026-12-11.

Read-only: rglob census of wiki/series + wiki/generations for each candidate the
production report flagged, plus content snippet checks for the pages that exist.
"""
import json, re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
WIKI = BASE / "wiki" / "series"
GEN = BASE / "wiki" / "generations"

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:)", re.M)
NODE_EMOJI_RE = re.compile(re.escape("\U0001F17F\uFE0F"))

RAW_TOP8 = [
    ("Ferrari", "458 Italia"),
    ("Ferrari", "488 GTB"),
    ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"),
    ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"),
    ("Lamborghini", "Aventador"),
    ("Lamborghini", "Gallardo"),
]
EXTRA = [("Aston Martin", "DB11"), ("Aston Martin", "DBS"), ("Aston Martin", "Vantage"),
         ("Bugatti", "Chiron"), ("Tesla", "Model S"), ("Tesla", "Model 3"),
         ("Mercedes", "AMG GT"), ("BMW", "M3"), ("Porsche", "911")]


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def node_count(txt):
    return max(len(NODE_RE.findall(txt)), len(NODE_EMOJI_RE.findall(txt)))


def probe(brand, model):
    slug = slugify(brand)
    bdir = WIKI / slug
    res = {"brand": brand, "model": model, "slug": slug, "brand_dir_exists": bdir.exists(),
           "pages": [], "generations": []}
    if bdir.exists():
        toks = [t for t in re.sub(r"[^a-z0-9]+", " ", model.lower()).split() if len(t) > 1]
        for f in sorted(bdir.rglob("*.md")):
            st = re.sub(r"[^a-z0-9]+", " ", (f.stem + " " + str(f.parent.relative_to(bdir))).lower())
            if toks and all(t in st.split() for t in toks):
                txt = f.read_text(encoding="utf-8", errors="replace")
                prod = re.search(r"\*\*Production\*\*:\s*([^\n]+)", txt)
                eng = re.search(r"\*\*Engine\*\*:\s*([^\n]+)", txt)
                res["pages"].append({
                    "path": str(f.relative_to(BASE)), "bytes": f.stat().st_size,
                    "nodes": node_count(txt),
                    "generator_flat": f.parent.parent == WIKI,
                    "production": prod.group(1).strip() if prod else None,
                    "engine": eng.group(1).strip() if eng else None,
                })
    gdir = GEN / slug
    if gdir.exists():
        res["generations"] = [str(f.relative_to(BASE)) for f in sorted(gdir.rglob("*.md"))]
    return res


out = []
for brand, model in RAW_TOP8 + EXTRA:
    r = probe(brand, model)
    out.append(r)
    print(f"### {brand} {model}  (slug={r['slug']}, brand_dir={r['brand_dir_exists']})")
    if not r["pages"]:
        print("    series pages: NONE")
    for p in r["pages"]:
        print(f"    series: {p['path']} bytes={p['bytes']} nodes={p['nodes']} flat={p['generator_flat']}")
        print(f"            prod={p['production']!r} eng={p['engine']!r}")
    print(f"    generations: {len(r['generations'])}"
          + (f" -> {r['generations'][:6]}" if r["generations"] else ""))

(BASE / "agent-meta" / "topic_priority_wiki_probe_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
