#!/usr/bin/env python3
"""Append one [TOPIC-V2-AUDIT] line to wiki/log.md (append-only, no modification of existing lines)."""
from pathlib import Path
from datetime import datetime

LOG = Path('/home/hermes/car-evolution-project/wiki/log.md')
now = datetime.now().strftime('%Y-%m-%d %H:%M')
line = (
    f'[{now}] [TOPIC-V2-AUDIT] Topic Priority V2 read-only audit completed (production code NOT modified) | '
    'script exit=0, report=exports/topic-priority/priority-2026-12-09.md (5804B), pre-run mtime 2026-12-08 11:02:18 -> post-run 2026-12-09 11:03:26 (fresh write confirmed) | '
    'interpreter=.venv/bin/python3 | YouTube API LIVE (22 probes, all HTTP 200, zero 429) | '
    'SIX DEFECTS RE-MEASURED (9th consecutive run): '
    'D1 trend MIXED+last-write-wins (production sees 8 kw; RSS-v3 appendix overwrites Ferrari 62->0, Lamborghini 63->20; brand kw propagates to all 5 same-brand models) | '
    'D2 news is BRAND-level (strict word-boundary model recount: all 5 Ferrari models = 0 model-specific hits vs script claimed +2 each; Mercedes C63 AMG = 1 real hit, AMG GT / E63 = 0 vs script claimed +20 each) | '
    'D3 blue-ocean stale hardcode (LIVE: toyota48/mercedes34/honda30/bmw29/nissan25/ferrari6/porsche6/lambo6/rolls3/bugatti2/mclaren1/aston1/maserati1/bentley1 vs hardcode ferrari/porsche/lambo=4 false +15; audi/tesla/ford/mazda/vw have NO live row but treated as numbers; cache fallback ford56/chevy31/dodge26/vw16/audi10/subaru8/mazda8/jeep7/tesla1) | '
    'D4 wiki gate false-negative (flat glob=32 vs rglob=139 files, only 25 with nodes; Mercedes AMG GT flagged No Wiki but amg_gt/amg_gt.md 1722B/4 nodes EXISTS) | '
    'D5 recency dead (exports/competitor/latest-report.md missing; real path agent-meta/competitor-analysis-phase2-enhanced.md; scoped Early Warning would penalise ford/chevrolet/dodge) | '
    'D6 generator unreachable + model mis-match (Ferrari 488 GTB -> reads ferrari-308-gtb.md WRONG CAR prod1973-1994/3.0L-turbo; 458 Italia -> 506B empty stub not the 2182B/6-node ferrari-458.md; LaFerrari -> prod2025-present/eng2022L/src=F80; AMG GT/C63/E63 = NO PAGE; script-ready pool = exactly 2: McLaren 720S (5 nodes, ALL HP "?") + KTM X-Bow) | '
    'WIKI DATA ERRORS Wikipedia-verified via action=query&prop=revisions infobox: laferrari truth=2013-2018/6.3L F140 FE V12 (page says 2025-present/2022L/src F80); ferrari-458 truth=2009-2015/4.5L F136 (page says 2011-2015/4.0L); amg_gt truth=Oct2014-present (page says 1950-2051/4.0L twin-turbo); bugatti chiron+veyron eng=4.0L (truth W16 8.0L / 7993cc); mclaren-720s truth=2017-2023/4.0L M840T (page HP all ?); a45 truth=2013-present (page says 1959-2052); amg_one truth=2022-present/2.0L (page says 2000-2026/1.6L); porsche/911 truth=Sep1964-present (page says 1950-2053); ferrari-812-superfast=2017-2024/6.5L F140 OK | '
    'WIKI CENSUS: series 139 md = 25 with nodes (114 stubs 82%); generations 72 md = 3 with nodes (all McLaren P1, 0 HP); 14 of 25 node-pages are in NESTED dirs the generator cannot reach (glob not rglob) | '
    'CORRECTED TOP 8 (RSS v3 model-keyword trend + strict model news + LIVE/cache gaps + rglob wiki + scoped recency): '
    'Tesla Model 3 54.8 | Mercedes C63 AMG 51.5 (only real model-level news hit today) | Aston Martin DB11 45.0 | Bugatti Chiron 45.0 | Bugatti Divo 45.0 | Bugatti Veyron 45.0 | McLaren 570S 45.0 | McLaren 600LT 45.0 | '
    'just outside: McLaren 720S 45.0 (ONLY script-ready candidate, HP all ?), Tesla Model S 45.0, Tesla Roadster 45.0, Mercedes AMG GT 44.5, Mercedes E63 AMG 44.5, Mercedes SLS AMG 44.5, Porsche 911 42.7, Lamborghini Aventador 42.0 | '
    'pytrends-basis top 8: Lamborghini Aventador/Diablo/Gallardo/Huracan/Murcielago 57.0 + Ferrari 458 Italia/488 GTB/812 Superfast 56.7 | '
    'STRUCTURALLY INVISIBLE: 2028 Mercedes-AMG C53 EV = 6 of 20 headlines (30%) + highest live trend (Mercedes AMG 47, vel 2.00x, 38 src) but C53 absent from BRAND_SERIES | MILITARY/UTILITY theme = 147 competitor shorts (kiz 142 + moto 5) incl WWII Armored Cars / WWII Military Motorcycles / Soviet Off-Road Monsters / Armored Ambulances / Evolution of U.S. Mail Trucks, our wiki = 0 real pages across all 3 layers, #militaryvehicles 3.36x viral lift, no Scania/Mack/Iveco/Volvo/GMC/Hummer/Jeep/Land Rover in BRAND_SERIES (cache viewCount = 0 today so shorts-count only) | '
    'REPORT WIKI-GAPS RECOMMENDATION IS A NO-OP: auto_wiki_ingestion --brand Ferrari / --brand Mercedes both hit brand_exists()=True (folder-based) = permanent idle trap | '
    'audit report=agent-meta/topic-priority-report-2026-12-09.md | audit scripts=agent-meta/topic_priority_{audit,audit2,corrected,corrected2,debug3,final,deliver}_2026-12-09.py | '
    'delivery=origin (Context B, no manual Telegram send) | read-only only: no code/config/permission/cron/service change; no wiki content mutation; no push/deploy'
)
with LOG.open('a', encoding='utf-8') as f:
    f.write(line + '\n')
print('appended', len(line), 'chars')
