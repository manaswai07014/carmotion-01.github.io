#!/usr/bin/env python3
"""Append one [TOPIC-V2-AUDIT] line to wiki/log.md (append-only)."""
from datetime import datetime
from pathlib import Path

LOG = Path("/home/hermes/car-evolution-project/wiki/log.md")
now = datetime.now().strftime("%Y-%m-%d %H:%M")
line = (
    f"[{now}] [TOPIC-V2-AUDIT] Delivery audit for topic_priority_v2 (script exit=0, report=exports/topic-priority/priority-2026-12-07.md + latest-report.md, both 5804B mtime 11:02:27, pre-run baseline 11:01:32) "
    "| interpreter=.venv/bin/python3 (cron prompt bare python3 -> venv) | delivery=origin (Context B, no manual Telegram send) | "
    "SCRIPT RAW TOP8: Ferrari 458 Italia/488 GTB/F40/LaFerrari/812 Superfast 69.4 + McLaren 720S/570S/600LT 62.5 | "
    "CORRECTED TOP8 (RSS v3 real trend + strict model-level news + LIVE/cache gaps + rglob wiki + scoped recency): "
    "Porsche 911 56.0 / Tesla Model 3 52.0 / Bugatti Chiron 45.0 / McLaren 570S 45.0 / McLaren 600LT 45.0 / McLaren 720S 45.0 / Tesla Model S 45.0 / Ferrari 458 Italia 42.0 | "
    "6 DEFECTS REPRODUCED: (1) trend MIXED+last-write-wins: production load_trend_report() sees 9 kw, BMW M3 42->29 overwritten, brand-level kw propagates to all 5 same-brand models (Ferrari 64 -> +22.4 each; true RSS v3 Ferrari=20 vel 0.67x); true v3 order=Porsche 911 40 (1.42x/33src) > BMW M3 29 (1.53x/36src) > hypercar 23 > Nissan GT-R 22 > GTR R35 22 > Toyota Supra 21; "
    "(2) news is BRAND-level: all 5 Ferrari +7 from ONE brief #2 (McLaren vs Ferrari), all 3 McLaren +14 from brief #2+#16, model-level hits = 0 for all 8 script Top8; only real model hits today = Porsche 911 (brief #19 Jalopnik) + Honda NSX (brief #5 TopGear); "
    "(3) blue ocean stale hardcode (2026-04-29): ferrari/porsche/lamborghini 4 vs LIVE 6 (false +15), bmw 18 vs 29, mercedes 16 vs 34, honda 12 vs 30, toyota 20 vs 48, nissan 10 vs 25; audi/tesla/ford/mazda/vw have NO live row but treated as numbers; cache fallback available (competitor-cache.json 09:02, 901 shorts): audi 10/tesla 1/ford 55/mazda 8/vw 16/dodge 26/chevrolet 30/jeep 7/subaru 8; "
    "(4) wiki gate flat-glob 32 vs rglob 139 series files (25 with-nodes/114 stubs=82%); script No-Wiki entries Ferrari 488 GTB/McLaren 570S/600LT are TRUE gaps but script MISSES existing pages Porsche 911(1786B/4nodes)/Panamera(1644B/4nodes)/Boxster/Taycan/Lamborghini Gallardo/Honda NSX(1242B/4nodes)/Tesla Model S(7341B/18nodes)/Bugatti Chiron+Veyron; "
    "(5) recency penalty dead (phantom path exports/competitor/latest-report.md not exists; real=agent-meta/competitor-analysis-phase2-enhanced.md); scoped Early Warning = 4 titles -> only Nissan penalised; "
    "(6) generator unreachable: read_series_page() NO_PAGE for Porsche 911/718 Cayman/Boxster/Panamera/Taycan/McLaren 570S/600LT; Ferrari 458 Italia -> 470B stub 0 nodes (richer ferrari-458.md has 3 nodes, never chosen); Ferrari 488 GTB -> reads ferrari-308-gtb.md (prod 1973-1994/3.0L turbo = wrong car); Tesla models 18 nodes in '#N:' format but parser reads 0; pool-wide script-ready = exactly 1 (McLaren 720S, 5 nodes, all 5 HP='?') | "
    "YT API LIVE verified: 23 queries all HTTP 200, 0x 429 (Ferrari F40/LaFerrari/Porsche 911/Lamborghini Huracan/Aventador/BMW M3/Tesla M3+M S/Bugatti Chiron/Nissan GT-R R35/Toyota Supra/Mazda RX-7 = 1000000 capped) | "
    "DRY-RUN verified script_generator.py Ferrari 458 (no --save): 3 nodes, HOOK 465HP, but wiki data errors (prod 2011-2015 vs truth 2009-2015, engine 4.0L vs 4.5L F136, HP 570/465 mixed) | "
    "STRUCTURALLY INVISIBLE: McLaren McL 820 (brief #2 Evo + TopGear + PistonHeads: 3.0L twin-turbo V6 hybrid 820PS/809bhp, 0-100<3s, 2027) NOT in BRAND_SERIES, wiki/series/mclaren has only 650s/720s/evolution-full; Ford 704k recall 2 deaths (brief #13/#14) wiki/series/ford MISSING; Bentley Continental GT Gaudi (brief #18) not in BRAND_SERIES; Tesla Cybercab (brief #7) not in BRAND_SERIES; NSX carbon JAS Tensei (brief #5) in table but honda blue=30 saturated | "
    "MILITARY THEME: competitor cache 901 shorts -> military 71 + truck 73; wiki/series ford/dodge/hummer/jeep/land-rover/gmc/mack/volvo/scania/iveco ALL MISSING (only chevrolet 8 + mercedes-amg 4); maps to #militaryvehicles 3.36x; cache viewCount all 0 today so shorts-count only | "
    "report=agent-meta/topic-priority-report-2026-12-07.md (operator hand-written with full evidence) | NO production code / config / cron / permission changes\n"
)
with open(LOG, "a", encoding="utf-8") as f:
    f.write(line)
print("appended", len(line), "chars")
