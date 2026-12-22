#!/usr/bin/env python3
"""Exact day-age calculations for 2026-12-05 ingestion report (read-only)."""
import datetime
from pathlib import Path

BASE = Path('/home/hermes/car-evolution-project')
now = datetime.datetime.now()


def age(dt):
    return (now - dt).total_seconds() / 86400.0


print("now =", now.strftime('%Y-%m-%d %H:%M'))
print("last completion 2026-06-16 10:01 -> %.1f days" % age(datetime.datetime(2026, 6, 16, 10, 1)))
print("oldest brand ferrari 2026-05-04 -> %.1f days" % age(datetime.datetime(2026, 5, 4)))
print("newest brand porsche 2026-06-16 -> %.1f days" % age(datetime.datetime(2026, 6, 16)))
print("wiki/index.md 2026-10-23 12:06 -> %.1f days" % age(datetime.datetime(2026, 10, 23, 12, 6)))
print("triples/hot-cache 2026-06-16 21:26 -> %.1f days" % age(datetime.datetime(2026, 6, 16, 21, 26)))
print("queue.jsonl 2026-07-22 07:21 -> %.1f days" % age(datetime.datetime(2026, 7, 22, 7, 21)))
print("cars.db 2026-07-24 15:46 -> %.1f days" % age(datetime.datetime(2026, 7, 24, 15, 46)))
print("gen newest i-pace 2026-10-23 -> %.1f days" % age(datetime.datetime(2026, 10, 23)))
print("gen oldest mclaren-p1-p12 2026-05-07 -> %.1f days" % age(datetime.datetime(2026, 5, 7)))
print()
print("=== nested generation pages not scanned by lint.py (glob vs rglob) ===")
gdir = BASE / 'wiki' / 'generations'
top = list(gdir.glob('*.md'))
allf = list(gdir.rglob('*.md'))
print("top-level (lint.py scans):", len(top))
print("rglob total:", len(allf))
print("nested NOT scanned:", len(allf) - len(top))
print()
print("=== newest backups ===")
bdir = BASE / 'data' / 'backups'
bs = sorted(bdir.glob('*'), key=lambda p: p.stat().st_mtime, reverse=True)[:4]
for p in bs:
    print("  %s  %.1fKB  %.1f days old" % (p.name, p.stat().st_size / 1024.0,
                                            age(datetime.datetime.fromtimestamp(p.stat().st_mtime))))
print("total backups:", len(list(bdir.glob('*'))))
