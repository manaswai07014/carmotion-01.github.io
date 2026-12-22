# Topic Priority V2 — Audit Report (2026-11-30)

**Run:** `scripts/topic_priority_v2.py --save` @ 2026-11-30 11:02 HKT, exit 0
**Output:** `exports/topic-priority/priority-2026-11-30.md` + `latest-report.md` (both 5773 B, mtime 11:02:15)
**Delivery:** Context B (`deliver: origin` in `~/.hermes/cron/jobs.json`, job `fec17b8749a1`) — no manual Telegram send
**Production code modified:** NO (scoring/parsing changes need boss approval)

---

## A. Script's Raw Top 8 (as delivered by the script)

| # | Topic | Score | Wiki flag | Script claims |
|---|-------|-------|-----------|----------------|
| 1 | Porsche 911 | 61.7 | ⚠️ No Wiki | Trend 22 · YT 1,000,000 · News 2 · Gap 4 |
| 2 | Porsche 718 Cayman | 61.7 | ⚠️ No Wiki | same |
| 3 | Porsche Boxster | 61.7 | ⚠️ No Wiki | same |
| 4 | Porsche Panamera | 61.7 | ⚠️ No Wiki | same |
| 5 | Porsche Taycan | 61.7 | ⚠️ No Wiki | same |
| 6 | Ferrari 458 Italia | 59.2 | ✅ Wiki Ready | Trend 35 · YT 561,289 · News 1 · Gap 4 |
| 7 | Ferrari 488 GTB | 59.2 | ⚠️ No Wiki | Trend 35 · YT 912,419 · News 1 · Gap 4 |
| 8 | Ferrari F40 | 59.2 | ✅ Wiki Ready | Trend 35 · YT 1,000,000 · News 1 · Gap 4 |

The script's "Wiki Gaps" section tells the boss to run `auto_wiki_ingestion.py --brand Porsche` for all 5 Porsche entries.

---

## B. Six Confirmed Defects (all re-measured today, read-only)

### 1. Trend basis MIXED + last-write-wins
`load_trend_report()` requires `**name** — score: N`. It matches only the **Top 5 Keywords** section (5 keywords) and the **RSS v3 真實 Top 5** section (5 more) = 9 entries. Last-write-wins overwrites:
- `Ferrari` 35 (Trends API) → 0 (RSS v3)
- `BMW M3` 38 → 38 (same)
- `Porsche 911` 20 (Trends API) → 22 (RSS v3)

Production then applies a **brand-level** keyword to **all 5 models** of that brand → `Porsche 911` (=22) gives 718 Cayman / Boxster / Panamera / Taycan the identical 7.7 trend points. Measured mixed table:
`{'JDM': 48, 'Mercedes AMG': 44, 'BMW M3': 38, 'Ferrari': 35, 'Lamborghini': 33, 'Nissan GT-R': 26, 'GTR R35': 23, 'hypercar': 23, 'Porsche 911': 22}` (n=9)

### 2. News is BRAND-level, not model-level
`score_candidate()` uses `model_lower in item.lower() or brand_lower in item.lower()` (raw substring, no word boundary).
Strict word-boundary + shared-code recount (production's `load_daily_news()` parse, 20 items):
- Porsche 911 → **0** model hits (2 brand-only hits, both are 718 Boxster articles)
- Porsche 718 Cayman → **0** (the `718` token belongs to Boxster)
- Porsche Boxster → **2** ✅ (ArsTechnica + Evo — both 718 Boxster EV prototype)
- Porsche Panamera → **0** (same 2 brand-only articles)
- Porsche Taycan → **0** (same 2 brand-only articles)
- Ferrari 458 Italia / 488 GTB / F40 / LaFerrari / 812 Superfast → **0** each (1 brand-only hit: Ford GT41 article)
- BMW M3 → **1** ✅ (Evo F80 review)

Script claims News +14 (2 articles) for all 5 Porsche models and +7 for all 5 Ferrari models. Only Boxster and BMW M3 have real model-level news.

### 3. Blue Ocean uses stale hardcoded counts
`load_competitor_gaps()` keeps `KNOWN_COUNTS` (2026-04-29) as fallback-first. Live table today (`agent-meta/competitor-analysis-phase2-enhanced.md`, mtime 09:03, API LIVE):

| Brand | hardcode | LIVE (kizzombie + motomorfosis) | scoring impact |
|-------|----------|----------------------------------|----------------|
| ferrari | 4 | 6 | false +15 → should be +10 |
| porsche | 4 | 6 | false +15 → should be +10 |
| lamborghini | 4 | 6 | false +15 → should be +10 |
| bmw | 18 | 29 | false +10 → should be +3 |
| mercedes | 16 | 34 | false +10 → should be +3 |
| mclaren | 1 | 1 | ok |
| bugatti | 2 | 2 | ok |
| audi / tesla / ford / volkswagen | 8 / 8 / 14 / 15 | **no live row** | script treats as a number; truth = UNKNOWN |

### 4. Wiki gate false-negative (`get_wiki_coverage()` flat `glob`)
Uses `brand_dir.glob('*.md')` (top-level only) while series pages are nested. Measured: flat-glob = 32 entries, rglob = 139 files.

**All 5 "No Wiki" Porsche entries in the script's Top 8 are FALSE NEGATIVES** — manually verified:
- `wiki/series/porsche/911/911.md` — 1786 B, 4 nodes
- `wiki/series/porsche/cayman/cayman.md` — 434 B, 0 nodes (+ `cayman_gt4/cayman_gt4.md`)
- `wiki/series/porsche/boxster/boxster.md` — 436 B, 0 nodes
- `wiki/series/porsche/panamera/panamera.md` — 1644 B, 4 nodes
- `wiki/series/porsche/taycan/taycan.md` — 422 B, 0 nodes

⇒ **Do NOT run `auto_wiki_ingestion.py --brand Porsche`** for these — the pages exist and ingestion is a no-op (permanent idle trap, confirmed again by the 10:12 AUTO-INGEST run).

### 5. Recency penalty is dead (phantom path)
`get_recent_topics()` reads `exports/competitor/latest-report.md` → **exists = False** (verified). The real output is `agent-meta/competitor-analysis-phase2-enhanced.md`. ⇒ `recent=[]`, the −10 penalty never fires. The report header and Data Sources section print this phantom path too.

### 6. Generator cannot reach the pages + model mis-match
`script_generator.read_series_page()` uses `series_dir.glob('*.md')` (flat) and substring token matching. Traced probe (monkeypatched `Path.read_text` to record actual file reads):

| Candidate | Generator result | File actually read |
|-----------|------------------|--------------------|
| Porsche 911 | NO_PAGE | — (page exists at `911/911.md`) |
| Porsche 718 Cayman | NO_PAGE | — (page exists at `cayman/cayman.md`) |
| Porsche Boxster | NO_PAGE | — (page exists at `boxster/boxster.md`) |
| Porsche Panamera | NO_PAGE | — (page exists at `panamera/panamera.md`) |
| Porsche Taycan | NO_PAGE | — (page exists at `taycan/taycan.md`) |
| Ferrari 458 Italia | PAGE, 0 nodes | `ferrari-458-italia.md` (506 B **empty stub**) — the richer `ferrari-458.md` (2182 B, 3 nodes) is never read |
| **Ferrari 488 GTB** | PAGE, 0 nodes | **`ferrari-308-gtb.md` — prod 1973–1994, engine 3.0L turbo** (WRONG CAR; truth = 2015–2020, 3.9L V8) |
| Ferrari F40 | PAGE, 0 nodes | `ferrari-f40.md` (510 B) |
| Ferrari LaFerrari | PAGE, 0 nodes | `ferrari-laferrari.md` (509 B) — prod 2025–present, engine 2022L, source → Ferrari_F80 (all wrong) |
| BMW M3 | NO_PAGE | — (no `wiki/series/bmw/` at all) |

**Script-ready across the whole 41-candidate pool: exactly 1** — `McLaren 720S` (`mclaren-720s.md`, 5 nodes) — but **all 5 HP fields are `?`**, so HP data is unusable.

---

## C. Wiki data errors found (do not ship scripts from these)

| Page | What it says | Truth |
|------|---------------|-------|
| `ferrari/ferrari-laferrari.md` | Production 2025–present, Engine 2022L, Source → Ferrari_F80 | 2013–2015, 6.3L V12 |
| `ferrari/ferrari-f40.md` | Production 1987–1996 | 1987–1992 |
| `porsche/911/911.md` | Production 1950–2053 | 1963–present |
| `porsche/boxster/boxster.md` | Production 1950–2052 | 1996–present |
| `porsche/taycan/taycan.md` | Production 1988–2044 | 2018–present |
| `porsche/panamera/panamera.md` | Production 1955–2056 | 2009–present |
| `nissan/gt-r/gt-r.md` | Production 1955–2059 | 2007–present |
| `honda/nsx/nsx.md` | Production 1980–2026 | 1990–present |
| `mclaren/mclaren-720s.md` | Production ?–present, 5/5 HP `?` | needs official 720S HP (728 PS) |

**Wiki layer census:** 139 `.md` files in `wiki/series/` — **116 (83%) are zero-node or <900 B stubs**; only 23 pages carry nodes.

---

## D. Structurally invisible story (§9)

**Ford GT41 Hypercar** — today's strongest news story, yet it cannot appear in the candidate table at all:
- 3 dedicated articles in today's brief (#12 MotorTrend, #13, #14) + RSS-v3 keyword `hypercar` = 23 (68 distinct publishers)
- `BRAND_SERIES['Ford']` has no GT41 entry (only Mustang / GT / F-150 / Focus RS / Fiesta ST)
- `wiki/series/ford/` does not exist
- `hypercar` becomes a synthetic candidate `('Hypercar', 'Generic', 23)` — a dead end
- Ford live competitor count = 47 (from the 09:03 competitor report — Ford absent from the brand table shown but present in cache)

Cross-verified against 5 independent sources (FIA WEC official, Motorsport Magazine, 24h-lemans.com official, Ars Technica, Motor1): LMDh Hypercar, 5.4L naturally-aspirated Coyote-derived V8 + hybrid, ORECA chassis, 41 inches tall (GT40 was 40), unveiled at Ford Field Detroit on Thanksgiving Day, debut 2027 FIA WEC Qatar opener, Le Mans 9–13 June 2027.

---

## E. YouTube API status
Direct probe today (HTTP code checked for 429 specifically): **HTTP 200**, `totalResults` = 1,000,000 for both `Porsche 911 evolution` and `BMW M3 evolution`. Quota NOT exhausted. All Top candidates cap at the 25-point maximum (`0.02 × total`, ≥1250 total = max), so the exact totals do not change any ordering.

---

## F. Corrected Top 8 (RSS v3 trend + strict model news + live blue ocean + rglob wiki)

| # | Topic | Score | Model news | Wiki (rglob) | Generator |
|---|-------|-------|-----------|--------------|-----------|
| 1 | Porsche Boxster | 56.7 | 2 (ArsTechnica + Evo, 718 Boxster EV prototype) | `boxster/boxster.md` 436 B, 0 nodes | NO_PAGE |
| 2 | Bugatti Chiron | 48.5 | 0 | `bugatti-chiron.md` 497 B, 0 nodes | PAGE, 0 nodes |
| 3 | Bugatti Divo | 48.5 | 0 | none | NO_PAGE |
| 4 | Bugatti Veyron | 48.5 | 0 | `bugatti-veyron.md` 497 B, 0 nodes | PAGE, 0 nodes |
| 5 | McLaren 570S | 48.5 | 0 | none | NO_PAGE |
| 6 | McLaren 600LT | 48.5 | 0 | none | NO_PAGE |
| 7 | McLaren 720S | 48.5 | 0 | `mclaren-720s.md` 3347 B, 5 nodes (HP all `?`) | PAGE, 5 nodes — **only script-reachable page in the pool** |
| 8 | BMW M3 | 48.3 | 1 (Evo F80 review) | none (no `wiki/series/bmw/`) | NO_PAGE |

Just outside: Porsche 718 Cayman / 911 / Panamera / Taycan 42.7 · Lamborghini Aventador / Huracan 42.0 · Nissan GT-R R35 37.1 · Honda NSX 35.7 · Mercedes AMG GT 35.7 · Toyota Supra 35.4 · Ferrari 458 Italia / 488 GTB / 812 Superfast / F40 / LaFerrari 35.0

---

## G. Recommendations for the boss

1. **Porsche Boxster (718 Boxster EV prototype)** — the only candidate with real same-day model-level news AND the highest corrected score. 2 independent sources (ArsTechnica + Evo) both drove the EV prototype. But `boxster/boxster.md` is a 436 B stub with 0 nodes and wrong production years → needs a wiki research pass before scripting.
2. **Ford GT41 Hypercar** — today's actual news leader, but structurally invisible to the pipeline. Needs a new candidate entry + `wiki/series/ford/`. This is the one topic that needs a code/table change (boss approval).
3. **McLaren 720S** — only generator-reachable page in the entire 41-candidate pool (5 nodes), but every HP field is `?` → fill in official 728 PS before scripting.
4. **BMW M3** — RSS v3 #1 keyword (38, 36 publishers, velocity 1.94x) + 1 model-level article, but no `wiki/series/bmw/` at all and blue ocean is saturated (29 competitor shorts → +3).
5. **Do NOT** run `auto_wiki_ingestion.py --brand Porsche` for the 5 Porsche entries — pages already exist (false negatives) and the script is in permanent idle trap.
6. **Do NOT** script `Ferrari 488 GTB` — the generator reads `ferrari-308-gtb.md` and would ship 1973–1994 / 3.0L turbo data for a 2015–2020 car.

---

## H. Audit artifacts

- `agent-meta/topic-priority-audit-2026-11-30.py` — raw audit probes
- `agent-meta/topic-priority-audit2-2026-11-30.py` — wiki tree census + generator trace
- `agent-meta/topic-priority-final-2026-11-30.py` — corrected ranking computation
- `agent-meta/topic-priority-census-2026-11-30.py` — stub census + candidate tables
- `agent-meta/topic-priority-verify-2026-11-30.py` — manual No-Wiki verification
