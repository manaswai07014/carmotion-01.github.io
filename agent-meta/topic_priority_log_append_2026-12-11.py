#!/usr/bin/env python3
"""Append the 2026-12-11 Topic Priority V2 audit line to wiki/log.md.

Append-only. Dual-confirms no sibling write race right before writing:
 (a) file mtime older than 5 minutes
 (b) last line is the expected [TOPIC-V2] line produced by the script at 11:02
If either check fails, it does NOT write and reports the race.
"""
import re
import sys
from datetime import datetime
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
LOG = BASE / "wiki" / "log.md"

EXPECTED_TAIL = "[TOPIC-V2] Topic priority V2 report generated"

line = (
    "[2026-12-11 11:02] [TOPIC-V2-AUDIT] read-only operator audit | "
    "script report = exports/topic-priority/priority-2026-12-11.md (5639B, mtime 11:02:24, exit 0) | "
    "script raw Top8 = Ferrari 458 Italia/488 GTB/F40/LaFerrari/812 Superfast + Lamborghini Huracan/Aventador/Gallardo (all 62.4, trend 64 = pytrends brand-level) | "
    "6 known defects re-measured: (1) trend brand-level -> same 64 propagates to all 5 Ferrari + 5 Lamborghini; "
    "(2) news brand-level -> all 8 claim 0 model hits but brand-only; "
    "(3) blue-ocean stale hardcode (ferrari/lambda=4 hardcode vs LIVE 6/6; bmw 18 vs LIVE 29; mercedes 16 vs LIVE 34); "
    "(4) wiki flat-glob false-negative = Lamborghini Gallardo (wiki/series/lamborghini/gallardo/gallardo.md 401B exists, script said No Wiki); "
    "(5) recency penalty dead (exports/competitor/latest-report.md missing); "
    "(6) generator unreachable: 20/26 probes NO PAGE, Ferrari 488 GTB -> reads ferrari-308-gtb.md (1973-1994 / 3.0L turbo = wrong car), "
    "Ferrari 458 Italia -> 506B 0-node stub (but 'Ferrari 458' model token -> ferrari-458.md = 3 nodes, HP 570/605); "
    "McLaren 720S = only 5-node page, all HP '?' | "
    "RSS v3 read-only probe (history NOT written): Mercedes AMG 47 (vel 1.76x, 54 src) > BMW M3 29 (1.47x, 31) > hypercar 27 > Tesla Model 3 23 (0.67x) > Porsche 911 22 (0.44x) = Nissan GT-R 22 > Toyota Supra 20; "
    "Ferrari/Lamborghini/JDM = 0 (pytrends 64 = placeholder branch, not real 24h RSS signal) | "
    "corrected Top8 (RSS-v3 model-keyword trend + strict model-level news + LIVE/cache gaps + rglob wiki + scoped recency): "
    "Tesla Model S 47.0 / Tesla Plaid 47.0 / Tesla Model 3 45.8 / BMW M3 45.2 / Porsche 911 42.5 / Aston Martin DB11 40.0 / Aston Martin DB9 40.0 / Aston Martin DBS 40.0 | "
    "YouTube API 10/10 HTTP 200, 0x429 | "
    "wiki layer = 139 series files / 25 with nodes / 114 stubs (82.0%); 10/43 flat files generator-reachable WITH nodes; wiki/generations = 72 files, 19 nodes, brand folders for tesla/aston-martin/bmw/mercedes/ferrari/lamborghini/bugatti/mclaren ALL MISSING | "
    "brand_exists=True for Ferrari/Lamborghini/BMW/Mercedes/Tesla/Aston Martin/Bugatti/McLaren/Porsche -> the report's '--brand X' Wiki Gaps recommendation is a guaranteed no-op (permanent idle trap); Dodge/Koenigsegg/Range Rover/KTM = False | "
    "structurally invisible today: Mercedes-AMG C53 (2/20 headlines + RSS v3 #1 47, no Wikipedia page, no BRAND_SERIES entry, no wiki); "
    "Rivian R2 (4/20 headlines incl. purpose-built driverless D2, no BRAND_SERIES entry, no wiki); "
    "Lucid Gravity/Cosmos (2/20); Dodge Challenger TRX + Neon SRT-4 (2/20, brand_exists=False so ingest WOULD work); "
    "Mazda CX-50 / Shelby Super Snake / Kia Seltos / Subaru Outback / Rolls-Royce Spectre (1 each) | "
    "military/utility theme: competitor cache 905 shorts, 73 military + 67 truck titles, viewCount all 0 (counts only, no view data); "
    "wiki/series coverage MISSING for scania/volvo/iveco/gmc/hummer/jeep/land-rover/ford/dodge/range-rover/volkswagen = 0 pages | "
    "read-only: no code/config/permission/cron/service/credential change | deliver=origin (Context B, no manual Telegram send)\n"
)

# (a) mtime check
mtime = datetime.fromtimestamp(LOG.stat().st_mtime)
age_s = (datetime.now() - mtime).total_seconds()
tail = LOG.read_text(encoding="utf-8").rstrip("\n").split("\n")[-1]
print(f"log mtime={mtime}  age={age_s:.0f}s")
print(f"last line: {tail[-120:]}")

if age_s < 300:
    print("RACE: log.md modified in the last 5 minutes -> skip append")
    sys.exit(2)
if EXPECTED_TAIL not in tail:
    print("RACE: last line is not the expected [TOPIC-V2] line -> skip append")
    sys.exit(3)

with LOG.open("a", encoding="utf-8") as f:
    f.write(line)
print("APPEND OK")
print("verify last line:", LOG.read_text(encoding="utf-8").rstrip("\n").split("\n")[-1][:160])
