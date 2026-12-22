# Topic Priority V2 — Audit Report (2026-12-01)

**Cron job:** `Daily Topic Priority Report` (id `fec17b8749a1`, deliver `origin` = Context B)
**Script:** `scripts/topic_priority_v2.py --save` → exit 0
**Output:** `exports/topic-priority/priority-2026-12-01.md` (5729 B, mtime 11:02:14) + `latest-report.md`
**Pre-run baseline:** `latest-report.md` mtime 2026-11-30 11:02:15 → post-run 2026-12-01 11:02:14 ✅ fresh write confirmed
**YouTube API:** LIVE, HTTP 200, no 429 (`Porsche Boxster evolution` = 568,877 / `McLaren 720S evolution` = 661,567)
**Production code:** NOT modified. All corrections below are read-only recomputation.

---

## 1. Script's raw Top 8 (as delivered by the script)

| # | Topic | Score | Wiki gate (script) | Script's claimed reasons |
|---|-------|-------|--------------------|--------------------------|
| 1-5 | Porsche 911 / 718 Cayman / Boxster / Panamera / Taycan | 68.8 each | ⚠️ No Wiki (all 5) | Trend 25/100, YT 25, News 3 articles, Blue Ocean 4 |
| 6 | Tesla Roadster | 65.1 | ⚠️ No Wiki | Trend 46/100, YT 25, News 2, Gap 8 |
| 7 | Tesla Model S | 58.1 | ✅ Wiki Ready | Trend 46/100, YT 25, News 1, Gap 8 |
| 8 | BMW M3 | 56.0 | ⚠️ No Wiki | Trend 40/100, YT 25, News 2, Gap 18 |

Script's Wiki Gaps section tells the boss to run `auto_wiki_ingestion.py --brand Porsche` for all 5 Porsche entries.

---

## 2. Six confirmed defects (all re-measured today, production code untouched)

### Defect 1 — Trend basis MIXED + last-write-wins
`load_trend_report()` regex `\*\*(.+?)\*\*.*?[—\-]\s+score:\s*(\d+)` matches BOTH the pytrends "Top 5" section AND the RSS-v3 "Top 5 (RSS v3)" section. Later section overwrites earlier:

- Production dict (8 keys): `{'JDM': 53, 'Mercedes AMG': 21, 'BMW M3': 40, 'Ferrari': 21, 'Lamborghini': 33, 'Tesla Model 3': 46, 'hypercar': 37, 'Porsche 911': 25}`
- `Ferrari` 35 → 21 overwritten · `Mercedes AMG` 46 → 21 overwritten
- RSS v3 real top: **Tesla Model 3 46** (vel 2.00x, 32 src) · **hypercar 37** (1.24x, 56 src) · Porsche 911 25 (0.85x, 30 src)
- `expand_candidates()` applies a **brand-level** keyword to **all 5 models** of that brand → `Porsche 911` (=25) gives 718 Cayman / Boxster / Panamera / Taycan the identical 8.8 trend points.

### Defect 2 — News is BRAND-level substring, not model-level
`score_candidate()`: `model_lower in item.lower() or brand_lower in item.lower()`.

Strict word-boundary + shared-code-token (`718` = Boxster code, not Cayman) recount on today's 20 brief items:

| Model | Script claimed | Actual model-level | Actual brand-only |
|-------|---------------|--------------------|------------------|
| Porsche Boxster | 3 | **2** ✅ (#2 ArsTechnica, #4 Evo — both 718 Boxster EV prototype) | 1 |
| Porsche 911 | 3 | **1** ✅ (#8 Evo GT3 review) | 2 |
| Porsche 718 Cayman | 3 | **0** | 2 |
| Porsche Panamera | 3 | **0** | 3 |
| Porsche Taycan | 3 | **0** | 3 |
| BMW M3 | 2 | **1** ✅ (#5 Evo F80 review) | 1 |
| Tesla Model S | 1 | **0** (brand-only = #16 Tesla Canada EV quota) | 1 |
| Tesla Roadster | 2 | **0** (its only hit was #2 ArsTechnica via "roadster" — a Porsche article) | 1 |
| All 5 Ferrari models | 2 each | **0** each (brand-only = #6 Ford GT41 Ferrari rivalry) | 1 |

### Defect 3 — Blue ocean uses stale hardcoded counts
Live table (`agent-meta/competitor-analysis-phase2-enhanced.md`, mtime 09:02:30, API LIVE):

| Brand | Live (kizzombie + motomorfosis) | Hardcoded | Impact |
|-------|-------------------------------|-----------|--------|
| porsche | 6 | 4 | false +15 → should be +10 |
| ferrari | 6 | 4 | false +15 → should be +10 |
| lamborghini | 6 | 4 | false +15 → should be +10 |
| bmw | 29 | 18 | false +10 → should be +3 |
| mercedes | 34 | 16 | false +10 → should be +3 |
| nissan | 25 | 10 | false +10 → should be +3 |
| toyota | 48 | 20 | false +10 → should be +3 |
| honda | 30 | 12 | false +10 → should be +3 |
| audi / tesla / ford / mazda | **no live row** | 8 / 8 / 14 / 6 | truth = UNKNOWN, script treats as a number |

### Defect 4 — Wiki gate false-negative: ALL 5 "No Wiki" Porsche entries are FALSE NEGATIVES
`get_wiki_coverage()` uses `brand_dir.glob('*.md')` (flat) vs 139 files under `rglob`.

| Script said | Actual file | Size | Nodes |
|-------------|-------------|------|-------|
| Porsche 911 — No Wiki | `wiki/series/porsche/911/911.md` | 1786 B | **4** |
| Porsche 718 Cayman — No Wiki | `wiki/series/porsche/cayman/cayman.md` + `cayman_gt4/cayman_gt4.md` | 434 B + 442 B | 0 + 0 |
| Porsche Boxster — No Wiki | `wiki/series/porsche/boxster/boxster.md` | 436 B | 0 |
| Porsche Panamera — No Wiki | `wiki/series/porsche/panamera/panamera.md` | 1644 B | **4** |
| Porsche Taycan — No Wiki | `wiki/series/porsche/taycan/taycan.md` | 422 B | 0 |

**DO NOT run `auto_wiki_ingestion.py --brand Porsche`** — pages exist and the script is in permanent idle trap (confirmed again by today's 10:12 AUTO-INGEST run).

### Defect 5 — Recency penalty dead
`get_recent_topics()` reads `exports/competitor/latest-report.md` → **does not exist** (empty dir). Real path is `agent-meta/competitor-analysis-phase2-enhanced.md`. The −10 penalty has never fired. The report header and Data Sources section print this phantom path.

### Defect 6 — Generator cannot reach nested pages + wrong-car mis-match
`script_generator.read_series_page(brand, model)` also uses flat `glob('*.md')`:

- **NO PAGE** for all 5 Porsche models, BMW M3 (no `wiki/series/bmw/`), Mercedes AMG GT, Honda NSX, Nissan GT-R, Toyota Supra
- `Ferrari 488 GTB` → reads **`ferrari-308-gtb.md`** (Production 1973–1994, engine 3.0L twin-turbo) — **wrong car**
- `Ferrari 458 Italia` → reads the empty 506 B stub `ferrari-458-italia.md`, never the richer 2182 B / 3-node `ferrari-458.md`
- `Ferrari LaFerrari` → Production 2025–present, engine 2022L, source → Ferrari_F80 — all wrong

---

## 3. Corrected Top 8 — RSS v3 real-trend basis

| # | Topic | Corrected score | Model news | Live gap | Wiki page | Generator |
|---|-------|-----------------|------------|----------|-----------|-----------|
| 1 | Porsche Boxster | **57.8** | 2 ✅ | 6 | `porsche/boxster/boxster.md` (0 nodes) | NO PAGE |
| 2 | Porsche 911 | **50.8** | 1 ✅ | 6 | `porsche/911/911.md` (**4 nodes**) | NO PAGE |
| 3 | McLaren 720S | 45.0 | 0 | 1 | `mclaren/mclaren-720s.md` (**5 nodes**) | ✅ reachable — but all 5 HP = `?` |
| 4 | McLaren 570S | 45.0 | 0 | 1 | none | NO PAGE |
| 5 | McLaren 600LT | 45.0 | 0 | 1 | none | NO PAGE |
| 6 | Bugatti Veyron | 45.0 | 0 | 2 | `bugatti/bugatti-veyron.md` (0 nodes) | ✅ reachable — 0 nodes |
| 7 | Bugatti Chiron | 45.0 | 0 | 2 | `bugatti/bugatti-chiron.md` (0 nodes) | ✅ reachable — 0 nodes |
| 8 | Bugatti Divo | 45.0 | 0 | 2 | none | NO PAGE |

Just outside (9-14): Porsche 718 Cayman 43.8 · Ferrari 458 Italia 42.4 · Ferrari 488 GTB 42.4 · Ferrari F40 42.4 · BMW M3 42.0 · Lamborghini Huracan 42.0

## 3b. Corrected Top 8 — Google Trends API (live) basis

1. Porsche Boxster 56.4 · 2. Porsche 911 49.4 · 3. BMW M3 49.0 · 4. Ferrari 458 Italia 47.2 · 5. Ferrari 488 GTB 47.2 · 6. Ferrari F40 47.2 · 7. Lamborghini Huracan 46.5 · 8. Lamborghini Aventador 46.5

## 3c. Script score → corrected score (RSS v3 basis)

| Topic | Script | Corrected | Delta |
|-------|--------|-----------|-------|
| Porsche 911 | 68.8 | 50.8 | −18.0 |
| Porsche 718 Cayman | 68.8 | 43.8 | −25.0 |
| Porsche Boxster | 68.8 | 57.8 | −11.0 |
| Tesla Roadster | 65.1 | 41.1 | −24.0 |
| Tesla Model S | 58.1 | 41.1 | −17.0 |
| BMW M3 | 56.0 | 42.0 | −14.0 |
| Ferrari 458 Italia | 54.4 | 42.4 | −12.0 |
| Ferrari 488 GTB | 54.4 | 42.4 | −12.0 |

---

## 4. Script-ready test — the honest answer

Of **41** production candidates, exactly **1** can produce nodes: **McLaren 720S** (`mclaren-720s.md`, 5 nodes).

But all 5 nodes are unusable:
```
node 1: ('2017–2023', '?', '? hp', '4.0L twin-turbo', 'Generation 720S Spider')
node 2: ('2017–2023', '?', '? hp', '4.0L twin-turbo', 'Generation 720S MSO')
node 3: ('2017–2023', '?', '? hp', '4.0L twin-turbo', 'Generation 720S Le')
node 4: ('2017–2023', '?', '? hp', '4.0L twin-turbo', 'Generation 720S GT3')
node 5: ('2017–2023', '?', '? hp', '4.0L twin-turbo', 'Generation 720S GT3X')
```
Production = `?–present`. Every HP, torque, 0-100, top speed, weight field is `?`.

## 5. Wiki layer maturity (139 series pages)

- 139 total `.md` · **115 stubs (<900 B) = 82%** · **23 with real nodes = 16%** · 53 with numeric HP = 38% · median 425 B
- Only 8 files ≥ 1500 B
- Implausible Production years on many pages: 911 = 1950–2053 · Boxster = 1950–2052 · Panamera = 1955–2056 · Taycan = 1988–2044 · GT-R = 1955–2059 · NSX = 1980–2026 · AMG GT = 1950–2051 · LaFerrari = 2025–present / 2022L / src=F80 (truth: 2013–2015, 6.3L V12) · F40 = 1987–1996 (truth: 1987–1992)

## 6. True wiki gaps (24 among 52 probed models)

Tesla Roadster · Tesla Model 3 · BMW M3 / M4 / M5 / M8 / i8 · McLaren 570S / 600LT / 675LT / F1 · Bugatti Divo / Tourbillon · Ferrari 488 GTB · Lamborghini Huracan / Aventador / Murcielago · Mercedes C63 AMG / E63 AMG / SLS AMG · Audi R8 / TT / RS6 · Ford GT41

**Correction note:** my first audit pass wrongly flagged Porsche 718 Cayman and Nissan GT-R R35 as gaps (numeric-code filter too strict). Direct directory listing confirmed both have pages (`porsche/cayman/cayman.md`, `nissan/gt-r/gt-r.md` 1561 B / 4 nodes) → both removed from the gap list. Correction appended to `wiki/log.md`.

## 7. Structurally invisible story — Ford GT41 Hypercar

**Cannot appear in the candidate table at all.** `BRAND_SERIES['Ford']` = `['Mustang', 'GT', 'F-150', 'Focus RS', 'Fiesta ST']` — no GT41. `wiki/series/ford/` **does not exist**.

Signals today:
- **2 model-level news articles** in the brief: #6 MotorTrend "Ford's New GT41 Hypercar Revives Its Le Mans Rivalry With Ferrari" · #7 ArsTechnica "Ford unveils the GT41 as it hopes to win Le Mans again"
- RSS-v3 keyword `hypercar` = **37**, velocity **1.24x**, **56 distinct publishers**, 18 articles in 24h (2nd strongest signal of the day, behind only Tesla Model 3)
- Synthetic candidate `('Hypercar', 'Generic', 37)` is created but has no brand/model meaning

**Cross-verified specs** (fordracing.com official press release + MotorTrend + ArsTechnica + RACER + RaceTech Magazine):
- LMDh Hypercar, ORECA spec chassis · 5.4L naturally aspirated Coyote-derived V8 + 67 hp hybrid = **671 hp combined**
- Mid-engine RWD · 7-speed Xtrac sequential · 1,060 mm max height → named **GT41** (GT40 was 40 in tall)
- Unveiled **2026-11-26 at Ford Field, Detroit** (Thanksgiving Day, Lions vs Bears) · testing livery in Ford blue with US flag / bald eagle / Spirit of Detroit easter eggs
- Racing debut **2027 FIA WEC Qatar opener, 2027-03-27** · 24h Le Mans **2027-06-09..13**
- Ford's first outright Le Mans win since 1969; GT40 won 1966-69

## 8. Competitor theme analysis (from `agent-meta/competitor-cache.json`, mtime 09:02:30 — zero API quota)

| Theme | kizzombie | motomorfosis | Total | Our wiki pages | With nodes | Verdict |
|-------|-----------|-------------|-------|----------------|------------|---------|
| **Military/Utility** | 82 shorts / 35 viral / top **56,631,176** | 3 shorts | 85 | **0** | 0 | 🔥 **Highest-value blue ocean** — competitor-proven viral + zero material. Maps to `#militaryvehicles` (3.36x viral lift) |
| Motorcycle | 52 / 20 viral / top 16,333,913 | 20 / 3 | 72 | 1 | 1 | 🔥 Thin but proven (100% viral rate at @kizzombie for motorcycle) |
| American | 96 / 19 / top 6,166,385 | 4 / 1 | 100 | 9 | 1 | 🔥 Big gap — Ford/Chevy/Dodge/Tesla mostly stub |
| JDM | 92 / 30 / top 11,750,401 | 19 | 111 | 39 | 9 | ✅ Ready-ish |
| German | 85 / 35 / top 40,529,472 | 14 / 1 | 99 | 20 | 6 | ⚠️ Partial |
| British | 11 / 3 | 3 | 14 | 18 | 2 | ⚠️ Material surplus |
| Italian | 20 / 7 / top 4,080,784 | 4 | 24 | 64 | 6 | ⚠️ Material surplus (blue ocean but saturated for us) |

**7-day early warning:** @kizzombie posted only **5 shorts in 7 days**; the latest (Nissan "Record Holders", 2026-11-30, age 0.4 d) = **36,815 views**. "Record Holders" format is saturating. "Evolution" format remains the winner: **377 shorts / 114 viral / avg 1,482,847**.

---

## 9. Recommended actions (no code changed — needs boss approval)

1. **Porsche Boxster** — top corrected score (57.8), 2 real model-level news hits today (718 Boxster EV prototype), live competitor count only 6. Needs: fix generator reach (rglob) + fill the 436 B stub.
2. **Porsche 911** — 4 real nodes in `porsche/911/911.md`, but the page's Production says 1950–2053 (truth: 1963–present) and the generator can't reach the nested path.
3. **Ford GT41 Hypercar** — strongest structurally invisible story. Needs `BRAND_SERIES['Ford']` entry + `wiki/series/ford/` creation + one manual research page. Cross-verified specs already in hand.
4. **Military/Utility theme** — competitor-proven (85 shorts, 35 viral, 56.6M top) with **0** wiki pages. Highest-leverage build-out; maps to `#militaryvehicles` (3.36x).
5. **Production-code fixes awaiting approval:** (a) `get_wiki_coverage()` glob → rglob; (b) `score_candidate()` word-boundary model-level news; (c) `load_competitor_gaps()` parse live table, drop hardcode; (d) `load_trend_report()` pick one basis consistently; (e) `get_recent_topics()` fix phantom path; (f) `script_generator.read_series_page()` rglob + exact-path priority + require model token in filename.

## Audit artifacts

- `agent-meta/audit_topic_priority_2026-12-01.py` — news recount + wiki gate + generator probe
- `agent-meta/audit_corrected_ranking_2026-12-01.py` — corrected scoring (RSS v3 + API bases)
- `agent-meta/audit_generator_probe_2026-12-01.py` — generator structure probe + wiki maturity census
- `agent-meta/audit_verify_2026-12-01.py` — HP/data-error checks + competitor theme + YT quota
- `agent-meta/audit_spotcheck_2026-12-01.py` — candidate-table / Ford GT41 absence check
- `agent-meta/audit_finalize_2026-12-01.py` + `audit_correction_2026-12-01.py` — wiki gate + log appends
- `agent-meta/corrected-ranking-2026-12-01.json` — full 41-candidate corrected ranking
