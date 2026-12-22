#!/usr/bin/env python3
"""Read-only probe: script_generator.read_series_page() behaviour for today's candidates.
Bypasses module-level import side effects by loading the module source and exec'ing
only the needed functions in an isolated namespace.
"""
import json
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
SRC = (BASE / "scripts" / "script_generator.py").read_text(encoding="utf-8")

# Extract the functions we need without running module-level code.
ns = {"re": re, "Path": Path}
for fname in ("read_series_page", "_parse_series_page"):
    m = re.search(rf"^def {fname}\(.*?(?=^def |\Z)", SRC, re.M | re.S)
    if not m:
        ns[fname] = None
        continue
    code = m.group(0)
    # _parse_series_page references WIKI constants? check
    exec(compile(code, fname, "exec"), ns)

# Constants used by read_series_page
ns["BASE"] = BASE
m = re.search(r"^WIKI_SERIES\s*=.*$", SRC, re.M)
if m:
    exec(compile(m.group(0), "consts", "exec"), ns)
else:
    ns["WIKI_SERIES"] = BASE / "wiki" / "series"

pairs = [
    ("Ferrari", "458 Italia"), ("Ferrari", "488 GTB"), ("Ferrari", "F40"),
    ("Ferrari", "LaFerrari"), ("Ferrari", "812 Superfast"),
    ("Lamborghini", "Huracan"), ("Lamborghini", "Aventador"),
    ("Lamborghini", "Gallardo"), ("Lamborghini", "Murcielago"),
    ("Porsche", "911"), ("Porsche", "718 Cayman"), ("Porsche", "Boxster"),
    ("Mercedes", "AMG GT"), ("Mercedes", "C63 AMG"), ("Mercedes", "SLS AMG"),
    ("Toyota", "Supra"), ("Toyota", "GR Supra"),
    ("McLaren", "720S"), ("McLaren", "570S"), ("McLaren", "600LT"),
    ("Bugatti", "Chiron"), ("BMW", "M3"), ("Audi", "TT"),
]

out = {}
for brand, model in pairs:
    key = f"{brand} {model}"
    try:
        r = ns["read_series_page"](brand, model)
        if r is None:
            out[key] = {"matched": None}
        else:
            nodes = r.get("nodes") or []
            out[key] = {
                "matched": True,
                "production": r.get("production"),
                "engine": r.get("engine"),
                "hp": r.get("hp"),
                "layout": r.get("layout"),
                "source_url": r.get("source_url"),
                "node_count": len(nodes),
                "nodes_hp_unknown": sum(1 for n in nodes if "?" in str(n)),
                "nodes_sample": [str(n) for n in nodes[:3]],
            }
    except Exception as e:
        out[key] = {"error": f"{type(e).__name__}: {e}"}

print(json.dumps(out, ensure_ascii=False, indent=2))
