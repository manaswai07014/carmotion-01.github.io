#!/usr/bin/env python3
"""Append RSS v3 probe block to agent-meta/trend-report.md (append-only, no overwrite).
Also appends a TREND-V3 audit line to wiki/log.md (append-only).
"""
import os
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
REPORT = BASE / "agent-meta" / "trend-report.md"
BLOCK = BASE / "agent-meta" / ".trend_append_block.md"
LOG = BASE / "wiki" / "log.md"


def append_text(path, text):
    before = path.stat().st_size if path.exists() else 0
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)
    after = path.stat().st_size
    return before, after


def main():
    block = BLOCK.read_text(encoding="utf-8")
    if not block.endswith("\n"):
        block += "\n"

    # idempotency guard: don't double-append
    existing = REPORT.read_text(encoding="utf-8")
    if "RSS v3 補跑（read-only probe" in existing:
        print("SKIP: block already present in report")
    else:
        b, a = append_text(REPORT, "\n" + block)
        print("REPORT APPEND: %d -> %d bytes (delta %d)" % (b, a, a - b))

    # log append
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    log_line = (
        f"[{now}] [TREND-V3] RSS v3 read-only probe (07:22 HKT) — pytrends main branch wrote "
        f"placeholder velocity=1.00x/src=0; RSS v3 real Top5 = Porsche 911 55 (2.00x, src38) / "
        f"hypercar 37 (1.55x, src46) / Tesla Model 3 33 (1.22x, src40) / Ferrari 28 (2.00x, src50) / "
        f"BMW M3 24 (1.01x, src36); spikes=0; trend-history.jsonl NOT modified (1566 lines unchanged); "
        f"read-only probe, no code/config/permission/cron change\n"
    )
    log_existing = LOG.read_text(encoding="utf-8")
    if "RSS v3 read-only probe (07:22 HKT)" in log_existing:
        print("SKIP: log line already present")
    else:
        b, a = append_text(LOG, log_line)
        print("LOG APPEND: %d -> %d bytes (delta %d)" % (b, a, a - b))

    print("REPORT_MTIME:", datetime.fromtimestamp(REPORT.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"))
    print("LOG_MTIME:", datetime.fromtimestamp(LOG.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"))
    print("HISTORY_LINES:", sum(1 for _ in open(BASE / "agent-meta" / "trend-history.jsonl", encoding="utf-8")))


if __name__ == "__main__":
    main()
