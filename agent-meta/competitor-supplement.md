# 🔬 Competitor Report — Operator Supplement (rolling, overwritten each run)

**Last updated:** 2026-11-07 09:05 HKT
**Source run:** `daily_competitor_report_v2.py` LIVE (exit 0, attempt 1, YouTube Data API v3)
**Primary report:** `agent-meta/competitor-analysis-phase2-enhanced.md` (1,577B @ 09:04)
**Cache:** `agent-meta/competitor-cache.json` (200,630B @ 09:04, 876 videos total)

This file carries findings that the script's automated tables **cannot** produce.
Read alongside the primary report — do not treat the script's brand table as complete.

---

## 0. Today's snapshot (2026-11-07)

| Channel | Subs | Shorts | Long-form | Total | Viral (shorts) | New uploads 7d |
|---------|------|--------|-----------|-------|---------------|----------------|
| @kizzombie | 1,030,000 | 658 | 113 | 771 | 210 | 4 (0 new viral) |
| @motomorfosis | 267,000 | 80 | 25 | 105 | 5 | 1 (0 new viral) |

Day-over-day: @kizzombie +1 short (Rocket Bunny Builds, 11-06, 29s, 30,279 views), subs flat.
@motomorfosis subs +1,000, 0 new shorts counted (see §3), 1 real upload (11-05).

Report table today: 5× HIGH (Bugatti / McLaren / Aston Martin / Maserati / Bentley)
+ 2× MEDIUM (Ferrari / Rolls-Royce) + 7× CROWDED (Porsche / Lamborghini / BMW / Mercedes / Nissan /
Toyota / Honda). **Porsche flipped MEDIUM → CROWDED** (kizzombie keyword count 4 → 5).

@kizzombie last-7d uploads: Rocket Bunny Builds 11-06 (29s, 30,279) · Porsche Motorsport 8 Racing
Legends 11-05 (27s, 105,563) · 5 Kei Car Conversions 11-02 (29s, 151,616) · Nürburgring Lap Times
10-31 (36s, 139,913). Total 427,371 views / 4 uploads.

---

## 1. ⚠️ Report defect: brand table counts `is_short` only

`daily_competitor_report_v2.py::brand_count()` (line ~215–240) receives the **shorts-only** list
(`kiz_shorts` / `moto_shorts`) and ignores every long-form upload.

**Consequence (re-verified from today's cache, 2026-11-07):** 3 of the 5 "🌊🌊 HIGH" blue-ocean
labels are misleading — the topic has already been executed at scale:

| Brand | Report label | Reality (verified, cache 2026-11-07) | Verdict |
|-------|--------------|--------------------------------------|---------|
| Bugatti | 🌊🌊 HIGH (kiz 1 / moto 1) | kiz *Bugatti Evolution (1898–2026)* 121s long-form → **52,545,547**; kiz *11 Forgotten Bugatti Concepts* 39s short → **1,443,243** | proven, NOT blue ocean |
| McLaren | 🌊🌊 HIGH (0 / 1) | kiz *McLaren Evolution (1969–2025)* 60s long-form → **7,102,306** | proven in long-form; Short slot open |
| Aston Martin | 🌊🌊 HIGH (1 / 0) | kiz *Aston Martin DB Evolution (DB1→DB12)* 60s long-form → **1,128,538**; only kiz short is 2023 20s → 16,925 | proven in long-form; Short slot open |
| Maserati | 🌊🌊 HIGH (1 / 0) | kiz *Maserati Quattroporte Evolution (1963–2023)* **47s SHORT** → **4,075,809** | proven short hit, NOT blue ocean |
| Bentley | 🌊🌊 HIGH (1 / 0) | kiz 2023 20s *Bentley evolution* → **11,510**, no moto coverage | ✅ **only genuine gap** |

**Corrected reading:** for Bugatti / McLaren / Aston Martin / Maserati the open opportunity is
**format**, not topic — proven demand exists, winning executions are 47–121s. Only Bentley (plus
the untouched list in §5) is an unmined topic. Rolls-Royce is already labelled MEDIUM by the
script and that is correct: kiz *Rolls-Royce "Silver" Evolution (1907–2002)* **54s short** →
**3,782,391** is a proven short hit.

**Fix (needs boss approval — scoring-code change):** pass all videos to `brand_count()`, report
`all` + `shorts_only` columns separately.

---

## 2. 📈 Duration remains the dominant view driver

@kizzombie, last 30 days (n=23 uploads, **36,363,416** total views):

| Duration bucket | Uploads | Avg views | Total | Share of views |
|-----------------|---------|-----------|-------|----------------|
| ≤35s (classic Short) | 18 | 433,613 | 7,805,044 | 21.5% |
| 36–60s | 2 | 651,186 | 1,302,373 | 3.6% |
| >120s (long-form) | **3** | **9,085,333** | **27,255,999** | **75.0%** |

Top-3 long-form: *Fastest Production Cars (1886–2026)* 166s → 17,723,471 ·
*World Land Speed Record Cars (1898–2026)* 174s → 8,994,293 · *Before the Model T (1805–1908)*
145s → 538,235.

@motomorfosis, last 30 days (n=11, 6,852,553 views): **36–60s bucket = 10 uploads / 6,775,268
views = 98.9%**; 61–120s = 1 upload / 77,285.

**Implication:** CarMotion's "56–60s optimal" rule matches @motomorfosis, not @kizzombie's current
top performer. A 2–3 min "complete history (1886–2026)" timeline compilation is the single
strongest view magnet observed on either channel this month (avg ~9.1M vs ~434k for ≤35s).

---

## 3. 🐞 `is_short` flag is unreliable for @motomorfosis

Their 55–60s uploads are frequently flagged `is_short=False` and therefore vanish from the
report's "New Shorts"/viral counters:

- *BMW vs Mercedes-Benz: Two Grilles, Two Legacies* 60s → 5,126,555 (is_short=False)
- *Honda vs Yamaha Through the Decades (1950–2026)* 60s → 1,277,436 (is_short=False)
- *Suzuki vs Kawasaki: The 300 km/h Speed War!* 60s, 2026-11-05 → 115,549 (is_short=False)

Today's report therefore shows @motomorfosis **"New Shorts 7d = 0"** while they did upload on
11-05. Do not read moto's "80 shorts" as their true cadence.

---

## 4. 🏆 Format signatures that are working (last 30d, both channels)

| Format | Channel | Evidence |
|--------|---------|----------|
| Long-form timeline compilation (>120s) | kiz | 3 uploads, avg 9,085,333 |
| Brand-vs-brand head-to-head (60s) | moto | BMW vs Mercedes 5,126,555; Honda vs Yamaha 1,277,436 |
| "Top N / ranked list" (≤35s) | kiz | 5 Iconic Rocket Bunny Builds 30,279; Nürburgring 11 Cars 139,913; Ford Mustang 7 Builds 302,622 |
| Oddball conversions (Kei, cabover→long-nose) | kiz | Kei Car Conversions 151,616; Cabover-to-Long-Nose 804,518 |
| Record-holders / extremes | kiz | VW Record Holders 1,673,453; Peugeot Record Holders 553,866 |
| Motorsport roundup | kiz | Porsche Motorsport 8 Racing Legends 105,563 (newest, 11-05) |

Cadence: @kizzombie ~0.87 uploads/day vs @motomorfosis ~0.35/day — kiz publishes ~2.5× more.

---

## 5. 🌊 Genuinely untouched brands (fresh scan, 876 cached videos, 2026-11-07)

Zero title mentions on either channel:

`Abarth, Alpina, Alpine, Apollo, Ariel, Auburn, Bizzarrini, Brabus, Caterham, Checker, Dacia,
Daihatsu, DeLorean, Delage, Delahaye, Duesenberg, Facel Vega, Genesis, Gumpert, HSV, Hennessey,
Holden, Infiniti, Kaiser, Lucid, Morgan, Nash, Noble, Panoz, RUF, Rambler, Rimac, Simca, Singer,
Trabant, Vector, Wartburg, Wiesmann, Yugo, Zastava, Zenvo` (40 brands)

Low (1–2 mentions): De Tomaso, Facel, Hudson, Isuzu, Maybach, Packard, Pagani, SSC, Saleen, Skoda,
Tesla, Willys, Acura, Datsun, Koenigsegg, Lada, Lexus, Oldsmobile, Studebaker, Tatra.

Caveat: "zero mentions" ≠ proven demand — these are unmined, not validated.

---

## 6. 🐞 `topic_priority_v2.py::get_wiki_coverage()` — 6th false-negative confirmation

Re-verified by direct `ls` on 2026-11-07:

| Candidate | Report (11-05/11-06) | Manual verify | Verdict |
|-----------|----------------------|---------------|---------|
| Lamborghini Gallardo | ⚠️ No Wiki | `wiki/series/lamborghini/gallardo/` exists | **FALSE NEGATIVE** |
| Lamborghini Diablo | ⚠️ No Wiki | `wiki/series/lamborghini/diablo/` exists | **FALSE NEGATIVE** |
| Mercedes AMG GT | ⚠️ No Wiki | `wiki/series/mercedes-amg/amg_gt/amg_gt.md` exists | **FALSE NEGATIVE** |
| Lamborghini Murcielago | ⚠️ No Wiki | stored under typo slug `wiki/series/lamborghini/murcilago/` (missing "e") | **TYPO SLUG — rename candidate** |
| Huracan / Aventador / C63 / E63 | ⚠️ No Wiki | 0 files | true gap |

`wiki/series/lamborghini/` contains exactly: 400_gt, countach, diablo, espada, gallardo, islero,
**murcilago**, urus — no `murcielago`. Root cause unchanged: `brand_dir.glob('*.md')` (top-level
only) against a subfolder-structured wiki; Ferrari passes only because it stores flat files.
Fixes (rename typo slug, `glob`→`rglob`) need boss approval — scoring/data changes.

---

## 7. Unchanged / awaiting boss decision

1. `brand_count()` shorts-only counting (§1) — scoring code change.
2. `get_wiki_coverage()` glob bug + `murcilago` typo (§6) — scoring code + data move.
3. Length strategy: add a 2–3 min compilation format, or stay 56–60s? (§2) — content strategy call.
