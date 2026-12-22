#!/usr/bin/env python3
"""Topic Priority V2 — delivery report writer — 2026-12-11.

Writes agent-meta/topic-priority-report-2026-12-11.md with the operator-verified
Top 8 (corrected ranking + script's raw ranking + defects + readiness).
Read-before-write guard: if the target already has substantive content, this
writes to a dated fallback path instead of overwriting a sibling's work.
"""
from pathlib import Path

BASE = Path("/home/hermes/car-evolution-project")
AGENT = BASE / "agent-meta"
TARGET = AGENT / "topic-priority-report-2026-12-11.md"

REPORT = """# 📋 Topic Priority Report V2 — 2026-12-11 (operator-verified)

Generated: 2026-12-11 11:02 HKT (script) / 11:21 HKT (operator audit)
Source report: `exports/topic-priority/priority-2026-12-11.md` (5,639 B, mtime 11:02:24, exit 0)
Interpreter: `.venv/bin/python3 scripts/topic_priority_v2.py --save` (stdlib-only imports; no yaml dependency)
Delivery mode: `deliver: origin` (Context B) — agent does NOT send Telegram; system auto-delivers this report.

━━━━━━━━━━━━━━━━━━━━
## ✅ Corrected Top 8 (RSS-v3 model-keyword trend + strict model-level news + LIVE/cache gaps + rglob wiki + scoped recency)
━━━━━━━━━━━━━━━━━━━━

1. **Tesla Model S — 47.0**
   • Trend 0.0 | News 1 (#10 TTAC "Tesla Model S Plaid") | Blue Ocean 1 (cache) | Recency 0
   • YT search: 1,000,000 (capped) | Wikipedia: production June 2012 – May 2026
   • Wiki: `wiki/series/tesla/tesla-models.md` (10,132 B, 18 nodes in `#N:` format) — generator parses 0 nodes (format mismatch)
   • Data bug: node #2 torque says "1,050 lb-ft (1,424 Nm)"; Wikipedia says 1,050 N·m (770 lb·ft) — units swapped. HP 1,020 hp (760 kW) ✓

2. **Tesla Plaid — 47.0**
   • Same brief #10 as above. Wiki: same tesla-models.md page. No `wiki/generations/tesla/` folder → write-back would create one.

3. **Tesla Model 3 — 45.8**
   • Trend 5.8 (RSS v3 "Tesla Model 3" 23, vel 0.67x, 41 src) | News 0 | Blue Ocean 1 (cache)
   • YT search: 1,000,000 (capped) | Wikipedia: production 2017–present

4. **BMW M3 — 45.2**
   • Trend 7.2 (RSS v3 "BMW M3" 29, vel 1.47x, 31 src) | News 1 (#16 Evo, only as the C53 comparison target) | Blue Ocean 29 (LIVE, crowded)
   • YT search: 1,000,000 (capped) | No `wiki/series/bmw/` folder at all → true gap

5. **Porsche 911 — 42.5**
   • Trend 5.5 (RSS v3 "Porsche 911" 22, vel 0.44x, 26 src) | News 0 | Blue Ocean 6 (LIVE)
   • Wiki: `wiki/series/porsche/911/911.md` (1,786 B, 4 nodes) — generator NO PAGE (nested dir); 15 generation files exist under `wiki/generations/porsche/911/`
   • Data bug: prod 1950–2053 vs Wikipedia September 1964 – present; GT3 RS node 1956–2056 vs Wikipedia 2003–2005 / 2010–2019

6. **Aston Martin DB11 — 40.0**
   • Trend 0 | News 0 | Blue Ocean 1 (LIVE, deep blue ocean) | YT 57,993
   • Wiki: `wiki/series/aston-martin/` has no DB11 series page; `wiki/generations/db11.md` exists (root-level flat file)

7. **Aston Martin DB9 — 40.0**
   • Trend 0 | News 0 | Blue Ocean 1 (LIVE) | YT 95,185 | No series page, no generation file

8. **Aston Martin DBS — 40.0**
   • Trend 0 | News 0 | Blue Ocean 1 (LIVE) | YT 176,282
   • Wiki: `wiki/series/aston-martin/aston-martin-dbs.md` (2,219 B, 3 nodes) — reachable ONLY with brand slug `aston-martin` (space form = NO PAGE)
   • Data bugs: prod 2007–2015 vs Wikipedia 1967–1972; node 3 is the DBS Superleggera mislabelled "B4 GT (2017–2023)"; all 3 node HP = `?`

Just outside: Bugatti Bolide / Centodieci / Chiron / Divo / Veyron 40.0 (blue ocean 2, no trend, no news).

━━━━━━━━━━━━━━━━━━━━
## 📋 Script's raw Top 8 (as produced, for transparency)
━━━━━━━━━━━━━━━━━━━━
Ferrari 458 Italia / 488 GTB / F40 / LaFerrari / 812 Superfast (all 62.4) → Lamborghini Huracan / Aventador / Gallardo (all 62.4).
All 8 share Trend 64 + Blue Ocean 4 + News 0 + YT 25. Reported Wiki Gaps: Ferrari 488 GTB, Lamborghini Huracan/Aventador/Gallardo/Murcielago with `--brand Ferrari|Lamborghini` — **`brand_exists()` = True for both → guaranteed no-op.**

━━━━━━━━━━━━━━━━━━━━
## ⚠️ Six defects re-measured (10th consecutive run) — production code NOT modified
━━━━━━━━━━━━━━━━━━━━
1. **Trend branch ambiguity**: trend-report.md "## Data Source" = "Google Trends API (live)" (pytrends branch) → no RSS v3 section, velocity/src are placeholders (1.00x / src=0). Read-only RSS v3 probe: Mercedes AMG 47 (1.76x, 54 src) > BMW M3 29 (1.47x) > hypercar 27 > Tesla Model 3 23 (0.67x) > Porsche 911 22 (0.44x) = Nissan GT-R 22 > Toyota Supra 20; **Ferrari 0 / Lamborghini 0 / JDM 0** (55/45/46 publishers, 0 articles in 24 h). Today's trend report actively misleads for the top brands.
2. **News brand-level** (`score_candidate` line 270-271): no inflation today (brief has 0 Ferrari/Lamborghini headlines) but the logic still inflates on brand-headline days.
3. **Blue ocean stale hardcode** (2026-04-29 values): ferrari/lambda 4 vs LIVE 6/6; bmw 18 vs LIVE 29; mercedes 16 vs LIVE 34; toyota 20 vs LIVE 48; honda 12 vs LIVE 30; nissan 10 vs LIVE 25. audi/tesla/ford/mazda/vw have NO live row yet are scored as numbers.
4. **Wiki gate false-negative**: script flags Lamborghini Gallardo as "No Wiki" but `wiki/series/lamborghini/gallardo/gallardo.md` (401 B) exists. Real rglob = 139 series files / 25 with nodes / 114 stubs (82.0%).
5. **Recency penalty dead**: `exports/competitor/latest-report.md` does not exist → penalty never fires. Real path `agent-meta/competitor-analysis-phase2-enhanced.md`; Early Warning uploads would penalise only Chevrolet/Dodge/Ford/Pontiac.
6. **Generator unreachable + mis-match**: 20 of 26 probed candidates = NO PAGE. Ferrari 488 GTB → reads `ferrari-308-gtb.md` (1973–1994 / 3.0L turbo = wrong car). Ferrari 458 Italia → 506 B 0-node stub; model token `Ferrari 458` → `ferrari-458.md` = 3 nodes with HP. McLaren 720S = only 5-node page, all HP `?`. Tesla pages parse 0 nodes (`#N:` format).

New: **Defect 19** — `wiki/generations/` has only 7 brand folders + 19 root-level flat files; no tesla/aston-martin/bmw/mercedes/ferrari/lamborghini/bugatti/mclaren folder → `--save` would create a new folder, not append. **Defect 20** — Tesla Model S Plaid torque unit swap (1,050 N·m vs 1,050 lb-ft).

━━━━━━━━━━━━━━━━━━━━
## 🔴 Structurally invisible stories (today's real news that the candidate table cannot express)
━━━━━━━━━━━━━━━━━━━━
• **Mercedes-AMG C53** — 2 of 20 headlines (Evo + TopGear, "671bhp electric", fake gears) AND the #1 RSS-v3 trend (47, 1.76x, 54 src). No Wikipedia page exists, no BRAND_SERIES entry, no wiki. Mercedes blue ocean = 34 (saturated).
• **Rivian R2 / D2** — 4 of 20 headlines (lidar 2027, AI assistant, FSD, driverless D2). Wikipedia "Rivian R2" exists (April 2026–present, MY2027, 87.9 kWh) but no BRAND_SERIES entry / no wiki — the pool has no Rivian brand.
• **Lucid Gravity + Lucid Cosmos** — 2 of 20 headlines (623-mile range; pre-debut SUV). Wikipedia pages exist (Gravity 2024–present, 480–828 hp). No table entry / no wiki.
• **Dodge Challenger TRX (#9) + Dodge Neon SRT-4 (#15)** — 2 headlines, and `brand_exists('Dodge') = False` → `--brand Dodge` ingestion WOULD actually run (unique among today's candidates).
• Single-headline invisible: Mazda CX-50 (#2), Shelby Super Snake (#6, 850 HP), Kia Seltos (#14), Subaru Outback (#20), Rolls-Royce Spectre (#1, 430/485 kW).

━━━━━━━━━━━━━━━━━━━━
## 🎖 Military / Utility theme — biggest blue ocean (cache scan, 905 shorts)
━━━━━━━━━━━━━━━━━━━━
military 73 + truck 67 + motorcycle 54 title matches. kizzombie examples: "WWII Armored Cars: 8 Legends", "Armored Ambulances: 8 Battlefield Lifesavers", "WWII Military Motorcycles: 8 Legends", "Soviet Off-Road Monsters: 7 Legends", "Every MotorTrend Truck of the Year Winner (USA, 1978–2026)", "The Evolution of U.S. Mail Trucks", "Airport Fire Trucks: 8 Legends".
Our wiki coverage for scania / volvo / iveco / gmc / hummer / jeep / land-rover / ford / dodge / range-rover / volkswagen = **0 pages** (only chevrolet 8 files + mercedes-amg 4 files exist). Natural hashtag **#militaryvehicles (3.36× viral lift)**.
⚠️ Cache has **zero viewCount on all 905 entries** → shorts counts only, no view rankings.

━━━━━━━━━━━━━━━━━━━━
## 📊 Data sources + verification
━━━━━━━━━━━━━━━━━━━━
• Trend: `agent-meta/trend-report.md` (pytrends branch) + read-only RSS v3 probe (history NOT written)
• News: `agent-meta/daily-brief.md` (20 items, all parsed)
• Competitor: `agent-meta/competitor-analysis-phase2-enhanced.md` (LIVE 09:02) + `agent-meta/competitor-cache.json` (905 shorts, 09:02)
• YouTube API: **20 probe queries, all HTTP 200, 0 × 429**
• Wiki: `wiki/series/` 139 files (25 with nodes) · `wiki/brands/` 25 files · `wiki/generations/` 72 files (7 brand folders + 19 root-level) · DB: 4 brands / 9 series / 16 generations (15 published, 1 draft)
• Wikipedia cross-check via `action=query&prop=revisions` (Tesla Model S / Tesla Model 3 / Porsche 911 / Aston Martin DBS / Aston Martin DB11 / McLaren 720S / Bugatti Chiron / Ferrari 458)
• Read-only: no code / config / permission / cron / service / credential change
"""

if TARGET.exists() and TARGET.stat().st_size > 200:
    alt = AGENT / "topic-priority-report-2026-12-11-operator.md"
    alt.write_text(REPORT, encoding="utf-8")
    print(f"EXISTING CONTENT FOUND -> wrote to {alt.name} instead of overwriting {TARGET.name}")
else:
    TARGET.write_text(REPORT, encoding="utf-8")
    print(f"wrote {TARGET.name} ({TARGET.stat().st_size} B)")
