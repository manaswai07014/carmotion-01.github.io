# Topic Priority V2 — Audit Report (2026-12-09)

**Generated:** 2026-12-09 11:15–11:25 HKT
**Operator:** Cron (Context B, `deliver: origin`)
**Production code:** NOT modified (read-only audit)

---

## 1. Script Run Status

| Item | Value |
|---|---|
| Command | `.venv/bin/python3 scripts/topic_priority_v2.py --save` |
| Exit code | **0** |
| Report | `exports/topic-priority/priority-2026-12-09.md` (5,804 B) + `latest-report.md` (5,804 B) |
| Pre-run mtime | 2026-12-08 11:02:18 |
| Post-run mtime | 2026-12-09 11:03:26 → fresh write confirmed |
| `wiki/log.md` | script wrote `[2026-12-09 11:03] [TOPIC-V2]` line (no sibling race) |
| YouTube API | ✅ LIVE — 22 probe queries, **all HTTP 200, zero 429** |
| Trend data | LIVE (Google Trends API 07:25 + RSS v3 read-only 07:27) |
| News data | LIVE (daily-brief 07:02, 13 feeds, 20 items) |
| Competitor data | LIVE (09:06, YouTube Data API v3) |

---

## 2. Script's Raw Top 8 (as delivered by production code)

| # | Topic | Score | Wiki flag | Script claims |
|---|---|---|---|---|
| 1 | Ferrari 458 Italia | 75.7 | ✅ Wiki Ready | trend 62, YT 553361, news 2, gap 4 |
| 2 | Ferrari 488 GTB | 75.7 | ⚠️ No Wiki | trend 62, YT 902643, news 2, gap 4 |
| 3 | Ferrari F40 | 75.7 | ✅ Wiki Ready | trend 62, YT 1000000, news 2, gap 4 |
| 4 | Ferrari LaFerrari | 75.7 | ✅ Wiki Ready | trend 62, YT 1000000, news 2, gap 4 |
| 5 | Ferrari 812 Superfast | 75.7 | ✅ Wiki Ready | trend 62, YT 538991, news 2, gap 4 |
| 6 | Mercedes AMG GT | 64.4 | ⚠️ No Wiki | trend 47, YT 1000000, news 6, gap 16 |
| 7 | Mercedes C63 AMG | 64.4 | ⚠️ No Wiki | trend 47, YT 803899, news 6, gap 16 |
| 8 | Mercedes E63 AMG | 64.4 | ⚠️ No Wiki | trend 47, YT 1000000, news 6, gap 16 |

Report's Wiki Gaps section recommends `auto_wiki_ingestion.py --brand Ferrari` and `--brand Mercedes`.
**Both are guaranteed no-ops** — `brand_exists()` returns True for Ferrari and Mercedes (folder-based check; `wiki/brands/ferrari/` and `wiki/brands/mercedes/` both exist) → permanent idle trap.

---

## 3. Six Defects Re-measured (9th consecutive run)

### Defect 1 — Trend basis MIXED + last-write-wins
Production parser sees **8 keywords**: `{'Lamborghini':63, 'Ferrari':62, 'JDM':49, 'Mercedes AMG':47, 'Tesla Model 3':28, 'hypercar':24, 'Porsche 911':22, 'BMW M3':22}`.
The RSS-v3 appendix overwrites Ferrari 62→0 and Lamborghini 63→20. Brand-level keyword then propagates to all 5 same-brand models → Ferrari (62) gives every Ferrari model the identical 21.7 trend points.
**True RSS v3 order today:** Mercedes AMG 47 (vel 2.00x, 38 src) > Tesla Model 3 28 > hypercar 24 > Porsche 911 22 > BMW M3 22 > drift car 22 > Lamborghini 20 > Toyota Supra 20 > Nissan GT-R 20 > Honda NSX 20 > **Ferrari 0 (53 src)**.
Note: pytrends main table's velocity/source columns remain placeholders (1.00x / src=0).

### Defect 2 — News is BRAND-level, not model-level
`model_lower in item.lower() or brand_lower in item.lower()`.
Strict word-boundary + model-level recount over today's 20 brief items:
- **All 5 Ferrari models = 0 model-specific hits.** Ferrari's claimed "+2 articles" comes from ONE article (brief #1, "McLaren's next Ferrari-fighting supercar...") and one brand-only hit (brief #11, Ferrari Purosangue).
- **Mercedes AMG GT / E63 AMG = 0.** **Mercedes C63 AMG = 1** (brief #4, CarAndDriver "2028 Mercedes-AMG C53 EV Packs as Much Power as the Last C63" — mentions C63 in title only).
- Script claimed News +14 for all 5 Ferrari and +20 for all 3 Mercedes models.

### Defect 3 — Blue ocean stale hardcode
LIVE table (competitor 09:06, API LIVE, 14 brand rows): toyota 48 / mercedes 34 / honda 30 / bmw 29 / nissan 25 / ferrari 6 / porsche 6 / lamborghini 6 / rolls-royce 3 / bugatti 2 / mclaren 1 / aston martin 1 / maserati 1 / bentley 1.
Hardcode: ferrari/porsche/lamborghini 4 (false +15), bmw 18, mercedes 16, honda 12, toyota 20, nissan 10 → false +3/+10 on saturated brands.
`audi`, `tesla`, `ford`, `mazda`, `volkswagen` have **no live row** yet the script treats them as numbers (8/8/14/6/15).
Cache fallback (`competitor-cache.json` 09:06) yields: ford 56 / chevrolet 31 / dodge 26 / volkswagen 16 / audi 10 / subaru 8 / mazda 8 / jeep 7 / tesla 1.

### Defect 4 — Wiki gate false-negative (flat glob vs 139 rglob files)
`get_wiki_coverage()` flat `glob('*.md')` → 32 series; real rglob → **139 files, only 25 carry nodes (114 stubs = 82%)**.
Script's "No Wiki" flags: **Mercedes AMG GT is a FALSE NEGATIVE** — `wiki/series/mercedes-amg/amg_gt/amg_gt.md` (1,722 B / 4 nodes) exists.
Script's "✅ Wiki Ready" flags are also misleading: Ferrari 458 Italia → reads the 506 B empty stub `ferrari-458-italia.md` (0 nodes), never the richer 2,182 B / 6-node `ferrari-458.md`.

### Defect 5 — Recency penalty dead (phantom path)
`exports/competitor/latest-report.md` exists = **False** → penalty never fires. Real path `agent-meta/competitor-analysis-phase2-enhanced.md`.
Scoped to the real report's Early Warning uploads (Ford NASCAR 12-08, Chevrolet NASCAR 12-07, Dodge NASCAR 12-06, Iconic Cars vs Concepts 12-05, Fast & Furious Chargers 12-03) → **Ford / Chevrolet / Dodge** would be penalised.

### Defect 6 — Generator unreachable + model mis-match
`read_series_page()` results for the script's Top 8:

| Candidate | Generator result | File actually read |
|---|---|---|
| Ferrari 458 Italia | 0 nodes | `ferrari-458-italia.md` (506 B stub) |
| Ferrari 488 GTB | 0 nodes | **`ferrari-308-gtb.md` — WRONG CAR** (prod 1973–1994, engine 3.0L turbo) |
| Ferrari F40 | 0 nodes | `ferrari-f40.md` (510 B stub) |
| Ferrari LaFerrari | 0 nodes | `ferrari-laferrari.md` (509 B stub) — prod 2025–present / eng 2022L / src→**Ferrari F80** |
| Ferrari 812 Superfast | 0 nodes | `ferrari-812-superfast.md` (525 B stub) |
| Mercedes AMG GT | **NO PAGE** | nested dir `amg_gt/amg_gt.md` unreachable |
| Mercedes C63 AMG | NO PAGE | — |
| Mercedes E63 AMG | NO PAGE | — |

**Script-ready across the whole 128-candidate pool = exactly 2:**
- `McLaren 720S` → `mclaren-720s.md` (5 nodes, **all HP fields `?`**, prod unknown)
- `KTM X-Bow` → `xbow-series.md` (11 nodes, HP present)

---

## 4. Wiki Data Errors — Wikipedia-Verified (infobox read via `action=query&prop=revisions`)

| Wiki page says | Wikipedia truth | Verdict |
|---|---|---|
| `ferrari-laferrari.md` prod 2025–present / eng 2022L / src→Ferrari F80 | **2013–2018**, 6.3 L F140 FE V12 | ❌ all three fields wrong |
| `ferrari-458-italia.md` + `ferrari-458.md` prod 2011–2015 / eng 4.0L | **2009–2015**, 4.5 L F136 V8 | ❌ both wrong |
| `ferrari-f40.md` prod 1987–1996 | 1987–1996 (incl. LM/Competizione/GTE, 1,311 built) — production field OK | ⚠️ engine missing (should be 2,936 cc F120A) |
| `ferrari-812-superfast.md` prod 2017–2024 / eng 6.5L turbo | **2017–2024**, 6.5 L F140 | ✅ OK |
| `bugatti-chiron.md` / `bugatti-veyron.md` eng 4.0L | Chiron = W16 quad-turbo (8.0 L); Veyron = 7,993 cc W16 | ❌ engine field wrong |
| `mercedes-amg/amg_gt/amg_gt.md` prod 1950–2051 / eng 4.0L twin-turbo | **October 2014 – present** | ❌ both wrong |
| `mclaren-720s.md` prod ? / HP all `?` | **2017–2023** (750S 2023–present), 4.0 L M840T | ❌ missing |
| `mercedes-amg/a45/a45.md` prod 1959–2052 | A45 = 2013–present | ❌ |
| `mercedes-amg/amg_one/a45.md` prod 2000–2026 / eng 1.6L / hp 574 | AMG One = 2022–present, 2.0 L M139 E PERFORMANCE | ❌ |
| `porsche/911/911.md` prod 1950–2053 | **September 1964 – present** | ❌ |

---

## 5. Wiki Layer Census

| Layer | Total .md | With nodes | Note |
|---|---|---|---|
| `wiki/series/` | 139 | **25** | 114 (82%) are <900 B zero-node stubs |
| `wiki/generations/` | 72 | **3** | all 3 are McLaren P1 (941/913/913 B, 1 node each, 0 HP) |
| `wiki/brands/` | 25 dirs | — | all STALE 176–218 d |

**Generator reachability:** 14 of the 25 node-bearing pages are in NESTED dirs the generator cannot reach (`glob` not `rglob`). Only these flat pages are usable today:
- `ktm/xbow-series.md` — 22 nodes, 52 HP fields ✅
- `mercedes-amg/mercedes-racing-top10.md` — 20 nodes, 38 HP fields ✅
- `mclaren/mclaren-evolution-full.md` — 18 nodes, 88 HP fields ✅
- `tesla/tesla-models.md` — 18 nodes, 56 HP fields (but parser reads **0 nodes** — format `🅿️ #N:`, not `## Node N:`)
- `mclaren/mclaren-720s.md` — 10 nodes, **0 HP fields**
- `aston-martin/aston-martin-dbs.md` — 6 nodes, 0 HP
- `ferrari/ferrari-458.md` — 6 nodes, 9 HP ✅
- `aston-martin/aston-martin-db5.md` — 4 nodes, 0 HP
- `mclaren-p1/mclaren-p1-p12.md` — 3 nodes, 0 HP
- `mclaren/mclaren-650s.md` — 2 nodes, 0 HP

**Every single corrected Top-8 candidate is script-READY only for `McLaren 720S`, and even that one has no HP data.**

---

## 6. Corrected Top 8 (read-only recomputation)

### Basis A — RSS v3 real trend (model-keyword, no brand→sibling propagation)
**Scoring:** Trend = RSS v3 × 0.35 · YT = total × 0.02 (cap 25) · News = strict model hits × 7 (cap 20) · Blue = LIVE/cache gaps · Recency = scoped to Early Warning (−10 for Ford/Chevy/Dodge)

| # | Topic | Score | Trend | YT | News | Blue | Wiki | Generator |
|---|---|---|---|---|---|---|---|---|
| 1 | Tesla Model 3 | 54.8 | 9.8 (kw Tesla Model 3, v28) | 25.0 (1,000,000 live) | 0 | 20 (gap 1, cache) | — | reaches `tesla-models.md`, parses 0 nodes ❌ |
| 2 | Mercedes C63 AMG | 51.5 | 16.4 (kw Mercedes AMG, v47) | 25.0 (803,899) | **7.0 (1 real hit)** | 3 (gap 34, LIVE) | — | NO PAGE ❌ |
| 3 | Aston Martin DB11 | 45.0 | 0 | 25.0 (63,896 live) | 0 | **20 (gap 1, LIVE)** | — | NO PAGE ❌ |
| 4 | Bugatti Chiron | 45.0 | 0 | 25.0 (965,094) | 0 | **20 (gap 2, LIVE)** | 497 B stub, 0 nodes | reaches but 0 nodes ❌ |
| 5 | Bugatti Divo | 45.0 | 0 | 25.0 (459,037) | 0 | **20 (gap 2, LIVE)** | — | NO PAGE ❌ |
| 6 | Bugatti Veyron | 45.0 | 0 | 25.0 (756,942) | 0 | **20 (gap 2, LIVE)** | 497 B stub, 0 nodes | reaches but 0 nodes ❌ |
| 7 | McLaren 570S | 45.0 | 0 | 25.0 (227,446) | 0 | **20 (gap 1, LIVE)** | — | NO PAGE ❌ |
| 8 | McLaren 600LT | 45.0 | 0 | 25.0 (162,477) | 0 | **20 (gap 1, LIVE)** | — | NO PAGE ❌ |

Just outside: McLaren 720S 45.0 (⚠️ only script-ready one, HP all `?`) · Tesla Model S 45.0 · Tesla Roadster 45.0 · Mercedes AMG GT 44.5 · Mercedes E63 AMG 44.5 · Mercedes SLS AMG 44.5 · Porsche 911 42.7 · Lamborghini Aventador 42.0.

### Basis B — pytrends All-Keywords basis
1. Lamborghini Aventador 57.0 · 2. Lamborghini Diablo 57.0 · 3. Lamborghini Gallardo 57.0 · 4. Lamborghini Huracan 57.0 · 5. Lamborghini Murcielago 57.0 · 6. Ferrari 458 Italia 56.7 · 7. Ferrari 488 GTB 56.7 · 8. Ferrari 812 Superfast 56.7 · 9. Ferrari F40 56.7 · 10. Ferrari LaFerrari 56.7 · 11. Mercedes C63 AMG 51.1 · 12. Porsche 911 49.0

---

## 7. Structurally Invisible Stories

### 7a. Mercedes-AMG C53 EV — today's dominant story, not in BRAND_SERIES
Brief items #4, #5, #6, #7, #8, #9 = **6 of 20 headlines** (30% of today's news) are the 2028 Mercedes-AMG C53 EV reveal:
- CarAndDriver: "2028 Mercedes-AMG C53 EV Packs as Much Power as the Last C63" (671 hp, 0–60 mph 2.7 s)
- RoadandTrack: "The 2028 Mercedes-AMG C53 Goes All-Electric With 671 Horsepower and Fake Gear Shifts"
- Jalopnik: "2028 Mercedes-AMG C53 Electric Will Hit 60 MPH Quicker Than Any C-Class Before It"
`BRAND_SERIES['Mercedes']` = ['AMG GT','AMG A45','C63 AMG','E63 AMG','SLS AMG','G-Wagon','AMG One'] → **no C53**. It also has the highest live trend score of the day (Mercedes AMG 47, vel 2.00x, 38 sources) but is only visible through the C63 name in one headline.

### 7b. Military / Utility theme — proven blue ocean, zero assets
- Competitor cache (2026-12-09 09:06): **147 theme-matching shorts** (kizzombie 142 + motomorfosis 5).
- Proven titles: "WWII Armored Cars: 8 Legends", "WWII Military Motorcycles: 8 Legends", "Soviet Off-Road Monsters: 7 Legends", "Armored Ambulances: 8 Battlefield Lifesavers", "Armored Bulldozers: 7 Monsters", "Armored Engineer Vehicles: 7 Monsters", "The Evolution of U.S. Mail Trucks", "Every MotorTrend Truck of the Year Winner (USA, 1978–2026)", "Ram 1500 vs Ford F-150: 45 Years of Pickup Wars".
- ⚠️ Cache has **zero viewCount** today → only shorts-count usable, do NOT quote view rankings.
- Our wiki coverage: brands 0 · series 7 files (all incidental "military" prose in Subaru/Nissan/Honda/Porsche stubs) · generations 7 (same) → **zero real theme pages**.
- BRAND_SERIES has no Scania / Mack / Iveco / Volvo / GMC / Hummer / Jeep / Land Rover. Only Dodge, Chevrolet, Ford are in the table, and `wiki/series/` has none of those three (Chevrolet has 3 nested stub pages).
- Natural hashtag: **#militaryvehicles (3.36× viral lift)**.

### 7c. Other invisible stories
- Brief #10 Mazda CX-50 Hybrid (brand in table, model not) · #11 Ferrari Purosangue (model not) · #14 Ford Ranger 6-wheel (model not) · #19 Lucid vs Tesla (model not) · #2 Cupra Leon · #13 Rolls-Royce Spectre Airspeed (brand absent from table) · #20 Alfa Romeo 30-year-old (brand absent).
- #1 McLaren's next supercar (McL 820 / 750S successor) — model not in table.

---

## 8. Pre-Delivery Checklist

| Check | Result |
|---|---|
| Report has Freshness Stamp | ✅ 2026-12-09 11:03 HKT |
| YouTube API status verified | ✅ HTTP 200 on all 22 probes, zero 429 |
| Scores look sane | ⚠️ 5 Ferrari models share the identical 75.7 (brand-keyword propagation) |
| Top pick has ✅Wiki | ❌ Top pick (Ferrari 458 Italia) reads a 506 B empty stub → 0 nodes |
| Wiki Gaps recommendations actionable | ❌ `--brand Ferrari` / `--brand Mercedes` are guaranteed no-ops (brand_exists=True) |
| Any Top-8 entry script-ready | ❌ Only McLaren 720S (rank 9), and its HP is all `?` |

---

## 9. Actionable Next Steps

1. **Do NOT run `auto_wiki_ingestion.py --brand Ferrari` / `--brand Mercedes`** — `brand_exists()` returns True for both → permanent idle trap (today's 10:21 AUTO-INGEST run confirmed: 0 brands / 0 series / 0 generations).
2. **Only script-ready path today:** `McLaren 720S` via `mclaren/mclaren-720s.md` — but 5 nodes with **every HP field `?`** → fill HP from Wikipedia infobox (720 PS / 530 kW / 710 hp, 3,994 cc M840T, 2017–2023) before scripting.
3. **Highest-value new wiki build (no competitor saturation, proven format):** Aston Martin DB11 / DBS / DB5 — live competitor count = 1 short (deep blue ocean), and `aston-martin/aston-martin-dbs.md` + `aston-martin-dbs.md` already have 4 and 6 nodes but 0 HP fields.
4. **Military/Utility theme** is the largest proven blue ocean (147 competitor shorts, zero wiki assets, #militaryvehicles 3.36× lift) but needs new BRAND_SERIES entries + hand-built pages (no auto-ingestion path exists).
5. **Production-code fixes requiring boss approval** (all read-only today): trend parser last-write-wins, model-level news matching, LIVE competitor table parsing, `glob`→`rglob` in both `get_wiki_coverage()` and `script_generator.read_series_page()`, `718` shared-code guard, recency path fix.
