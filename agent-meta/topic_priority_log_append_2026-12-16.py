#!/usr/bin/env python3
"""Append the 2026-12-16 TOPIC-V2-AUDIT line to wiki/log.md (append-only, guarded).
Read-before-write: verifies the last line is the expected 11:01 TOPIC-V2 line and
that the file was not touched by a sibling cron in the last 5 minutes.
"""
import os, sys, time
from datetime import datetime
from pathlib import Path

LOG = Path('/home/hermes/car-evolution-project/wiki/log.md')
now = time.time()
mtime = LOG.stat().st_mtime
age = now - mtime
print('log mtime:', datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S'),
      '| age_sec:', round(age, 1))

with LOG.open('r', encoding='utf-8') as f:
    lines = f.read().splitlines()
last = lines[-1] if lines else ''
print('last line:', last[:120])

expected = '[2026-12-16 11:01] [TOPIC-V2] Topic priority V2 report generated'
if age < 300:
    print('SKIP: log.md modified in the last 5 minutes — possible sibling write race')
    sys.exit(2)
if not last.startswith(expected):
    print('SKIP: last line is not the expected TOPIC-V2 line — concurrent write detected')
    sys.exit(3)

detail = (
    "[2026-12-16 11:31] [TOPIC-V2-AUDIT] Topic Priority V2 read-only audit — 12th consecutive run with production ranking defects "
    "(production code NOT modified) | script exit=0, report=exports/topic-priority/priority-2026-12-16.md (5672B, mtime 11:01:43) "
    "+ latest-report.md (mtime 11:01:43), pre-run baseline latest-report.md=2026-12-15 11:02:07 -> fresh write confirmed | "
    "deliver=origin (Context B, no manual Telegram send) | "
    "RAW script Top8 = Mercedes AMG GT/C63 AMG/E63 AMG/SLS AMG (73.9) + BMW M3/M4/M5/M8 (69.7), all 8 flagged 'No Wiki' | "
    "DEFECT1 trend sibling-boost: RSS v3 All-Keywords has 16 entries but parser sees only 5 Top-5 rows; brand keyword 'Mercedes AMG'=74 "
    "lifts ALL 4 Mercedes models (+25.9 each) and 'BMW M3'=62 lifts M3+M4+M5+M8 (+21.7 each); corrected model-specific mapping -> only "
    "BMW M3 keeps 62, M4/M5/M8 drop to 0 | "
    "DEFECT2 news is brand-level: Mercedes +20 came from 4 brand-only headlines (C53/CLE646/GLC53 x2, zero model mentions), BMW +20 from "
    "3 brand-only headlines; strict model-level recount = BMW M3 2 (#2 Evo C53 'not a BMW M3 rival', #5 Carscoops electric M3 CS), "
    "Toyota Hilux 1, ALL OTHER TOP-8 MODELS 0 | "
    "DEFECT3 blue ocean = 2026-04-29 hardcode (mercedes 16 / bmw 18) vs LIVE 2026-12-16 table (mercedes 34, bmw 29, toyota 48, honda 30, "
    "nissan 25, porsche 6, ferrari 6, lamborghini 6, mclaren 1, bugatti 2, aston martin 1) | "
    "DEFECT4 wiki gate flat-glob 32 vs rglob 139 files (25 node-bearing, 114 stubs): Mercedes AMG GT = FALSE NEGATIVE "
    "(wiki/series/mercedes-amg/amg_gt/amg_gt.md 1722B/4 nodes, prod 1950-2051 WRONG); SLS AMG page exists inside "
    "mercedes-racing-top10.md Node 6 (631hp, 2010-2014) but unreachable by generator; C63/E63 = TRUE GAP (0 lines in that file); "
    "BMW M3/M4/M5/M8 = TRUE GAP (wiki/series/bmw/ missing, wiki/brands/bmw.md exists but is 1953B polluted Wikipedia JSON) | "
    "DEFECT5 recency penalty dead (exports/competitor/latest-report.md does not exist; real path agent-meta/competitor-analysis-phase2-enhanced.md); "
    "scoped Early Warning = Pontiac/Motorcycle/Bicycle -> 0 of today's Top-8 penalised | "
    "DEFECT6 generator pool-wide script-ready = 2 of 126 (McLaren 720S 5 nodes ALL HP '?'; KTM X-Bow 11 nodes 52 HP); "
    "Ferrari 458 Italia reads 506B 0-node stub while 'Ferrari 458' reaches the 3-node page | "
    "DEFECT7 report's Wiki-Gaps advice is a guaranteed no-op: brand_exists('Mercedes')=True, brand_exists('BMW')=True (brands/bmw.md exists) "
    "-> --brand Mercedes / --brand BMW would not build wiki/series/ | "
    "YT: 11:01 production run issued 36 queries all HTTP 200; every audit probe after that = HTTP 429 (quota exhausted by the run itself); "
    "86 of 126 candidates have no verifiable YT total -> max-potential only | "
    "CORRECTED verified Top8 = BMW M3 63.7 / Mercedes AMG GT 53.9 / C63 AMG 53.9 / E63 AMG 53.9 / SLS AMG 53.9 / Tesla Model S 45.0 / "
    "McLaren 720S 45.0 / Bugatti Chiron 45.0 (45.0 tie band = 8 candidates) | "
    "unverified-YT max band = Tesla Model 3 56.9 / Mercedes AMG A45 53.9 / AMG One 53.9 / Aston Martin DB11-DBS-Valkyrie 45.0 | "
    "invisible stories = Rivian R2 + D2 (4 of 20 headlines; Wikipedia Rivian R2 EXISTS) / Lexus ES EV / Genesis Magma GT / "
    "Mercedes-AMG C53 + GLC53 (3 headlines, no Wikipedia page, no BRAND_SERIES entry, drives the #1 trend spike 74 vel 2.00x 48 src) | "
    "military+truck+motorcycle theme = 49+37+13 competitor shorts (cache 907 shorts, ALL viewCount=0 so shorts-count only) vs wiki "
    "ford/dodge/jeep/land rover/hummer/gmc/volvo/scania/iveco/mack/volkswagen/bmw ALL MISSING -> #militaryvehicles blue ocean | "
    "wiki/generations = 72 files, only 7 brand folders + 19 root-level flat files -> --save would CREATE new folders | "
    "evidence = agent-meta/topic_priority_audit_2026-12-16.json + .txt + agent-meta/topic_priority_final_checks_2026-12-16.py + "
    "topic_priority_targeted_checks_2026-12-16.py + topic_priority_invisible_checks_2026-12-16.py | "
    "read-only: no wiki/DB/report data mutation, no code/config/permission/cron/service/credential change"
)
with LOG.open('a', encoding='utf-8') as f:
    f.write(detail + '\n')
print('APPENDED:', len(detail), 'chars')
print('new last line starts:', detail[:80])
