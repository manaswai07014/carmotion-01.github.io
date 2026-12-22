#!/usr/bin/env python3
"""Probe: what would script_generator actually produce if it read the RIGHT wiki page?
Compares _parse_series_page() on the stub page vs the populated page for each candidate.
Read-only: no files written.
"""
import json
import re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
SRC = (BASE / "scripts" / "script_generator.py").read_text(encoding="utf-8")
ns = {"re": re, "Path": Path, "BASE": BASE}
for fname in ("_parse_series_page",):
    m = re.search(rf"^def {fname}\(.*?(?=^def |\Z)", SRC, re.M | re.S)
    exec(compile(m.group(0), fname, "exec"), ns)
m = re.search(r"^WIKI_SERIES\s*=.*$", SRC, re.M)
if m:
    exec(compile(m.group(0), "consts", "exec"), ns)

pages = [
    ("Ferrari 458 Italia", "wiki/series/ferrari/ferrari-458-italia.md", "Ferrari", "458 Italia"),
    ("Ferrari 458 (alt page)", "wiki/series/ferrari/ferrari-458.md", "Ferrari", "458"),
    ("Ferrari F40", "wiki/series/ferrari/ferrari-f40.md", "Ferrari", "F40"),
    ("Ferrari LaFerrari", "wiki/series/ferrari/ferrari-laferrari.md", "Ferrari", "LaFerrari"),
    ("Ferrari 812 Superfast", "wiki/series/ferrari/ferrari-812-superfast.md", "Ferrari", "812 Superfast"),
    ("Porsche 911", "wiki/series/porsche/911/911.md", "Porsche", "911"),
    ("Porsche Boxster", "wiki/series/porsche/boxster/boxster.md", "Porsche", "Boxster"),
    ("Porsche Panamera", "wiki/series/porsche/panamera/panamera.md", "Porsche", "Panamera"),
    ("Porsche Taycan", "wiki/series/porsche/taycan/taycan.md", "Porsche", "Taycan"),
    ("McLaren 720S", "wiki/series/mclaren/mclaren-720s.md", "McLaren", "720S"),
    ("Bugatti Chiron", "wiki/series/bugatti/bugatti-chiron.md", "Bugatti", "Chiron"),
    ("Bugatti Veyron", "wiki/series/bugatti/bugatti-veyron.md", "Bugatti", "Veyron"),
    ("Lamborghini Gallardo", "wiki/series/lamborghini/gallardo/gallardo.md", "Lamborghini", "Gallardo"),
    ("Lamborghini Murcielago", "wiki/series/lamborghini/murcilago/murcilago.md", "Lamborghini", "Murcielago"),
]

out = {}
for label, rel, brand, model in pages:
    p = BASE / rel
    if not p.exists():
        out[label] = {"exists": False}
        continue
    txt = p.read_text(encoding="utf-8")
    node_block = len(re.findall(r"^\s*\U0001F17F", txt, re.M))
    d = ns["_parse_series_page"](txt, brand, model)
    out[label] = {
        "path": rel,
        "bytes": p.stat().st_size,
        "graph_nodes_in_markdown": node_block,
        "parser_nodes": len(d.get("nodes") or []),
        "parser_production": d.get("production"),
        "parser_engine": d.get("engine"),
        "parser_hp": d.get("hp"),
        "parser_source": d.get("source_url"),
        "summary_table_rows": len(re.findall(r"^\|\s*\d+\s*\|", txt, re.M)),
        "hp_all_q": all("?" in str(n) for n in (d.get("nodes") or [])) if d.get("nodes") else None,
    }

print(json.dumps(out, ensure_ascii=False, indent=2))
