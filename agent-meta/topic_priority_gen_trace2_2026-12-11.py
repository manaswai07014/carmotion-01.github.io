#!/usr/bin/env python3
"""Topic Priority V2 — extra generator trace for Ferrari 458 (model token variants).

Read-only: only calls script_generator.read_series_page() (no script generation,
no --save, no wiki/log.md write) and records which file is read + parsed nodes.
"""
import json, sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import script_generator as sg  # noqa: E402

read_paths = []
orig_read_text = Path.read_text


def traced(self, *a, **kw):
    p = str(self)
    if "/wiki/" in p:
        read_paths.append(p)
    return orig_read_text(self, *a, **kw)


Path.read_text = traced
out = []
for brand, model in [("ferrari", "458"), ("ferrari", "458 Italia"), ("ferrari", "488 GTB"),
                     ("tesla", "Model S"), ("porsche", "911")]:
    read_paths.clear()
    res = sg.read_series_page(brand, model)
    wiki_reads = [p for p in read_paths if "/wiki/series/" in p]
    nodes = res.get("nodes") if isinstance(res, dict) else None
    node_list = nodes if isinstance(nodes, list) else []
    entry = {"candidate": f"{brand} {model}",
             "file_read": wiki_reads[0].split("car-evolution-project/")[-1] if wiki_reads else None,
             "production": res.get("production") if isinstance(res, dict) else None,
             "engine": res.get("engine") if isinstance(res, dict) else None,
             "node_count": len(node_list),
             "nodes_sample": [str(n)[:100] for n in node_list[:3]]}
    out.append(entry)
    print(f"{entry['candidate']:<20} file={entry['file_read']}")
    print(f"{'':<20} prod={entry['production']} eng={entry['engine']} nodes={entry['node_count']}")
    for n in node_list[:3]:
        print(f"{'':<22}node: {str(n)[:110]}")
Path.read_text = orig_read_text

(BASE / "agent-meta" / "topic_priority_gen_trace2_2026-12-11.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
