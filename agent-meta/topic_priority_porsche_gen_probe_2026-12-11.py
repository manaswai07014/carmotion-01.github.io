#!/usr/bin/env python3
"""Topic Priority V2 — Porsche 911 generation write-back files probe. Read-only."""
import re
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
G = BASE / "wiki" / "generations" / "porsche" / "911"

NODE_RE = re.compile(r"(?:Node\s+\d+\s*:|#\d+\s*:)", re.M)
for f in sorted(G.rglob("*.md")):
    txt = f.read_text(encoding="utf-8", errors="replace")
    print(f"### {f.relative_to(BASE)} ({f.stat().st_size} B, nodes={len(NODE_RE.findall(txt))})")
    print(txt[:700].strip())
    print("-" * 60)
