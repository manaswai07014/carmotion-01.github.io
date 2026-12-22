#!/usr/bin/env python3
"""Topic Priority V2 — generator reachability trace — 2026-12-11.

Read-only: monkeypatches Path.read_text to record WHICH wiki file
script_generator.read_series_page() actually reads for each candidate, plus
the parsed node/HP payload. No script generation, no log writes.
"""
import json, re, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg  # noqa: E402

CANDIDATES = [
    ("tesla", "Model S"),
    ("tesla", "Plaid"),
    ("tesla", "Model 3"),
    ("bmw", "M3"),
    ("porsche", "911"),
    ("aston martin", "DB11"),
    ("aston martin", "DB9"),
    ("aston martin", "DBS"),
    ("aston martin", "One-77"),
    ("aston martin", "Valkyrie"),
    ("aston martin", "Vantage"),
    ("bugatti", "Bolide"),
    ("bugatti", "Centodieci"),
    ("bugatti", "Chiron"),
    ("bugatti", "Divo"),
    ("bugatti", "Tourbillon"),
    ("bugatti", "Veyron"),
    ("mclaren", "720S"),
    ("mclaren", "570S"),
    ("mclaren", "600LT"),
    ("mercedes", "AMG GT"),
    ("ferrari", "458 Italia"),
    ("ferrari", "488 GTB"),
    ("lamborghini", "Huracan"),
    ("lamborghini", "Aventador"),
    ("lamborghini", "Gallardo"),
]

read_paths = []
orig_read_text = Path.read_text


def traced_read_text(self, *a, **kw):
    try:
        p = str(self)
    except Exception:
        p = ""
    if "/wiki/" in p:
        read_paths.append(p)
    return orig_read_text(self, *a, **kw)


Path.read_text = traced_read_text

out = []
for brand, model in CANDIDATES:
    read_paths.clear()
    try:
        res = sg.read_series_page(brand.lower(), model)
    except Exception as e:
        res = {"error": str(e)}
    wiki_reads = [p for p in read_paths if "/wiki/series/" in p]
    nodes = res.get("nodes") if isinstance(res, dict) else None
    node_list = nodes if isinstance(nodes, list) else []
    entry = {
        "candidate": f"{brand} {model}",
        "file_read": wiki_reads[0].split("car-evolution-project/")[-1] if wiki_reads else None,
        "production": res.get("production") if isinstance(res, dict) else None,
        "engine": res.get("engine") if isinstance(res, dict) else None,
        "hp_overview": res.get("hp") if isinstance(res, dict) else None,
        "node_count": len(node_list),
        "nodes_sample": [str(n)[:90] for n in node_list[:3]],
    }
    out.append(entry)
    print(f"{entry['candidate']:<26} file={entry['file_read']}")
    print(f"{'':<26} prod={entry['production']} eng={entry['engine']} hp={entry['hp_overview']} nodes={entry['node_count']}")
    if node_list:
        for n in node_list[:3]:
            print(f"{'':<28}node: {str(n)[:100]}")

Path.read_text = orig_read_text

(BASE / "agent-meta" / "topic_priority_gen_trace_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
