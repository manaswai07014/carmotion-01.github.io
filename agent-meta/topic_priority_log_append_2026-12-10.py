#!/usr/bin/env python3
"""Write the operator audit report for 2026-12-10 topic priority run.
Checks wiki/log.md for sibling write race BEFORE appending.
"""
import re, os, time
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = BASE / "wiki" / "log.md"

# --- pre-append race check ---
st = LOG.stat()
mtime_age_s = time.time() - st.st_mtime
print(f"log.md mtime={datetime.fromtimestamp(st.st_mtime):%Y-%m-%d %H:%M:%S} age={mtime_age_s/3600:.1f}h size={st.st_size}")
tail = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-6:]
print("last 6 lines:")
for l in tail:
    print("   ", l)

recent = [l for l in tail if "TOPIC-V2" in l]
sibling_race = mtime_age_s < 6 * 3600 and bool(recent)
print(f"\nsibling_race_detected={sibling_race}")

if not sibling_race:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M")
    line = (f"[{ts}] [TOPIC-V2-AUDIT] script exit=0 report=exports/topic-priority/priority-2026-12-10.md "
            f"deliver=origin | script_top8=Porsche911/718Cayman/Boxster/Panamera/Taycan+Ferrari458/488GTB/F40 "
            f"| defects=6 (trend_mixed_lastwrite, news_brandlevel, blueocean_hardcode, wiki_flatglob_false_neg, "
            f"recency_phantom_path, generator_unreachable) | corrected_top1=Porsche911 | "
            f"script_ready_pool=10/43 flat pages | prod_code_unmodified\n")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line)
    print("\nAPPENDED to wiki/log.md:")
    print("   ", line.strip())
else:
    print("\nSKIPPED log append — concurrent write race detected")
