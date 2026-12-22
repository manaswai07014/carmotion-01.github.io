#!/usr/bin/env python3
"""Append the operator audit line to wiki/log.md.
True concurrent-write window = a sibling wrote within the last 5 minutes.
Scheduled cron jobs at earlier hours are NOT races (they ran sequentially).
Our own script's [TOPIC-V2] line at run time is expected content.
"""
import re, time
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = BASE / "wiki" / "log.md"
CONCURRENT_WINDOW_S = 300

st = LOG.stat()
age_s = time.time() - st.st_mtime
lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines()
tail = lines[-8:]
print(f"log.md mtime={datetime.fromtimestamp(st.st_mtime):%Y-%m-%d %H:%M:%S} age={age_s/60:.1f}min")
print("last 8 lines:")
for l in tail:
    print("   ", l[:120])

# A race = a log line whose timestamp is within CONCURRENT_WINDOW_S of now
# AND is not our own script's line nor our own audit line.
others = []
for l in tail:
    m = re.match(r"\[(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\]\s*\[([A-Z0-9\-]+)\]", l)
    if not m:
        continue
    ts, tag = m.groups()
    if tag in ("TOPIC-V2", "TOPIC-V2-AUDIT"):
        continue
    t = datetime.strptime(ts, "%Y-%m-%d %H:%M")
    delta = (datetime.now() - t).total_seconds()
    if 0 <= delta <= CONCURRENT_WINDOW_S:
        others.append((ts, tag, round(delta)))
print(f"\nconcurrent_siblings={others}")
race = bool(others)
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
    last = LOG.read_text(encoding="utf-8", errors="replace").splitlines()[-1]
    print("\nAPPENDED to wiki/log.md")
    print("   ", line.strip())
    print("VERIFY last line matches:", last == line.strip())
else:
    print("\nSKIPPED log append — genuine concurrent sibling write")
