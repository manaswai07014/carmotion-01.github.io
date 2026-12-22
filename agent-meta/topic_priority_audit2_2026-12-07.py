#!/usr/bin/env python3
"""Part 2: remaining candidates + brand_exists probe + generator script sanity check."""
import re
import subprocess
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))

print("=" * 70)
print("PART 2 — remaining candidates")
print("=" * 70)

# brand_exists probe for recommended --brand ingestions
try:
    import auto_wiki_ingestion as awi
    for b in ["Ferrari", "McLaren", "Lamborghini", "Porsche", "BMW", "Ford"]:
        try:
            print(f"  brand_exists({b}) = {awi.brand_exists(b)}  slug check: wiki/brands/{b.lower()}.md exists={ (BASE / 'wiki/brands' / (b.lower() + '.md')).exists() }  wiki/brands/{b.lower()}/ dir exists={ (BASE / 'wiki/brands' / b.lower()).is_dir() }")
        except Exception as e:
            print(f"  brand_exists({b}) ERROR {e}")
except Exception as e:
    print(f"  import auto_wiki_ingestion failed: {type(e).__name__}: {e}")

print("\n" + "=" * 70)
print("PART 3 — McLaren 720S generator output sanity (script-ready candidate)")
print("=" * 70)
try:
    import script_generator as sg
    res = sg.read_series_page("McLaren", "720S")
    print(f"  read_series_page -> {type(res)}")
    if isinstance(res, dict):
        for k, v in res.items():
            if k == "nodes":
                print(f"  nodes ({len(v)}):")
                for n in v:
                    print(f"     - {str(n)[:140]}")
            else:
                print(f"  {k}: {str(v)[:200]}")
except Exception as e:
    print(f"  ERROR {type(e).__name__}: {e}")

print("\n" + "=" * 70)
print("PART 4 — remaining candidate wiki/news audit")
print("=" * 70)
exec(open(BASE / "agent-meta/topic_priority_audit_2026-12-07.py").read().split("def main()")[0])
items = load_brief_items()
live, early = competitor_live()
for brand, model in [("Toyota", "Supra"), ("Mazda", "RX-7"), ("Aston Martin", "Vanquish"),
                     ("McLaren", "McL 6GT"), ("Mercedes", "G-Wagon"), ("Honda", "NSX"),
                     ("Nissan", "GT-R R35"), ("Bugatti", "Divo"), ("Bugatti", "Veyron"),
                     ("Bugatti", "Chiron"), ("Tesla", "Model S"), ("Tesla", "Roadster"),
                     ("Lamborghini", "Gallardo"), ("Porsche", "Boxster"), ("Porsche", "Panamera"),
                     ("Porsche", "Taycan")]:
    t_only = [i for i in items if word_boundary_hit(brand, model, i["title"])]
    t_url = [i for i in items if word_boundary_hit(brand, model, i["title"] + " " + i.get("url", ""))]
    pages = wiki_find(brand, model)
    info = []
    for p in pages:
        t = p.read_text(errors="ignore")
        info.append(f"{p.relative_to(BASE)}({len(t)}B,nodes={count_nodes(t)},hp={hp_count(t)})")
    try:
        import script_generator as sg
        r = sg.read_series_page(brand, model)
        gen = "NO_PAGE" if r is None else f"reachable nodes={len(r.get('nodes', []))}"
    except Exception as e:
        gen = f"ERR {e}"
    print(f"  {brand} {model:<12} newsT={len(t_only)}{[i['n'] for i in t_only]} newsTU={len(t_url)}{[i['n'] for i in t_url]} | wiki={info} | gen={gen}")
    for i in t_only:
        print(f"        #{i['n']} [{i['source']}] {i['title'][:100]}")

print("\n" + "=" * 70)
print("PART 5 — model-level news for the script's Top 8 (brands: Ferrari/McLaren)")
print("=" * 70)
for brand, model in [("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
                     ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
                     ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT")]:
    brand_hits = [i for i in items if brand.lower() in i["title"].lower()]
    model_hits = [i for i in items if word_boundary_hit(brand, model, i["title"])]
    print(f"  {brand} {model:<14} brand-level hits={len(brand_hits)}{[i['n'] for i in brand_hits]} | model-level={len(model_hits)}{[i['n'] for i in model_hits]}")
    for i in brand_hits:
        print(f"        #{i['n']} [{i['source']}] {i['title'][:95]}")

print("\n" + "=" * 70)
print("PART 6 — competitor cache theme scan (viral theme, top 40 titles)")
print("=" * 70)
import json
d = json.loads((BASE / "agent-meta/competitor-cache.json").read_text())
allv = []
for chan, block in d.items():
    if isinstance(block, dict):
        for v in block.get("videos", []) or []:
            allv.append((v.get("viewCount") or 0, chan, v.get("title") or ""))
allv.sort(reverse=True)
for views, chan, title in allv[:20]:
    print(f"  {int(views):>10} views  [{chan}] {title[:90]}")
