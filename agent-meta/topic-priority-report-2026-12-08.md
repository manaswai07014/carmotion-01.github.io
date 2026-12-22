# Topic Priority V2 — Operator Audit Report (2026-12-08)

**Cron job:** `Daily Topic Priority Report` (id `fec17b8749a1`, `deliver: "origin"` = Context B)
**Agent did NOT send Telegram** — final response auto-delivered by system.

---

## 1. Execution Status

| Item | Value |
|---|---|
| Script | `.venv/bin/python3 scripts/topic_priority_v2.py --save` |
| Exit code | **0** (clean) |
| Interpreter | `/home/hermes/car-evolution-project/.venv/bin/python3` (venv, not bare python3) |
| Report written | `exports/topic-priority/priority-2026-12-08.md` (5,874 B) |
| Mirror | `exports/topic-priority/latest-report.md` (5,874 B) |
| Pre-run mtime | 2026-12-07 11:02:27 |
| Post-run mtime | **2026-12-08 11:02:18** → fresh write confirmed |
| YouTube API | **53/53 queries HTTP 200, ZERO 429** (quota not exhausted) |
| Trend source | `agent-meta/trend-report.md` (2026-12-08 07:25) — pytrends main + TRUE RSS v3 read-only probe |
| News source | `agent-meta/daily-brief.md` (2026-12-08 07:06, 13 feeds, 20 items) |
| Competitor source | `agent-meta/competitor-analysis-phase2-enhanced.md` (2026-12-08 09:05, API LIVE) |
| Cache | `agent-meta/competitor-cache.json` (2026-12-08T09:05:38, 902 shorts) |

**Production code was NOT modified.** All corrections were computed read-only in
`agent-meta/topic_priority_audit_2026-12-08.py`.

---

## 2. Script's Raw Top 8 (as delivered by production code)

All 5 Ferrari models tie at **76.4** (Trend +22.4 / YT +25 / News +14 / Blue +15 / Recency +0),
then 3 Lamborghini models tie at **63.4** (Trend +9.4 / YT +25 / News +14 / Blue +15 / Recency +0).

| # | Topic | Script score | Script wiki badge |
|---|---|---|---|
| 1 | Ferrari 458 Italia | 76.4 | ✅ Wiki Ready |
| 2 | Ferrari 488 GTB | 76.4 | ⚠️ No Wiki |
| 3 | Ferrari F40 | 76.4 | ✅ Wiki Ready |
| 4 | Ferrari LaFerrari | 76.4 | ✅ Wiki Ready |
| 5 | Ferrari 812 Superfast | 76.4 | ✅ Wiki Ready |
| 6 | Lamborghini Huracan | 63.4 | ⚠️ No Wiki |
| 7 | Lamborghini Aventador | 63.4 | ⚠️ No Wiki |
| 8 | Lamborghini Gallardo | 63.4 | ⚠️ No Wiki |

Script's Wiki Gaps section recommends `auto_wiki_ingestion.py --brand Ferrari` and
`--brand Lamborghini`. **Both are guaranteed no-ops** — see D6/NEW-DEFECT-15 below.

---

## 3. Eight Confirmed Defects (9th consecutive run with defects)

### D1 — Trend basis MIXED + last-write-wins
Production `load_trend_report()` regex `\*\*(.+?)\*\*.*?[—\-]\s+score:\s*(\d+)` matches only the
pytrends "Top 5 Keywords" section, then the RSS-v3 appendix overwrites some entries.

Measured production dict: `{Lamborghini: 27, Ferrari: 64, JDM: 52, Mercedes AMG: 46,
Porsche 911: 40, hypercar: 35, Nissan GT-R: 29, Toyota Supra: 27, Tesla Model 3: 27}`
(9 keywords; 7 of 16 real RSS-v3 keywords invisible).

True RSS v3 All Keywords (12 measured): hypercar 35 (1.36x, 42 src) · Nissan GT-R 29 (2.00x, 37) ·
Lamborghini 27 (1.80x, 41) · Toyota Supra 27 (1.76x, 41) · Tesla Model 3 27 (0.87x, 43) ·
GR Supra 27 (2.00x, 42) · Porsche 911 25 (0.72x, 32) · BMW M3 23 (0.93x, 35) ·
Mercedes AMG 23 (0.89x, 38) · drift car 22 (1.61x, 58) · Ferrari 20 (0.50x, 48) · Honda NSX 20 (0.30x, 41).

**Ferrari's 64 is a pytrends placeholder-era figure; the true RSS-v3 Ferrari = 20 (velocity 0.50x, falling).**
A brand keyword then propagates to all models of that brand, so Ferrari 64 gave all 5 Ferrari
models an identical 22.4 points.

### D2 — News is BRAND-level, not model-level
`model_lower in item.lower() or brand_lower in item.lower()`

Script claims "Hot news: 2 articles" for every Ferrari AND every Lamborghini model.
Strict model-level recount over today's 20 brief items: **only 1 model-level hit exists across
the entire 121-model pool** — Porsche Carrera GT (brief #20, Michael Schumacher's Carrera GT).
Everything else was brand-level:
- Ferrari +7 each ← brief #1 ("McLaren's next Ferrari-fighting supercar") + brief #18 (Ferrari Purosangue police car)
- Lamborghini +7 each ← brief #12 (Estoque) + brief #14 (manual transmission revival)
- McLaren +7 each ← brief #1 + brief #8 (Gordon Murray S1 legal action)
- Porsche +7 each ← brief #20 (Carrera GT, NOT 911)

### D3 — Blue Ocean uses a 2026-04-29 hardcode
LIVE table (09:05, API LIVE): bugatti 2 · mclaren 1 · aston martin 1 · maserati 1 · bentley 1 ·
rolls-royce 3 · ferrari 6 · porsche 6 · lamborghini 6 · bmw 29 · mercedes 34 · nissan 25 ·
honda 30 · toyota 48.
Hardcode says ferrari/porsche/lamborghini = 4 → **false +15** for all three (production gave
Blue Ocean +15 where truth is +10 for 6 shorts). `audi`, `tesla`, `ford`, `mazda`, `volkswagen`
have no live row; cache fallback yields audi 10, tesla 1, ford 55, mazda 8, vw 16.

### D4 — Wiki gate flat-glob vs 139 rglob files
`brand_dir.glob('*.md')` → 32 series. Real `rglob` → **139 .md files, only 25 carry nodes
(114 stubs = 82%)**.
Script's 3 "No Wiki" entries: Ferrari 488 GTB = **true gap**; Lamborghini Huracan = **true gap**;
Lamborghini Gallardo = **FALSE NEGATIVE** (`wiki/series/lamborghini/gallardo/gallardo.md` exists,
401 B, 0 nodes — a stub, so it is useless anyway).
Script also MISSES pages that exist: Porsche 911 (1,786 B), Porsche Panamera (1,644 B),
Honda NSX (1,516 B), Tesla `tesla-models.md` (10,132 B / 18 nodes).

### D5 — Recency penalty dead (phantom path)
`exports/competitor/latest-report.md` → **exists = False**. Real path is
`agent-meta/competitor-analysis-phase2-enhanced.md`. Penalty never fires.
Scoped to the real report's Early Warning uploads (Dodge 12-06, Chevrolet in NASCAR 12-07,
Iconic Cars vs Concepts 12-05, Fast & Furious Chargers 12-03) → only **Chevrolet / Dodge**
would be penalised, neither of which reaches the Top 8.

### D6 — Candidate pool truncation + **NEW** dedup collapse
Production `expand_candidates()` truncates to `BRAND_SERIES[bkey][:5]` and dedups on
`model.lower().split()[0]`. Measured pool: **42 candidates vs a real 121**.
**79 models are silently dropped**, including:
- `Tesla Model 3 / Model X / Model Y / Cybertruck / Plaid` — all collapse into one
  `('tesla','model')` key, so only Model S survives. **This is why Tesla Model 3 (today's
  strongest live model-level trend keyword, RSS-v3 27) cannot appear in the ranking at all.**
- Honda NSX, McLaren 675LT / P1 / Artura / Senna / F1, Bugatti Tourbillon / Centodieci,
  Porsche 918 Spyder / Carrera GT / 959, Nissan GT-R R34 / R33 / R32, Dodge Viper / Charger,
  Chevrolet Corvette / Camaro, Ford Mustang / GT / F-150, Koenigsegg Jesko, Aston Martin Vanquish-class.

### D7 — Generator reachability + HP unusable
`script_generator.read_series_page()` over the full 121-model pool: **16 reachable, 0 with
usable HP**. Only **McLaren 720S** parses nodes (5), and **all 5 HP fields are `?`**.
Live dry-run output for McLaren 720S: `"It packed 4.0L twin-turbo with ? hp HP"` and
`"And then came ? in 2017–2023"`. Worse, the hook reads **755HP** — the known defect-11
citation-title steal (the page's reference list cites a *McLaren 765LT* article titled
"…bows with 755 horsepower"). Official 720S = **720 PS / 530 kW / 710 hp**.

### D8 — script_generator cannot parse the Tesla node format
`wiki/series/tesla/tesla-models.md` (10,132 B) contains **18 fully-populated nodes with real HP**
(Model S Plaid 1,020 hp · Model 3 Performance 450 hp · Model X Plaid 1,020 hp ·
Cybertruck Cyberbeast 845 hp …) in the `🅿️ #N:` format. `read_series_page()` returns **0 nodes**
for every Tesla model. Live dry-run for Tesla Model 3 produces the degraded output:
`"It packed  into a design that turned heads everywhere"` (empty HP) and
`"a screaming engine"` (fabricated filler). **This is the single biggest missed opportunity
today: the best blue-ocean brand with complete HP data is unreachable by the generator.**

### NEW DEFECT 17 — Wiki-gate "✅ Wiki Ready" does not mean script-ready
The script's ✅ badge only checks file existence. Verified by live dry-run:
- Ferrari 458 Italia → reads the 506 B **empty stub** `ferrari-458-italia.md` → 0 nodes, yet the
  produced script looks acceptable only because the generator's Wikipedia scrape fallback fills
  "2011–2015, 465 HP, 4.0L" — and 4.0L is **wrong** (truth 4.5L F136 V8).
- Bugatti Chiron → 497 B stub, 0 nodes; script says **"2016–2024, 1479 HP, 4.0L"** — the
  1479 hp figure is scraped live from Wikipedia (correct), but **4.0L is wrong** (truth 8.0L W16).
- Porsche 911 → `porsche/911/911.md` has 0 parseable nodes and its own data is wrong
  (Production 1950–2053; truth Sept 1964–present).

### NEW DEFECT 18 — Brand-keyword trend propagation is unconstrained
The production code applies a brand-level trend keyword to **every** model of that brand. With
`BRAND_SERIES` truncating to 5 models, a brand keyword silently decides the fate of 5 candidates.
For Tesla this turned today's #1 real signal (RSS-v3 "Tesla Model 3" = 27) into a generic
"Tesla" entry that could never be attributed to Model 3.

### NEW DEFECT 19 — `--brand` ingestion recommendation is a guaranteed no-op
`auto_wiki_ingestion.brand_exists()` is **folder-based** (`wiki/brands/<slug>/` dir).
Verified today: Ferrari **True**, Lamborghini **True**, Porsche **True**, McLaren **True**,
Bugatti **True**, Tesla **True**. Every one of the script's Wiki-Gaps recommendations
(`--brand Ferrari`, `--brand Lamborghini`) hits the **permanent idle trap** and does nothing.
`wiki/series/<brand>/<model>/` must be hand-built instead.

---

## 4. Corrected Top 8 (read-only recomputation, all 8 defects fixed)

| # | Topic | Score | Model news | Trend (true RSS v3) | Blue Ocean | Wiki (rglob) | Generator |
|---|---|---|---|---|---|---|---|
| 1 | **Tesla Model 3** | **54.5** | 0 | 27 (0.87x, 43 src) | 1 short (cache) | `tesla/tesla-models.md` 10,132 B / **18 nodes w/ real HP** | reachable, **parses 0 nodes** ⚠️ |
| 2 | **Bugatti Centodieci** | 45.0 | 0 | — | 2 shorts (LIVE) | 522 B / 0 nodes | reachable, 0 nodes |
| 3 | **Bugatti Chiron** | 45.0 | 0 | — | 2 shorts (LIVE) | 497 B / 0 nodes | reachable, 0 nodes |
| 4 | **Bugatti Divo** | 45.0 | 0 | — | 2 shorts (LIVE) | none | not reachable |
| 5 | **Bugatti Tourbillon** | 45.0 | 0 | — | 2 shorts (LIVE) | none | not reachable |
| 6 | **Bugatti Veyron** | 45.0 | 0 | — | 2 shorts (LIVE) | 497 B / 0 nodes | reachable, 0 nodes |
| 7 | **McLaren 570S** | 45.0 | 0 | — | **1 short (LIVE)** | none | not reachable |
| 8 | **McLaren 600LT** | 45.0 | 0 | — | **1 short (LIVE)** | none | not reachable |

Ties at 45.0 continue: McLaren 675LT (28,065 YT), McLaren 720S, McLaren P1 (1,000,000 YT),
Tesla Cybertruck.

**True wiki gaps inside the corrected Top 8:** Bugatti Divo, Bugatti Tourbillon,
McLaren 570S, McLaren 600LT (and 675LT / P1 / Tesla Cybertruck on the tie line).
Pages that exist but are 0-node stubs: Bugatti Centodieci / Chiron / Veyron.

**The single highest-value find today:** Tesla Model 3 — the true #1 model-level trend
(RSS-v3 "Tesla Model 3" = 27, 43 distinct sources), the deepest blue ocean (1 competitor short
across 902 cached shorts vs Ferrari 10 / Lamborghini 9 / Porsche 6), 1,000,000 YouTube search
results, and a wiki page with **18 nodes carrying real HP** — but the candidate pool drops
Model 3 entirely (D6) and the generator cannot parse its node format (D8).

---

## 5. Structurally Invisible Stories (real news today, unreachable by the candidate table)

### Ford closes its last German plant — verified 5 independent sources
- **Ford official press release (SEC EDGAR exhibit, 2026-12-01)**: "Ford to End Vehicle Production at
  Cologne Niehl in June 2028"; ~2,300 positions affected; component manufacturing continues;
  $45M Merkenich campus redevelopment; Ford's 100-year German history.
- **AP News**: ends production at the historic factory that built the Model A.
- **Bloomberg**: ~$2B previously spent converting the plant into an EV hub; reversal after
  volatile EV demand + Chinese competition.
- **AFP**: Cologne plant ceases car-making by June 2028; "sustained losses".
- **NYT**: ~2,300 jobs cut in Germany.
Brief #2 = MotorTrend on the same story. Brief #5/#6 = the separate
**704,000-unit Ford recall (Bronco Sport / Escape, exhaust leaks, two deaths)**
(MotorTrend + ArsTechnica). Brief #17 = Ford recalling 56K Explorer police cars + Transit vans.
`BRAND_SERIES['Ford']` has only Mustang / GT / F-150 / Focus RS / Fiesta ST, and
`wiki/series/ford/` **does not exist** → cannot enter the ranking.

### McLaren McL 820 — 750S successor, V8 dropped for hybrid V6
- **Car and Driver (2026-12-03)**: McL 820 HD = 750S replacement, hybridised twin-turbo 3.0 L V-6,
  809 hp, 0–60 in 2.9 s, 3,085 lb, 2027 reveal.
- **evo (2026-12-02)**: 3.0 L twin-turbo V6, 809 bhp, 590 lb ft, 1,395 kg dry, conventional
  hybrid (no plug-in charging), "the end of the 4.0L twin-turbo V8" that ran from MP4-12C,
  plus an HD variant.
- **Motors Magazine (2026-12-02)** + **Hagerty Media (2026-12-04)** + **Motor1**: same figures.
Brief #1 (Evo) is this story — the **#1 headline of the day**. `BRAND_SERIES['McLaren']` has no
McL 820 / 750S, and `wiki/series/mclaren/` holds only 650s / 720s / evolution-full.

### Other invisible stories
- **Lamborghini Estoque** (brief #12, TheDrive) — the sedan that never happened, and how it led to Urus.
- **Ford recall wave** (briefs #5/#6/#15/#17) — 4 separate Ford stories, zero Ford candidate slots.
- **Kaiser Darrin** (brief #10, TheDrive) — 1954 hidden-door sports car, 74 years ago.
- **TVR Sagaris** (brief #19) — the last TVR ever made.
- **hypercar** = RSS-v3 **#1 at 35 (1.36x, 42 src)** → maps to no `BRAND_SERIES` key at all,
  becomes a synthetic `('Hypercar','Generic')` candidate with no wiki and no blue-ocean data.

---

## 6. Theme Blue-Ocean Scan (competitor cache, 902 shorts)

⚠️ **Every entry in today's cache has `viewCount = 0`** (902/902), so **only short counts are
usable — do not quote view rankings from this cache.**

| Theme | Competitor shorts | Wiki coverage | Note |
|---|---|---|---|
| truck | 75 | ford 0 · dodge 0 · gmc 0 · volvo 0 · scania 0 · iveco 0 · mack 0 | blue ocean, zero material |
| military | 65 | ford 0 · dodge 0 · hummer 0 · jeep 0 · land-rover 0 | maps to `#militaryvehicles` (3.36x viral lift) |
| muscle | 55 | dodge 0 · chevrolet 8 files (1 with nodes) | Ford Mustang / Dodge Viper / Charger missing |
| suv | 12 | land-rover 0 · jeep 0 · hummer 0 | Unimog / Ramcharger examples already live |
| nascar | 8 | chevrolet 8 files (1 with nodes) | Chevrolet/Dodge in NASCAR just uploaded (12-06/12-07) |
| electric | 3 | tesla 1 file (1 with nodes) | Tesla best blue ocean but generator can't parse it |
| hypercar | 3 | bugatti 5 files (0 with nodes) | matches Bugatti's LIVE 2 shorts |

**Military/truck remains the biggest material gap** (65 + 75 competitor shorts, 0 wiki pages for
ford / dodge / hummer / jeep / land-rover / volvo / scania / iveco / mack) and maps naturally to
`#militaryvehicles` (3.36x viral lift). But there is **no script-ready pipeline** for it today.

---

## 7. Pre-Delivery Checklist

- [x] Freshness stamp present (2026-12-08 11:02 HKT, LIVE)
- [x] YouTube API verified **HTTP 200 on 53/53 queries, zero 429**
- [x] Scores are sane and differentiated after correction
- [ ] ❌ **Top pick has ✅ Wiki** — FAILS. Tesla Model 3 has a populated 18-node page but the
      generator parses 0 of them; Bugatti Centodieci/Chiron/Veyron pages are 0-node stubs.
- [x] Report written and mtime-verified (`priority-2026-12-08.md`, 5,874 B, 11:02:18)
- [x] Every "No Wiki" badge manually verified against `wiki/series/` via rglob
- [x] News hits recounted with word boundaries; brand-level false positives listed
- [x] Blue ocean recomputed from the LIVE table + word-boundary cache scan
- [x] Recency scoped to Early Warning uploads only
- [x] `brand_exists()` probed — all recommended `--brand` ingestions confirmed no-ops
- [x] Generator probed live (dry-run, no `--save`) for every top candidate
- [x] Headline stories cross-verified against ≥4 independent sources each

---

## 8. Log / Side-Effect Notes

- `wiki/log.md` was written to by the **production script** itself at 11:02 (`[TOPIC-V2]`) and by
  the **5 dry-run generator probes** at 11:37–11:38 (`[SCRIPT]` lines for Ferrari 458 Italia,
  Ferrari F40, Tesla Model 3, Bugatti Chiron, McLaren 720S) — known defect 16: dry-run still logs.
- **No export was created**: `wiki/generations/` contents unchanged (verified by listing).
- No production source file, wiki page, or DB row was modified by this audit.
- No operator `[TOPIC-V2-AUDIT]` line was appended to `wiki/log.md` this run — the 11:37–11:38
  dry-run writes landed <1 minute before the audit append, so per the concurrent-write-race
  doctrine the append was skipped and recorded here instead.

---

## 9. Actionable Next Steps (boss decides — nothing auto-executed)

1. **Fix `script_generator._parse_series_page()` to understand the `🅿️ #N:` format.** This single
   change unlocks Tesla Model 3 / Model S / Model X / Cybertruck / Roadster — 18 nodes with real
   HP, today's #1 corrected topic, deepest blue ocean. Highest impact / lowest effort.
2. **Fix `expand_candidates()` dedup key** from `model.lower().split()[0]` to the full model name,
   and drop the `[:5]` truncation → restores 79 dropped models (Tesla Model 3/X/Y/Cybertruck,
   Honda NSX, McLaren P1, Bugatti Tourbillon, Porsche 918 Spyder, Nissan GT-R R34, Ford Mustang…),
   and lets a model-qualified trend keyword ("Tesla Model 3") reach the right candidate.
3. **Fix `get_wiki_coverage()`** `glob` → `rglob` and count nodes in all three formats, then gate
   on "nodes > 0 AND usable HP" instead of file existence.
4. **Fix `load_competitor_gaps()`** to parse the live table and drop the 2026-04-29 hardcode.
5. **Fix `load_trend_report()`** to read the RSS-v3 All Keywords section and keep the pytrends and
   RSS-v3 tables separate (no last-write-wins).
6. **Add `McL 820` and `750S` to `BRAND_SERIES['McLaren']`; add Ford's real line-up** — the two
   biggest real news stories today are both structurally invisible.
7. **Consider a military/truck brand seed** (ford / dodge / hummer / jeep / land-rover / volvo) —
   140 competitor shorts, zero wiki material, `#militaryvehicles` = 3.36x.

All 7 items above require boss approval before any production-code change.
