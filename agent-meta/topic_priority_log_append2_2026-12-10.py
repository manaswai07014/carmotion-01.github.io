#!/usr/bin/env python3
"""Append the operator audit line to wiki/log.md.
Race rule refined: the run's OWN script [TOPIC-V2] line is expected content,
not a sibling race. Only a DIFFERENT cron operation written by a sibling
within the last 6h triggers a skip.
"""
import re, time
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = BASE / "wiki" / "log.md"

st = LOG.stat()
age_s = time.time() - st.st_mtime
lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
tail = lines[-8:]
print(f"log.md mtime={datetime.fromtimestamp(st.st_mtime):%Y-%m-%d %H:%M:%S} age={age_s/60:.1f}min")
print("last 8 lines:")
for l in tail:
    print("   ", l[:150])

# Our own script writes exactly one [TOPIC-V2] line at run time (11:03).
# Any OTHER [TOPIC-V2]-style operation by a sibling (different tag) in last 6h = race.
other_ops = []
for l in tail:
    m = re.match(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\]\s*\[([A-Z0-9\-]+)\]", l)
    if not m:
        continue
    ts, tag = m.groups()
    if tag == "TOPIC-V2":          # our own script's line -> expected
        continue
    if tag in ("TOPIC-V2-AUDIT",):  # our own audit line from a prior run
        continue
    t = datetime.strptime(ts, "%Y-%m-%d %H:%M")
    if (time.time() - t.timestamp()) < 6 * 3600:
        other_ops.append((ts, tag))

print(f"\nother_recent_ops={other_ops}")
race = bool(other_ops)
print(f"sibling_race={race}")

if not race:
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
    # verify read-back
    last = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-1]
    print("VERIFY last line:", last[:160])
    print("VERIFY match:", last == line.strip())
else:
    print("\nSKIPPED log append — genuine sibling write race")
