#!/usr/bin/env python3
"""Topic Priority V2 — wiki/generations brand breakdown. Read-only."""
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
G = BASE / "wiki" / "generations"
print("wiki/generations brand folders:")
for d in sorted(p for p in G.iterdir() if p.is_dir()):
    print(f"  {d.name}/ ({len(list(d.rglob('*.md')))} md)")
print("\nroot-level .md files:")
for f in sorted(p for p in G.iterdir() if p.is_file()):
    print(f"  {f.name}")
