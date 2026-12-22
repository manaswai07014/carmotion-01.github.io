#!/usr/bin/env python3
"""Append the 2026-12-15 operator audit line to wiki/log.md (append-only).

Pre-write race check: mtime + last line are verified to be the expected
pre-run state (the script's own [TOPIC-V2] line at 11:02). If not, we skip.
"""
from pathlib import Path
from datetime import datetime
import os

LOG = Path('/home/hermes/car-evolution-project/wiki/log.md')
now = datetime.now()
mtime = datetime.fromtimestamp(os.path.getmtime(LOG))
lines = LOG.read_text(encoding='utf-8').splitlines()
last = lines[-1] if lines else ''

expected_last_contains = '[TOPIC-V2] Topic priority V2 report generated'
age_min = (now - mtime).total_seconds() / 60

print('log mtime:', mtime.strftime('%Y-%m-%d %H:%M:%S'), f'({age_min:.1f} min ago)')
print('last line:', last[:120])

if expected_last_contains not in last:
    print('SKIP — last line is not the expected pre-run state (concurrent write race)')
    raise SystemExit(0)

if age_min < 1.0:
    print('SKIP — log modified within the last minute (sibling write in progress)')
    raise SystemExit(0)

entry = (
    f"[{now.strftime('%Y-%m-%d %H:%M')}] [TOPIC-V2-AUDIT] Topic Priority V2 read-only audit — 11th consecutive run with production ranking defects "
    f"(production code NOT modified) | script exit=0, report=exports/topic-priority/priority-2026-12-15.md (5794B, mtime 11:02:06) + latest-report.md (mtime 11:02:07), "
    f"pre-run baseline latest-report.md=2026-12-14 11:01:54 -> fresh write confirmed | deliver=origin (Context B, no manual Telegram send) | "
    f"RAW script Top8 = Ferrari 458 Italia/488 GTB/F40/LaFerrari/812 Superfast (67.3) + Lamborghini Huracan/Aventador/Gallardo (59.9) | "
    f"DEFECT1 trend branch = pytrends (vel 1.00x/src=0 placeholders); read-only RSS v3 probe (history NOT written) = BMW M3 67 (vel 2.00x, 46 src) > Nissan GT-R 39 > Tesla Model 3 35 > Porsche 911 27 > Ferrari 20 (0.52x) > Lamborghini 20 (0.35x) | "
    f"DEFECT2 news is brand-level: Ferrari +7 came from ONE brand-only article (brief #13 'Ex-Ferrari Exec Enrico Galliera Takes Over Maserati'), model-level Ferrari hits = 0; strict model-level hits today = BMW M3 1 + Mazda 6 (false positive on 'Mazda 6e') | "
    f"DEFECT3 blue ocean = 2026-04-29 hardcode (ferrari/porsche/lamborghini 4, bmw 18, mercedes 16, toyota 20) vs LIVE table (ferrari 6, porsche 6, lamborghini 6, bmw 29, mercedes 34, toyota 48, honda 30, nissan 25, mclaren 1, aston martin 1, bugatti 2) | "
    f"DEFECT4 wiki gate flat-glob 32 vs rglob 139; Lamborghini Gallardo = FALSE NEGATIVE (gallardo/gallardo.md exists 401B 0-node); true gaps = Ferrari 488 GTB, Lamborghini Huracan/Aventador/Murcielago (folder misspelled murcilago), BMW M3 | "
    f"DEFECT5 recency penalty dead (exports/competitor/latest-report.md does not exist; real path agent-meta/competitor-analysis-phase2-enhanced.md); scoped Early Warning = Pontiac/Ford/Motorcycle/Bicycle -> only Ford penalised | "
    f"DEFECT6 generator pool-wide script-ready = exactly 2 (McLaren 720S 5 nodes but ALL HP '?'; KTM X-Bow 11 nodes with HP); Aston Martin DBS reachable ONLY via slug 'aston-martin' (3 nodes, HP '?', prod 2007-2015 wrong vs Wikipedia 1967-1972, node3 mislabeled 'B4 GT') | "
    f"NEW: YT API daily quota exhausted by the script's own run — 128 audit probes -> 47x HTTP 429; YT totals recovered from prior reports / assumed saturated (>=1250 = 25pt cap) | "
    f"NEW: wiki/generations 72 .md but only 3 with nodes (all McLaren P1); brand folders only 7 (chevrolet/honda/mazda/mercedes-amg/nissan/porsche/subaru) -> --save write-back would CREATE new folders, not append | "
    f"NEW: 45.0-pt tie band = 18 candidates (Aston Martin/Bugatti/Koenigsegg); script alphabetical tie-break is arbitrary, resolved by stated tie-break (news > trend > blue > generator nodes > wiki HP) | "
    f"NEW: tesla-models.md 10132B / 18 nodes in '#N:' format but script_generator parser only understands '## Node N:' -> reads 0 nodes (degraded script); Model S Plaid torque unit swapped (1,050 lb-ft vs Wikipedia 1,050 N·m) | "
    f"CORRECTED Top8 = BMW M3 58.5 / Tesla Model 3 57.2 / Aston Martin DBS 45.0 / Valkyrie 45.0 / DB11 45.0 / DB9 45.0 / One-77 45.0 / Vantage 45.0 | "
    f"blind spots = Mercedes-AMG C53 (Wikipedia EXISTS, today headline #1), Rivian R2 (EXISTS, #8), Lucid Gravity/Cupra Leon/Maserati Tridente/GMC Sierra/Subaru Trailseeker — all absent from BRAND_SERIES | "
    f"Military/Utility theme = max blue ocean (kiz 82 shorts / 37 viral / top 56.6M views, competitor last upload 54d ago) but 0 script-ready pages | "
    f"evidence = agent-meta/topic_priority_audit_2026-12-15.json + topic_priority_corrected/final/readiness/facts/invisible/wikipedia_2026-12-15.* | "
    f"read-only: no wiki/DB/report data mutation, no code/config/permission/cron/service/credential change\n"
)

with open(LOG, 'a', encoding='utf-8') as f:
    f.write(entry)

new_lines = LOG.read_text(encoding='utf-8').splitlines()
print('appended OK. new last line:')
print(new_lines[-1][:200])
print('total lines now:', len(new_lines))
