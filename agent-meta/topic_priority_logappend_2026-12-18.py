"""Guarded append-only operator audit line to wiki/log.md (2026-12-18)."""
import pathlib, datetime, time
BASE = pathlib.Path('/home/hermes/car-evolution-project')
log = BASE/'wiki/log.md'

def snapshot():
    st = log.stat()
    txt = log.read_text(encoding='utf-8', errors='replace')
    return st.st_mtime, st.st_size, txt.splitlines()[-1] if txt.splitlines() else ''

m1, s1, last1 = snapshot()
print('PRE  mtime=', datetime.datetime.fromtimestamp(m1).astimezone().isoformat(), 'size=', s1)
print('PRE  last=', last1)
time.sleep(3)
m2, s2, last2 = snapshot()
print('POST mtime=', datetime.datetime.fromtimestamp(m2).astimezone().isoformat(), 'size=', s2)
print('POST last=', last2)
if m1 != m2 or s1 != s2:
    print('RACE DETECTED — skip append')
    raise SystemExit(0)
if '[2026-12-18 11:05] [TOPIC-V2]' not in last2:
    print('UNEXPECTED LAST LINE — skip append')
    raise SystemExit(0)

now = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
entry = (
    f"[{now}] [TOPIC-V2-AUDIT] Topic Priority V2 read-only audit — 13th consecutive run with production ranking defects "
    "(production code NOT modified) | script exit=0, report=exports/topic-priority/priority-2026-12-18.md (5725B, mtime 11:05:16) "
    "+ latest-report.md (mtime 11:05:16), pre-run baseline latest-report.md=2026-12-17 11:05:36 -> fresh write confirmed | "
    "interpreter=.venv/bin/python3 | deliver=origin (Context B, no manual Telegram send) | "
    "RAW script Top8 = Tesla Model S/Tesla Roadster (70.3) + Porsche 911/718 Cayman/Boxster/Panamera/Taycan (61.7) + Audi TT (58.5) | "
    "DEFECT1 trend sibling-boost: RSS v3 All-Keywords has 16 entries but parser sees only 5 Top-5 rows; brand keyword 'Tesla Model 3'=61 "
    "lifts Model S + Roadster identically (+21.3 each), 'Porsche 911'=42 lifts 718 Cayman/Boxster/Panamera/Taycan identically (+14.7 each); "
    "corrected model-specific mapping keeps 61 for Tesla Model 3 ONLY and 42 for Porsche 911 ONLY | "
    "DEFECT2 news is brand-level raw-substring: Audi TT claims 'Hot news: 3 articles' but ALL 20 brief headlines contain the substring 'tt' "
    "(wawa/thaTT/fuTTure/betteTT/eTTc) -> true model-level Audi TT hits = 0, real score drops 58.5 -> 35.0; "
    "strict model-level recount over today's 20 items (title+URL, word-boundary, single-char tokens dropped) = "
    "Tesla Model 3/S/Roadster 0, Porsche 911 0, Boxster 1 (#13 electric Boxster first drive), Audi RS3 1 (#11), every other candidate 0; "
    "brand-level hits = Porsche [13] / Mercedes [14] / Audi [11] / Toyota [4] / Tesla [2,5] | "
    "DEFECT3 blue-ocean stale 2026-04-29 hardcode: LIVE table porsche 6 / ferrari 6 / lamborghini 6 / bmw 29 / mercedes 34 / nissan 25 / "
    "honda 30 / toyota 48 / mclaren 1 / bugatti 2 / aston martin 1 / maserati 1 / bentley 1 / rolls-royce 3; hardcode says porsche/ferrari/"
    "lamborghini 4 (false +15), bmw 18, mercedes 16, honda 12, toyota 20, nissan 10; audi/tesla/ford/mazda/vw have NO live row but treated as "
    "numbers; cache fallback (competitor-cache.json 2026-12-18T09:07, 910 shorts, viewCount present on 0 entries so shorts-count only) yields "
    "ford 55 / toyota 54 / mercedes 42 / honda 33 / chevrolet 31 / bmw 31 / nissan 28 / dodge 26 / audi 10 / subaru 8 / mazda 8 / jeep 8 / tesla 1 | "
    "DEFECT4 wiki gate flat-glob 32 vs rglob 139 series files (24 node-bearing, 115 stubs = 82.7%): all 5 Porsche 'No Wiki' entries are FALSE "
    "NEGATIVES (porsche/911/911.md 1786B/4nodes, cayman/cayman.md + cayman_gt4/cayman_gt4.md 434B+442B/0nodes, boxster/boxster.md 436B/0nodes, "
    "panamera/panamera.md, taycan/taycan.md 422B); Tesla Roadster also a FALSE NEGATIVE via aggregate page tesla/tesla-models.md 10132B/18nodes/"
    "56 HP fields (node #17 Tesla Roadster Sport 288hp) | "
    "DEFECT5 recency penalty dead (exports/competitor/latest-report.md does not exist; real path agent-meta/competitor-analysis-phase2-enhanced.md); "
    "scoped Early Warning uploads = Suzuki Satria / Yamaha R15 / Hyundai Sonata / Motorcycle birth -> 0 of today's Top-8 penalised | "
    "DEFECT6 generator reachability: read_series_page() flat glob -> NO PAGE for Porsche 911/718 Cayman/Boxster/Panamera/Taycan, Tesla Model 3/S/Roadster, "
    "McLaren 570S/600LT, Bugatti Divo, all 5 Lamborghini; tesla-models.md 18 nodes are in '🅿️ #N:' format the parser does not understand (reads 0); "
    "POOL-WIDE generator-ready = exactly 2 (McLaren 720S 5 nodes but ALL 15 HP fields are '?' -> unusable; KTM X-Bow xbow-series.md 8201B/11 nodes/52 HP "
    "-> the ONLY fully usable page in the pool) | "
    "DEFECT7 report's Wiki-Gaps advice is a guaranteed no-op: brand_exists('Tesla')=True, brand_exists('Porsche')=True (brands/<slug>/ folders exist) "
    "-> --brand Tesla / --brand Porsche will NOT create wiki/series/<brand>/; that layer must be hand-built | "
    "YT API = LIVE, HTTP 200, quota NOT exhausted (1 live probe for Tesla Model 3 = 1000000 capped; today's 8 script totals measured + prior-report totals recovered for 41 labels) | "
    "CORRECTED Top8 = Tesla Model 3 66.3 / Porsche 911 49.7 / Tesla Model S 45.0 / Tesla Roadster 45.0 / McLaren 720S 45.0 / Bugatti Chiron 45.0 / "
    "Bugatti Veyron 45.0 / Bugatti Divo 45.0 | just outside: McLaren 570S 45.0 / 600LT 45.0 / Porsche Boxster 42.0 (the only model-level news hit today) / "
    "BMW M3 38.1 / Toyota GR Supra 37.5 | tie-break = total > model-level news > trend (RSS v3) > blue ocean (LIVE/cache) > wiki page nodes > wiki page HP fields > generator nodes > YT total > alphabetical | "
    "WIKI DATA ERRORS: porsche/911/911.md says Production 1950-2053 (truth September 1964-present); tesla/tesla-models.md Model S Plaid torque unit swapped "
    "(1,050 lb-ft vs Wikipedia 1,050 N·m); mclaren-720s.md HP all '?' + production '?-present' (truth 2017-2023 / 720 PS / 770 Nm) | "
    "STRUCTURALLY INVISIBLE STORIES: Rivian R2 (2 of 20 headlines, Wikipedia 'Rivian R2' EXISTS, no BRAND_SERIES entry, wiki/series/rivian MISSING) | "
    "Faraday Future FF 91 quitting car business (2 headlines, Wikipedia FF 91 EXISTS, no BRAND_SERIES entry) | Jaguar E-Type Handling Kit (1 headline, Wikipedia EXISTS, "
    "wiki/series/jaguar MISSING) | Porsche electric Boxster first drive (#13, only model-level news hit) | Honda S2000 dream spec (#17) | Subaru WRX STI Sport R (#7) | "
    "Peugeot E-208 GTi / Alpine A290 (#20) | 'hypercar'=25 and 'electric supercar'=20 RSS v3 keywords have NO BRAND_SERIES mapping | "
    "MILITARY/TRUCK/MOTORCYCLE THEME = 69 military + 75 truck + 30 motorcycle title matches in the 910-short cache; our wiki/series has ZERO pages for "
    "ford/dodge/jeep/land-rover/hummer/gmc/volvo/scania/iveco/mack/volkswagen/bmw/mercedes/jaguar/rivian -> #militaryvehicles (3.36x viral lift) remains the biggest blue ocean | "
    "evidence = agent-meta/topic_priority_audit_2026-12-18.json + agent-meta/topic_priority_final_2026-12-18.json + exports/topic-priority/corrected-2026-12-18.md | "
    "NO code/config/permission/cron/service/credential change, no wiki/DB content mutation, no push/deploy\n"
)
with open(log, 'a', encoding='utf-8') as f:
    f.write(entry)
m3, s3, last3 = snapshot()
print('APPENDED mtime=', datetime.datetime.fromtimestamp(m3).astimezone().isoformat(), 'size=', s3)
print('APPENDED last=', last3[:120])
