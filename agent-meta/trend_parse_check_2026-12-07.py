#!/usr/bin/env python3
"""Confirm what trend dict the production parser actually reads (2026-12-07)."""
import re
import sys
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
sys.path.insert(0, str(BASE / "scripts"))
import topic_priority_v2 as tpv

d = tpv.load_trend_report()
print("production load_trend_report() dict:")
for k, v in sorted(d.items(), key=lambda x: -x[1]):
    print(f"   {k:<18} {v}")

tr = (BASE / "agent-meta/trend-report.md").read_text()
print("\nraw lines the regex can match (bold + 'score:'):")
for i, line in enumerate(tr.splitlines(), 1):
    m = re.search(r'\*\*(.+?)\*\*.*?[\u2014\-]\s+score:\s*(\d+)', line)
    if m:
        print(f"   line {i:>3}: {m.group(1):<18} -> {m.group(2)}   | src: {line.strip()[:78]}")

print("\ntrue RSS v3 values (appendix, non-bold lines):")
sec = tr.split("### 全部 16 個 keyword", 1)[1].split("### 兩份數據對照", 1)[0]
for line in sec.splitlines():
    m = re.match(r"^-\s+(.+?):\s*(\d+)", line.strip())
    if m:
        print(f"   {m.group(1):<18} {m.group(2)}")
