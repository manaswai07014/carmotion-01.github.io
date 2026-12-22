# Topic Priority V2 — 2026-11-20 Delivery Notes (Final)

## Execution
- Command: `.venv/bin/python3 scripts/topic_priority_v2.py --save`
- Exit code: 0
- Saved report: `exports/topic-priority/priority-2026-11-20.md` (5,755 bytes, mtime 11:03:02 HKT)
- Latest alias: `exports/topic-priority/latest-report.md`
- Inputs: trend 07:25 LIVE; daily news 07:05 LIVE (13/13 feeds, 20 items); competitor 09:01 LIVE
- YouTube API independent probe: 8/8 Top 8 production queries returned >0 results
- Delivery: origin / Context B (system auto-delivery; no direct Telegram send)

## Production script output (as generated)
1. Audi TT — 58.5
2. Tesla Model S — 56.3
3. Tesla Roadster — 56.3
4. McLaren 720S — 55.5
5. McLaren 570S — 55.5
6. McLaren 600LT — 55.5
7. Lamborghini Huracan — 55.0
8. Lamborghini Aventador — 55.0

## Defects found during delivery verification
1. News matching uses raw substring, so `Audi TT` matched the two letters "tt" inside unrelated headlines and scored 3 news hits despite zero Audi TT articles.
2. Competitor gaps are hardcoded from 2026-04-29 rather than parsed from the live competitor report. Live report has no Audi/Tesla rows and reports Lamborghini=6; production used Audi=8/Tesla=8/Lamborghini=4.
3. Wiki coverage uses `brand_dir.glob('*.md')` while series pages are nested; false-negative amber flags confirmed for Tesla Roadster, McLaren 570S, McLaren 600LT.
4. The report header points to `exports/competitor/latest-report.md`, which does not exist; the live file is `agent-meta/competitor-analysis-phase2-enhanced.md`.
5. `script_generator.py::read_series_page()` has the same flat-glob problem: a read-only probe found a page only for Tesla Model S (0 nodes parsed) and McLaren 720S (5 nodes); Tesla Roadster, McLaren 570S, McLaren 600LT return NO PAGE despite content existing in nested/combined pages.

Production scripts were not modified (scoring / parsing code changes require approval).

## Read-only corrected ranking (word-boundary news match + live competitor gaps; production candidate order preserved for ties)
1. McLaren 720S — 55.5
2. McLaren 570S — 55.5
3. McLaren 600LT — 55.5
4. Lamborghini Huracan — 50.0
5. Lamborghini Aventador — 50.0
6. Lamborghini Gallardo — 50.0
7. Lamborghini Murcielago — 50.0
8. BMW M3 — 50.0

## Production-readiness of corrected Top 8 (script_generator probe)
- Script-ready now: McLaren 720S (5 nodes parsed)
- Content exists but script_generator cannot reach it: McLaren 570S, McLaren 600LT (both in `wiki/series/mclaren/mclaren-evolution-full.md`)
- True gaps: Lamborghini Huracan, Lamborghini Aventador, BMW M3
- Gallardo / Murcielago have pages but are shallow stubs (no generations detected), so they still need research depth before scripting
