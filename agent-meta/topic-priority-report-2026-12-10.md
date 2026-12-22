# Topic Priority V2 — Operator Audit — 2026-12-10 11:23 HKT

## Run Status
- **Script**: `.venv/bin/python3 scripts/topic_priority_v2.py --save` → exit **0**
- **Report**: `exports/topic-priority/priority-2026-12-10.md` (5,679 B) + `latest-report.md`
- **Pre-run mtime**: 2026-12-09 11:03:26 → **Post-run**: 2026-12-10 11:03:57 (fresh write confirmed)
- **Delivery mode**: `deliver: "origin"` (cron id `fec17b8749a1`) = Context B — agent does NOT send Telegram
- **YouTube API**: probe HTTP 200 × 2, `totalResults = 1,000,000`, **zero 429** (quota not exhausted)
- **Production code**: NOT modified. All corrections are read-only recomputation.

## Script's Raw Top 8 (as delivered by the script)
1-5. Porsche 911 / 718 Cayman / Boxster / Panamera / Taycan — all 71.9, all "⚠️ No Wiki"
6-8. Ferrari 458 Italia / 488 GTB / F40 — all 62.8

## SIX Defects Re-measured (10th consecutive run)

### Defect 1 — Trend basis MIXED + last-write-wins
Production parser sees 8 keywords. pytrends main table gives Ferrari 65 / Lamborghini 65 / JDM 55 /
Mercedes AMG 48 / Porsche 911 41. The RSS-v3 appendix overwrites **Ferrari 65→0** and
**Lamborghini 65→0** (both show `recent=0` in RSS v3). The script therefore ranks Ferrari/Lamborghini
models on a pytrends score that the real RSS-v3 probe contradicts, and propagates a brand-level
keyword to all 5 same-brand models.
**True RSS v3 order today**: Mercedes AMG 57 (vel 2.00x, 47 src, 28 recent) > Porsche 911 34
(1.09x, 31) > BMW M3 26 (1.32x, 32) > Tesla Model 3 26 (0.84x, 48) > Mazda RX-7 23 (2.00x, 37) >
Nissan GT-R 21 > hypercar 21 > electric supercar 21. Spikes ≥70 = 0.

### Defect 2 — News is BRAND-level, not model-level
`model_lower in item.lower() or brand_lower in item.lower()` gives all 5 Porsche models
News +20 from the same 4-5 brand-level articles. Strict word-boundary + model-level recount over
today's 20 brief items: **Porsche 911 = 2** (brief #1 Carscoops airbag recall naming 911+Panamera,
brief #10 Carscoops Singer one-off 911) · **Porsche Boxster = 1** (brief #20 Jalopnik 718 Boxster EV)
· **Porsche Panamera = 1** (brief #1) · **Mercedes AMG GT = 2** (brief #13 HWA AMG Hammer 789hp,
brief #18 Motor1 Black Series teaser) · **Mercedes AMG One = 1** (brief #18) · **718 Cayman = 0**
(the token `718` is the Boxster code) · **Ferrari 458/488/F40 = 0**.

### Defect 3 — Blue ocean stale hardcode
LIVE table (competitor 09:02, API LIVE): toyota 48 / mercedes 34 / honda 30 / bmw 29 / nissan 25 /
ferrari 6 / porsche 6 / lamborghini 6 / rolls-royce 3 / bugatti 2 / mclaren 1 / aston martin 1 /
maserati 1 / bentley 1. Hardcode says ferrari/porsche/lamborghini = 4 (false +15), bmw 18,
mercedes 16, honda 12, toyota 20, nissan 10. `audi`, `tesla`, `ford`, `mazda`, `volkswagen` have **no
live row** yet the script treats them as numbers (8/8/14/6/15).
Cache fallback (`competitor-cache.json` 09:02, 764 shorts): audi 10 / tesla 1 / ford 56 / mazda 8 /
vw 16 / dodge 26 / chevrolet 31 / jeep 7 / subaru 8.

### Defect 4 — Wiki gate false-negative: ALL 5 "No Wiki" Porsche entries are FALSE NEGATIVES
`get_wiki_coverage()` flat `glob('*.md')` → 32 series; real rglob → **139 files, 25 with nodes
(114 stubs = 82.0%)**. rglob-verified: `porsche/911/911.md` 1,786 B / 4 nodes / 2 HP ·
`porsche/cayman/cayman.md` 434 B / 0 nodes (+ `cayman_gt4` 442 B) · `porsche/boxster/boxster.md`
436 B / 0 nodes · `porsche/panamera/panamera.md` 1,644 B / 4 nodes · `porsche/taycan/taycan.md`
422 B / 0 nodes. **Do NOT run `auto_wiki_ingestion.py --brand Porsche`** — `brand_exists('Porsche')`
returns **True** (folder `wiki/brands/porsche/` exists) → permanent idle trap, guaranteed no-op.

### Defect 5 — Recency penalty dead (phantom path)
`exports/competitor/latest-report.md` exists = **False** (directory empty, mtime May 5). Real path is
`agent-meta/competitor-analysis-phase2-enhanced.md`. Penalty never fires. Scoped to the real report's
Early Warning uploads (Pontiac 12-09, Ford NASCAR 12-08, Chevrolet NASCAR 12-07, Dodge NASCAR
12-06, Iconic Cars vs Concepts 12-05, Fast & Furious Chargers 12-03) → **Pontiac / Ford / Chevrolet /
Dodge** would be penalised.

### Defect 6 — Generator cannot reach the pages + model mis-match
Real `script_generator.read_series_page()` calls:
| Candidate | Generator result | File actually read |
|---|---|---|
| Porsche 911 / 718 Cayman / Boxster / Panamera / Taycan | **NO PAGE** | nested dirs unreachable |
| Ferrari 458 Italia | REACHABLE, 0 nodes | `ferrari-458-italia.md` (506 B stub), never the richer `ferrari-458.md` (2,182 B / 3 nodes / 3 HP) |
| Ferrari 488 GTB | REACHABLE, 0 nodes | **`ferrari-308-gtb.md` — WRONG CAR** (Production 1973–1994, Engine 3.0L turbo) |
| Ferrari F40 | REACHABLE, 0 nodes | `ferrari-f40.md` (510 B stub) |

## NEW DEFECT 19 — `wiki/generations/` gained nodes but the layer is still effectively empty
72 `.md` files, **19 nodes total** (up from 3). All nodes live in the McLaren P1 set. Every other
generation page remains a ~400 B stub. A "✅ Wiki Ready" badge on a series page says nothing about
whether a generation page exists to be written back to.

## Script-ready pool across the whole candidate table
`wiki/series/` = 139 files · 25 with nodes · **43 flat (generator-reachable) · 10 of those 43 with
nodes**:
```
mclaren/mclaren-evolution-full.md        22 nodes / 0 HP
tesla/tesla-models.md                    18 nodes / 0 HP   (parser reads 0 — 🅿️ #N: format)
ktm/xbow-series.md                       11 nodes / 10 HP
mercedes-amg/mercedes-racing-top10.md    10 nodes / 10 HP
mclaren/mclaren-720s.md                   5 nodes / 0 HP
aston-martin/aston-martin-dbs.md         3 nodes / 0 HP
ferrari/ferrari-458.md                    3 nodes / 3 HP
mclaren-p1/mclaren-p1-p12.md              3 nodes / 0 HP
aston-martin/aston-martin-db5.md         2 nodes / 0 HP
mclaren/mclaren-650s.md                   1 node  / 0 HP
```
**Zero** of the script's raw Top 8 is script-ready today.

## 2026-12-10 Corrected Top 8
(RSS v3 real trend + strict model-level news + LIVE/cache blue ocean + rglob wiki gate +
model-specific keyword does not boost siblings)

| # | Topic | Score | Model news | Wiki (rglob) | Generator |
|---|-------|-------|-----------|------|-----------|
| 1 | Porsche 911 | 59.5 | 2 | `porsche/911/911.md` 4 nodes / 2 HP | NO PAGE |
| 2 | Mercedes AMG GT | 56.2 | 2 | `mercedes-amg/amg_gt/amg_gt.md` (1,722 B / 4 nodes) — **false-negative in script** | NO PAGE |
| 3 | Mercedes AMG One | 49.2 | 1 | none | NO PAGE |
| 4 | Tesla Model 3 | 46.5 | 0 | `tesla/tesla-models.md` 18 nodes (parser reads 0) | reachable, degraded |
| 5 | Porsche Boxster | 44.0 | 1 | `porsche/boxster/boxster.md` 0 nodes | NO PAGE |
| 6 | Porsche Panamera | 44.0 | 1 | `porsche/panamera/panamera.md` 4 nodes | NO PAGE |
| 7 | Mazda RX-7 | 42.8 | 0 | `mazda/rx-7/rx-7.md` 4 nodes | NO PAGE |
| 8 | Mercedes AMG A45 / C63 / E63 / G-Wagon / SLS | 42.2 each | 0 | none | NO PAGE |

Just outside: Aston Martin DB11 / DB9 / DBS / One-77 / Valkyrie / Vantage 40.0 each (deep blue ocean,
live count = 1) · Bugatti Bolide / Centodieci 40.0 (live count = 2).

## Structurally invisible stories (repeat pattern)
- **2028 Mercedes-AMG C53 EV** — 2 of 20 headlines (brief #13 HWA AMG Hammer 789 HP, brief #18 Motor1
  Black Series teaser) + **highest live trend of the day** (Mercedes AMG 57, vel 2.00x, 47 sources,
  28 recent articles) — but `BRAND_SERIES['Mercedes']` = ['AMG GT','AMG A45','C63 AMG','E63 AMG',
  'SLS AMG','G-Wagon','AMG One'] has **no C53**. It only leaks in via the word "AMG".
- **Singer one-off 911 "Jasmine"** (brief #10) — real Singer 911, not in `BRAND_SERIES`.
- **HWA Mercedes-Benz AMG Hammer 789 HP restomod** (brief #13) — a distinct model, not in `BRAND_SERIES`.
- **Mazda CX-50 Hybrid** (brief #12) — `BRAND_SERIES['Mazda']` has CX-50.
- **Alpine electric A110 vs Ferrari** (brief #11) — Alpine absent from `BRAND_SERIES` entirely.

## Military/Utility theme — best blue ocean re-confirmed (cache has viewCount today)
| Theme | Competitor shorts | Viral (>1M) | Top views | Our wiki |
|---|---|---|---|---|
| **Military/Utility** | **158** | **53** | **56.6M** | **0 pages, 0 nodes** |
| JDM | 109 | 29 | 11.8M | 31 pages / 6 with nodes |
| German | 99 | 36 | 122.3M | 20 pages / 6 with nodes |
| Italian | 24 | 7 | 4.1M | 52 pages / 5 with nodes |
| British | 14 | 3 | 3.8M | 18 pages / 2 with nodes |

Top military viral: Scania Trucks Evolution (56.6M) · Mercedes Military Trucks Evolution (40.5M) ·
British Armored Cars Evolution (21.6M) · German Tanks Transformation (18.9M) · John Deere Tractor
Evolution (12.8M) · GAZ Volga Evolution (11.7M). Maps to `#militaryvehicles` (3.36× viral lift).
Competitor's last military upload was 2026-10-21 → **49-day attention vacuum**.

## Pre-Delivery Checklist
- [x] Freshness stamp present (2026-12-10 11:03 HKT)
- [x] YouTube API verified — HTTP 200, zero 429
- [x] Scores are not all identical / not all zero
- [x] Every "⚠️ No Wiki" entry manually verified with rglob + generator probe
- [x] Wiki data errors re-checked (911 page says Production 1950–2053, truth Sept 1964–present)
- [x] Blue ocean recomputed from LIVE table + cache fallback
- [x] Trend recomputed from RSS v3 real table
- [x] News recounted at model level
- [x] Production code NOT modified
- [x] wiki/log.md appended (`[TOPIC-V2-AUDIT]` 11:23, race check passed, read-back verified)

## Audit Artifacts
- `agent-meta/topic_priority_audit3_2026-12-10.py` — corrected scoring (final)
- `agent-meta/topic_priority_verify_top8_2026-12-10.py` — manual wiki + generator + YT 429 probe
- `agent-meta/topic_priority_theme_probe_2026-12-10.py` — competitor theme cross-tab + 488 mis-match trace
- `agent-meta/topic_priority_log_append3_2026-12-10.py` — race-checked log append
