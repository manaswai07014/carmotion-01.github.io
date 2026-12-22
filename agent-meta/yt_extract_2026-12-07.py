#!/usr/bin/env python3
"""Extract YT totals from saved probe log + check for 429 signatures."""
import re
from pathlib import Path

LOG = Path("/home/hermes/.hermes/cache/terminal-output/out-1796612904-1680253-2b10.log")
txt = LOG.read_text(errors="ignore")

print("=== YT TOTALS (live probe) ===")
for m in re.finditer(r"^\s{2}(.+?)\s+->\s+\{'total':\s*(\d+)", txt, re.M):
    print(f"  {m.group(1):<24} {m.group(2)}")

print("\n=== 429 / ERROR signature check ===")
hits = re.findall(r"(quotaExceeded|429|403|Forbidden|RateLimit|Too Many)", txt)
print(f"  error signatures found: {len(hits)} {set(hits) if hits else ''}")

print("\n=== prior report YT values (last 5 report files) ===")
base = Path("/home/hermes/car-evolution-project/exports/topic-priority")
for p in sorted(base.glob("priority-*.md"))[-6:]:
    t = p.read_text(errors="ignore")
    vals = re.findall(r"###\s*\d*\s*[^\n]*?([A-Za-z][A-Za-z\- ]+?)\n\*\*Score.*?\*\*YT Search:\*\*\s*(\d+)\s*results", t)
    print(f"  {p.name}: {vals}")
