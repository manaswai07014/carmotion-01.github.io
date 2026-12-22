# Daily Topic Priority Report V2 — 2026-12-17 (Operator Audit)

Execution
- Command: `.venv/bin/python3 scripts/topic_priority_v2.py --save`
- Exit code: 0
- Output: `exports/topic-priority/priority-2026-12-17.md` + `exports/topic-priority/latest-report.md`
- Output mtime: 2026-12-17 11:05:36 HKT (pre-run baseline 2026-12-16 11:01:43) — fresh write confirmed
- Output size: 5,576 bytes (dated + latest identical)
- Deliver mode: `deliver: "origin"` confirmed in `~/.hermes/.hermes/cron/jobs.json` (job id `fec17b8749a1`) → Context B, agent does NOT send Telegram manually

## Production raw Top 8 (script output, unmodified)

1. Tesla Model S — 58.4 — Wiki Ready
2. Tesla Roadster — 58.4 — No Wiki
3. Ferrari 458 Italia — 52.6 — Wiki Ready
4. Ferrari 488 GTB — 52.6 — No Wiki
5. Ferrari F40 — 52.6 — Wiki Ready
6. Ferrari LaFerrari — 52.6 — Wiki Ready
7. Ferrari 812 Superfast — 52.6 — Wiki Ready
8. BMW M3 — 52.5 — No Wiki

## Production defects confirmed today (no production code changed)

1. Trend basis mixed + last-write-wins. `load_trend_report()` parsed 7 keywords from the pytrends Top-5 block plus the RSS-v3 audit appendix: `JDM 53, Mercedes AMG 37, BMW M3 30, Ferrari 36, Lamborghini 26, Porsche 911 34, Tesla Model 3 27`. Brand-level keywords propagated to every sibling model.
2. News is brand-level, not model-level. Pool-wide strict recount (brand token + distinctive model token, word boundaries): **0 of 126 candidates have a single model-level news hit today**. The raw Top 8's claimed "2 articles" for Tesla Model S / Tesla Roadster / BMW M3 were brand-only headlines (Tesla Grok, Tesla robotaxi, BMW iX4 M, BMW design chief).
3. Blue Ocean uses 2026-04-29 hardcoded counts (Ferrari 4, BMW 18, Tesla 8). LIVE competitor table today: Ferrari 6, BMW 29. Cache fallback today: Tesla 1, Rivian 0, KTM 0.
4. Wiki gate flat-glob false negatives. `get_wiki_coverage()` uses `brand_dir.glob('*.md')` (32 series) while the wiki uses nested folders (139 files). Confirmed false negative today: **Tesla Roadster** — `wiki/series/tesla/tesla-models.md` (10,132 B, 18 nodes, 56 HP fields) contains `🅿️ #17: Tesla Roadster Sport — 288 hp` and `🅿️ #18: Tesla Roadster (第一代) — 248 hp`.
5. Recency penalty still reads the phantom path `exports/competitor/latest-report.md` (confirmed MISSING) instead of `agent-meta/competitor-analysis-phase2-enhanced.md`, so the penalty never fires.
6. Generator defects: `Ferrari 488 GTB` reads `ferrari-308-gtb.md` (1973–1994 / 3.0L turbo — wrong car). `Ferrari 458 Italia` reads the 506 B 0-node stub; passing model token `Ferrari 458` reaches the 2,182 B / 3-node / HP 570+605 page. Tesla Model S reaches `tesla-models.md` but parses 0 nodes (page uses `🅿️ #N:` format, parser wants `## Node N:`). BMW M3 → NO PAGE (`wiki/series/bmw/` missing).
7. Wiki data errors confirmed again: F40 page says 1987–1996 (truth 1987–1992); LaFerrari page says 2025–present / 2022L / source points at Ferrari F80 (truth 2013–2018 / 6.3L F140 FE V12); Ferrari 458 page says 2011–2015 / 4.0L (truth 2009–2015 / 4.5L F136 V8).
8. Wiki layer census: 139 series files, 25 node-bearing, 114 stubs <900 B (82%). `wiki/generations/` = 72 files, only 7 brand folders + 19 root-level flat files; tesla/mclaren/aston-martin/ferrari/bugatti/bmw/rivian/ktm folders all MISSING, so `--save` would create new folders.

## Data freshness

- YouTube Data API: HTTP 200 (production run + 17 post-run probes, zero 429). Totals: Tesla Model 3 / X / Y = 1,000,000 capped; Tesla Plaid 953,292; Aston Martin Valkyrie 541,471; DBS 186,997; DB9 88,964; DB11 63,147; Mercedes AMG GT 1,000,000; C63 AMG 796,954; McLaren 720S 686,990; Chiron 965,094; Divo 459,037; Veyron 756,942; 570S 227,446; 600LT 162,477.
- Trend report source today: Google Trends API (pytrends, live) — its velocity/source columns are placeholders (1.00x / src=0). Read-only RSS v3 probe: Mercedes AMG 34 (1.04x, 52 src) > Porsche 911 28 (0.94x, 31) > BMW M3 28 (0.81x, 55) > Tesla Model 3 25 (0.88x, 47) > Lamborghini 24 (2.00x, 45) > Mazda RX-7 23 (1.50x, 37) > Toyota Supra 22 / GR Supra 22 > hypercar 21 > Nissan GT-R 20 > Ferrari / Honda NSX / GTR R35 / JDM / drift car / electric supercar = 0. Probe never called `save_today_to_history()`.
- News: 20 items from 13 feeds, LIVE 07:02 HKT.
- Competitor: LIVE YouTube API 09:03 HKT (kizzombie 682 shorts / 217 viral; motomorfosis 85 shorts / 5 viral).

## Corrected Top 8 (read-only recompute; production code NOT modified)

Verified band (RSS v3 model-aware trend + strict model news + LIVE/cache gaps + rglob wiki):

1. Tesla Model 3 — 53.8
2. Tesla Model S — 45.0
3. Tesla Model X — 45.0
4. Tesla Model Y — 45.0
5. Tesla Plaid — 45.0
6. McLaren 720S — 45.0
7. Aston Martin DBS — 45.0
8. Bugatti Chiron — 45.0

Tie band contains more than 8 at 45.0; tie-break = news > trend > blue > page nodes > page HP > alpha.

pytrends 7-day-interest basis (also live today): Tesla Model 3 51.0 > Tesla Model S / X / Y / Plaid / McLaren 720S / Aston Martin DBS / DB11 / DB9 / Valkyrie / Bugatti Chiron / Divo / Veyron / McLaren 570S / 600LT / Tesla Roadster 45.0.

## Readiness of the corrected Top 8

- Pool-wide script-ready = **2 of 126**: McLaren 720S (generator reaches 5 nodes, but all 5 HP fields are `?`) and KTM X-Bow (11 nodes, 52 HP fields, prod 2008–present).
- Tesla Model 3 / Model S / Model X / Model Y: page exists with 18 nodes and 56 HP fields, but `script_generator` parses 0 nodes from the `🅿️ #N:` format → degraded script, not script-ready.
- Bugatti Chiron: 497 B / 0-node stub, engine field says 4.0L (real W16) → not script-ready.
- Aston Martin DBS: content exists in `aston-martin/aston-martin-dbs.md` (2,219 B, 6 nodes, 0 HP) and `aston_martin/dbs_superleggera/`; generator cannot reach either folder spelling.

## Wiki gaps in the raw Top 8 (manual rglob verification)

- Tesla Roadster — FALSE NEGATIVE, page exists with 2 Roadster nodes. Do NOT ingest.
- Ferrari 488 GTB — TRUE gap (`wiki/series/ferrari/` has no 488 file).
- BMW M3 — TRUE gap (`wiki/series/bmw/` does not exist; `wiki/brands/bmw.md` exists = 1,953 B polluted dump).
- `brand_exists()` check: Ferrari True, BMW True, Tesla True, McLaren True, Aston Martin True, Bugatti True → every `--brand X` recommendation in the production report is a guaranteed no-op. Only Dodge / KTM / Koenigsegg / Range Rover return False in this pool.

## Structurally invisible stories today (not in BRAND_SERIES, so absent from the report)

- Rivian R2 / D2 — 2 of 20 headlines (#4 CarAndDriver D2 driverless Uber variant, #19 TTAC R2 Premium orders). Wikipedia: `Rivian R2` exists; `Rivian D2` does not. YouTube `Rivian R2 evolution` = 167,386 results. Competitor cache: **0 shorts**. Wiki `series/rivian` MISSING. → deepest blue ocean of the day.
- REO Trucks Runabout — headline #16, 100,000+ reservations, YouTube `REO Truck evolution` = 1,000,000 results (capped), competitor cache 0 shorts, Wikipedia page absent, wiki coverage MISSING.
- Citroën 2CV production revival — headline #3, Wikipedia `Citroën 2CV` exists, YouTube 204,623 results, competitor cache 0 shorts for "2CV", wiki `series/citroen` MISSING.
- BMW iX4 M — headline #1 (staggered wheels, ~850 hp), Wikipedia `BMW iX4` exists, YouTube 14,596 results, wiki `series/bmw` MISSING, but BMW competitor count 29 (saturated).
- Microverdi tiny EV SUV — headline #2, YouTube 14 results only → no demand, skip.

## Military / utility theme (competitor cache 09:03, 767 shorts, all with view counts)

- military: 44 shorts, 21 viral (>1M), top 40,532,939 views
- truck: 16 shorts, 6 viral, top 10,218,004 views
- motorcycle: 10 shorts, 2 viral, top 5,440,625 views
- Wiki dedicated pages: ford / dodge / jeep / land rover / hummer / gmc / volvo / scania / iveco / mack / volkswagen / bmw ALL MISSING → maps to #militaryvehicles (3.36x viral lift)

## Evidence files

- `agent-meta/topic_priority_audit_2026-12-17.py` / `.json` / `.txt`
- `agent-meta/topic_priority_rss_probe_2026-12-17.py` / `.json`
- `agent-meta/topic_priority_yt_probe_2026-12-17.py` / `.json`
- `agent-meta/topic_priority_yt_probe_invisible_2026-12-17.py` / `.json`
- `agent-meta/topic_priority_final_checks_2026-12-17.py`
- `agent-meta/topic_priority_pool_news_2026-12-17.py`
- `agent-meta/topic_priority_delivery_probes_2026-12-17.py`
- `agent-meta/topic_priority_candidate_probe_2026-12-17.py`
- `agent-meta/topic_priority_cache_probe_2026-12-17.py`
- `agent-meta/topic_priority_log_append_2026-12-17.py`
