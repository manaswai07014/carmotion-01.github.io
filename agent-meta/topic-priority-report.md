# Topic Priority V2 — 2026-12-06 11:01 HKT (Audit + Delivery Notes)

**Cron job:** Daily Topic Priority Report (`fec17b8749a1`, `deliver: "origin"` = Context B → system auto-delivery, 冇自己 send Telegram)
**Script:** `.venv/bin/python3 scripts/topic_priority_v2.py --save` → exit 0
**Output:** `exports/topic-priority/priority-2026-12-06.md` (5,690B) + `exports/topic-priority/latest-report.md` (5,690B)
**mtime 雙確認:** pre-run `2026-12-05 11:02:03` → post-run `2026-12-06 11:01:32` ✅ 已更新
**Delivery:** Context B（系統自動 deliver，agent 零手動 Telegram 投遞）

---

## 執行狀態

- ✅ Script exit 0，report 寫入成功（pre/post mtime 對比確認）
- ✅ Inputs 全部今日新鮮：trend 07:22 (+07:23 RSS v3 補跑) / daily-brief 07:02（13 feeds, 20 items）/ competitor 09:01 LIVE
- ✅ YouTube API LIVE（覆算 29 個候選 query 全部 >0 results，單一 call 最慢 ~2s）
- ⚠️ Pre-Delivery Checklist 第 4 項 **FAIL** — Top pick (Lamborghini Huracan) 係 ⚠️ No Wiki
- 🔴 5 個 production defects 今日全部再實證（read-only probe，**零 mutation**）
- 📊 Trend source = **Google Trends API (live)** → velocity/src 係佔位值；已另讀 report 內 RSS v3 真數

---

## 🏆 Top 8（script 原始輸出，未修正）

1. Lamborghini Huracan — 59.6 | ⚠️ No Wiki
2. Lamborghini Aventador — 59.6 | ⚠️ No Wiki
3. Lamborghini Gallardo — 59.6 | ⚠️ No Wiki
4. Lamborghini Murcielago — 59.6 | ⚠️ No Wiki
5. Lamborghini Diablo — 59.6 | ⚠️ No Wiki
6. Tesla Model S — 58.8 | ✅ Wiki Ready
7. Tesla Roadster — 58.8 | ⚠️ No Wiki
8. Porsche 911 — 57.5 | ⚠️ No Wiki

---

## 🔴 5 個確認 defects（今日 function-level probe 實證）

### DEFECT 1 — News raw-substring 誤判 → Tesla Model S / Roadster 虛高 14 分
`score_candidate()` line 270-271 用 `model_lower in item.lower() or brand_lower in item.lower()`。
Tesla Model S 同 Tesla Roadster 今日都拿到 **+14 news（2 hits）**，但 2 篇命中全部係 **brand-level**：

- `Tesla Will Sell 'A Few' Cybercabs This Month` ← Cybercab，唔係 Model S / Roadster
- `Ford's Next-Generation Hands-Free System Could Take On Tesla FSD` ← Ford FSD，唔係 Model S / Roadster

**Word-boundary + model-specific 覆算：兩者真實 model-specific news hits = 0。修正後 -14 分。**

### DEFECT 2 — Blue Ocean 讀 2026-04-29 hardcode，唔係 live 數據
`load_competitor_gaps()` line 113-121 `KNOWN_COUNTS` 註明係 2026-04-29（211 日前）。
Live table（`agent-meta/competitor-analysis-phase2-enhanced.md`，今日 09:01）實測 delta：

- lamborghini: script 4 → LIVE **6**（script 派 +15 Blue Ocean，真值應 +10，**高估 5 分** × 5 個候選）
- porsche: script 4 → LIVE **6**（同樣高估 5 分）
- bmw: script 18 → LIVE 29（script +10，真值 +3，高估 7 分）
- mercedes: script 16 → LIVE 34（script +10，真值 +3，高估 7 分）

**更正後 Lamborghini 5 個候選全部由 59.6 → 54.6。**

### DEFECT 3 — Wiki gate flat-glob 假 gap（systematic）
`get_wiki_coverage()` line 148 用 `brand_dir.glob('*.md')`，但 wiki 用 nested subfolder。實測 flat-glob = **32 entries**，rglob 實際 = **139 files**（低估 107 個）。

今日確認假 gap：**Lamborghini Gallardo / Diablo**（`wiki/series/lamborghini/{gallardo,diablo}/*.md` 真實存在）、**Porsche 911**（`wiki/series/porsche/911/911.md` 1,786B + 4 nodes）。

**但 8/8 候選 script_generator `read_series_page()` probe 結果：**

| 候選 | read_series_page() | 實況 |
|-------|--------------------|------|
| Lamborghini Huracan | NO PAGE | nested folder 根本唔存在 → **真 gap** |
| Lamborghini Aventador | NO PAGE | nested folder 根本唔存在 → **真 gap** |
| Lamborghini Gallardo | NO PAGE | 頁面存在（401B）但 generator 搵唔到（flat-glob） |
| Lamborghini Murcielago | NO PAGE | 頁面存在（417B）但 generator 搵唔到 |
| Lamborghini Diablo | NO PAGE | 頁面存在（403B）但 generator 搵唔到 |
| Tesla Model S | READABLE, **0 nodes** | wiki/series/tesla/tesla-models.md 有 18 個 🅿️ node，但係全車系頁，唔係 Model S 專頁 |
| Tesla Roadster | NO PAGE | 同一頁有 Roadster node（#17/#18），generator 搵唔到 |
| Porsche 911 | NO PAGE | 頁面存在（1,786B, 4 nodes）但 generator 搵唔到 |

**結論：今日 corrected Top 8 冇一個可以直接跑 `script_generator.py` 出片。**

### DEFECT 4 — script_generator Wikipedia HP extraction 對今日候選全數失效
`generate_script()` line 231 regex `(\d{3,4})\s*(?:brake\s*)?horsepower`。實測 8 個候選 Wikipedia HTML：

- Lamborghini Huracan：regex hits = **0**（頁面用 "610 PS" / "602 hp; 610 PS" 格式）→ hp=None
- Aventador / Gallardo / Murcielago / Diablo / Tesla Model S / Tesla Roadster：regex hits = **0**
- Porsche 911：hits = 530（唯一成功，但呢個係 911 Turbo 3.0 舊數，唔係 series HP）

dry-run `generate_script()` 實測輸出：Huracan hp=None / Aventador hp=None / Gallardo hp=None / Model S hp=None / 911 hp=530（錯車）。
所有 Top 8 產出嘅 script 都係 **0 nodes + HP 空缺**。

### DEFECT 5 — Recency penalty 永遠係 0（phantom path）
`get_recent_topics()` line 329 讀 `exports/competitor/latest-report.md` → **目錄係空嘅，檔案不存在**（`ls` 確認）→ `recent=[]` → -10 penalty 從不生效。
Report header + Data Sources 段亦印錯 source path。

---

## ✅ 修正後 Top 8（read-only 覆算，production code 未改）

覆算基準：LIVE Blue Ocean（kiz+moto 今日 table）+ pytrends 主表 brand trend / RSS v3 model trend + model-specific news + rglob wiki 覆蓋 + 內容實質檢查。

| # | 候選 | 覆算分 | Trend | YT | News(model) | Blue(LIVE) | Wiki 實況 | 對手 cache 直接命中 |
|---|------|--------|-------|----|-------------|------------|----------|---------------------|
| 1 | Lamborghini Huracan | 54.6 | 56 | 1,000,000 | 0 | +10 (gap 6) | ❌ 真 gap | **0（藍海）** |
| 2 | Lamborghini Aventador | 54.6 | 56 | 1,000,000 | 0 | +10 (gap 6) | ❌ 真 gap | **0（藍海）** |
| 3 | Lamborghini Gallardo | 54.6 | 56 | 675,651 | 0 | +10 (gap 6) | ⚠️ 401B 空殼 | **0（藍海）** |
| 4 | Lamborghini Murcielago | 54.6 | 56 | 954,850 | 0 | +10 (gap 6) | ⚠️ 417B 空殼 | **0（藍海）** |
| 5 | Lamborghini Diablo | 54.6 | 56 | 814,219 | 0 | +10 (gap 6) | ⚠️ 403B 空殼 | **0（藍海）** |
| 6 | Ferrari 458 Italia | 54.2 | 55 | 559,567 | 0 | +10 (gap 6) | ⚠️ 506B 空殼 | **0（藍海）** |
| 7 | Ferrari 488 GTB | 54.2 | 55 | 700,885 | 0 | +10 (gap 6) | ❌ 真 gap | **0（藍海）** |
| 8 | Ferrari F40 | 54.2 | 55 | 1,000,000 | 0 | +10 (gap 6) | ⚠️ 510B 空殼 | 1（56,368 views） |

**Script 榜單入面跌出嘅：** Tesla Model S（覆算 #24，43.4）／Tesla Roadster（#25，43.4）／Porsche 911（#13，52.5）。
**原因：** Tesla 兩款 news 分係 brand 假陽性（-14）+ Blue Ocean hardcode 4→8（-5）；Porsche 911 對手已有 2 條直接 short。

---

## ⚠️ Wiki 覆蓋 false-negative 警報（人手 verify）

script 報「⚠️ No Wiki」但頁面真實存在：
- ✅ `wiki/series/lamborghini/gallardo/gallardo.md`（401B）— script 誤報
- ✅ `wiki/series/lamborghini/diablo/diablo.md`（403B）— script 誤報
- ✅ `wiki/series/lamborghini/murcilago/murcilago.md`（417B）— script 誤報
- ✅ `wiki/series/porsche/911/911.md`（1,786B，4 nodes）— script 誤報

**但注意 3 個 Lamborghini 頁面全部係空殼**：`*No generations detected*`、無 data row、冇 HP。911.md 有 4 個 node 但年份錯（GT3 RS 1956–2056、Turbo S 1950–2053，真值 911 series 1963–present）。

### 真實 gap
- **Lamborghini Huracan** — `wiki/series/lamborghini/` 只有 8 個檔（400_gt/countach/diablo/espada/gallardo/islero/murcilago/urus），**無 huracan**
- **Lamborghini Aventador** — 同上，**無 aventador**
- Ferrari 488 GTB — `find wiki -iname '*488*'` 零結果

### 🔤 Slug typo
`wiki/series/lamborghini/murcilago/` 拼錯（正寫 = `murcielago`），`find wiki -iname '*murcielago*'` 零結果。script 候選表用正寫所以兩邊都對唔上。

---

## 🎬 Script-Generator 可用性 probe（今日全 Top 8 皆不可直接出片）

| 候選 | dry-run 實測 | 問題 |
|------|--------------|------|
| Lamborghini Huracan | wiki=None, hp=None, eng=5.2L V10, year 2014–2019, 0 nodes | 無 wiki + Wikipedia HP regex 失效 |
| Lamborghini Aventador | wiki=None, hp=None, eng=6.5L V12, year 2011–2016, 0 nodes | 同上 |
| Lamborghini Gallardo | wiki=None, hp=None, eng=5.2L V10, year 2010–2013, 0 nodes | 同上（頁面 401B generator 搵唔到） |
| Ferrari 458 Italia | wiki READABLE, **0 nodes**, hp=465, eng=4.0L | 匹配到 `ferrari-458-spider.md`（506B 空殼）而唔係有內容嘅 `ferrari-458.md`（2,182B） |
| Porsche 911 | wiki=None, hp=530, year 2011–2019, 0 nodes | 530 hp 係 911 Turbo 3.0 舊數，唔係 series HP |

---

## 📊 Wiki / 記憶層 state snapshot

- `wiki/series/`：139 個 .md（19 brand dir），其中 **115 個（82%）係空殼**（<900B 或 `No generations detected`）
- `wiki/generations/`：72 個 .md；Top 8 相關只有 `wiki/generations/porsche/911/{gt3_rs,gt2_rs,turbo_s,turbos}.md`（每個 ~450B，年份錯）
- `wiki/brands/lamborghini/index.md` 559B / 0 nodes；`wiki/brands/tesla/index.md` 5,100B / 0 nodes；`wiki/brands/porsche/index.md` 492B / 0 nodes
- `wiki/series/tesla/tesla-models.md` 10,132B / **18 nodes**（全車系頁，Roadster node #17/#18 有齊 HP 288/248）
- DB `data/cars.db`：4 brands / 9 series / 16 generations（15 published + 1 draft=sq9）— **完全冇 Lamborghini / Tesla / Porsche**
- `memory/triples.jsonl` 144 行、`memory/hot-cache.json` 停滯 172 日（wiki 停更後下游停滯）

---

## 🎯 今日最值得做（老闆推薦）

1. **Lamborghini Aventador**（覆算 #2, 54.6）— 覆蓋完整故事線（2011–2022），真值清晰：LP700-4 700 PS/690 hp → S 740 PS → SV 750 PS → SVJ 770 PS → Ultimae 780 PS。對手 cache **0 條直接命中**（藍海），而家榜單第一因為缺 wiki 被壓住。**但需要先做 wiki research**。
2. **Lamborghini Huracan**（覆算 #1, 54.6）— 品牌 trend 56（今日 pytrends #2），對手 0 條命中。故事線：LP610-4 610 PS/602 hp → Performante 640 PS → EVO 640 PS → STO 631 PS（2020–2024）。同樣要補 wiki。
3. **Porsche 911**（覆算 #13, 52.5）— 唯一 **RSS v3 真第一**（score 50、📈1.78x velocity、35 sources、24h 22 篇），官方新聞室有完整 8 世代 timeline（1963 901 130 hp → 992 Turbo S 650 PS）。但對手已有 2 條直接 short + wiki 頁面年份錯。

**跨品牌藍海建議（榜外但更靚）：**
- **Ferrari 458 Italia / 488 GTB / F40 / LaFerrari / 812** — 全部 54.2，對手直接命中 0–1 條，Ferrari 品牌 10 shorts（對手剛出咗 `Ferrari V12 Evolution: Daytona to 12Cilindri` 1,112,537 views，V12 主題正熱）
- **Bugatti Chiron**（🌊🌊 super-blue-ocean，brand gap 2）— 老闆 skill 指定 SUPER BLUE OCEAN 首選
- **Military/Utility theme** — 對手 65 shorts / 189.9M views（Land Rover 45.7M、Mercedes Military Trucks 40.5M、German Tanks 18.9M），**我哋 wiki 覆蓋 = 0**（land-rover/defender/unimog/g-wagon/humvee/jeep/military/tank 全部零頁面）。呢個係最大藍海 + 天然對應 #militaryvehicles（3.36x viral lift）

---

## 🔧 Action Items（需老闆批准先改 code — 我零 mutation）

1. `score_candidate()` line 270-271 → word-boundary regex `(?<![a-z0-9])...(?![a-z0-9])` + model-specific 優先
2. `load_competitor_gaps()` line 113-136 → parse live `COMP_ENHANCED` pipe-table，移除 hardcode fallback
3. `get_wiki_coverage()` line 148 → `glob` 改 `rglob`，並用 `brand_dir.name` 做 brand key
4. `script_generator.py::read_series_page()` line 73 → `glob` 改 `rglob` + exact-path 優先（修 458 Italia 誤配 spider、488 GTB 誤配 308 GTB）
5. `script_generator.py::generate_script()` line 231 HP regex → 加 `PS` / `kW` / `bhp` token 支援（今日 8/8 候選 HP 抓唔到）
6. `get_recent_topics()` line 329 → 改讀 `agent-meta/competitor-analysis-phase2-enhanced.md`
7. `load_trend_report()` → 加第二個 regex 讀 "All Keywords" section（16 keyword 而唔係 8）
8. Rename `wiki/series/lamborghini/murcilago/` → `murcielago/`
9. Report header + Data Sources → 改返正確 source path
10. `wiki/series/porsche/911/911.md` 年份錯（1950–2053 / GT3 RS 1956–2056）→ 要人手 research 修正
11. `BRAND_SERIES` 加 Military/Utility 條目（Land Rover / Defender / Unimog / G-Wagon）+ 建 `wiki/series/land-rover/`（對手最大主題，我哋零覆蓋）
12. `BRAND_SERIES` 加 Ford hypercar / GT40 條目 + 建 `wiki/series/ford/`

---

## 觀察

- **今日榜單同前 9 日 100% 重疊**（8/8 全部出現過）— 覆算後依然係 Lamborghini 5 + Ferrari 3。原因係 `expand_candidates()` 41 個候選入面 Lamborghini/Porsche/BMW 各佔 5 個，同分時 insertion order 決定排名 → 單一品牌壟斷
- **5 個 Lamborghini 同分 54.6，5 個 Ferrari 同分 54.2** — 呢個係「同 brand 同 trend」嘅 artifact，唔係 5 個獨立訊號
- **真 v3 trend 第一 = Porsche 911（50, 📈1.78x, 35 src, 24h 22 篇）** — script 睇唔到 model-level RSS 訊號
- **對手 cache 大 brand 數據實測**：tesla 1、lamborghini 9、porsche 6、ferrari 10、bmw 31、mercedes 42、nissan 28、toyota 54、honda 33 → script hardcode tesla=8 嚴重高估
- **wiki 空殼率 82%**（115/139）— 「✅ Wiki Ready」綠燈完全唔代表有數據可以出片
- **DB 同 wiki 幾乎完全脫節**（DB 4 brands vs wiki 19 brand dir；DB 冇任何 Top 8 品牌）
- **`exports/youtube/` 只有 5 個檔**，過去幾日 Top 8 一個都冇出過片 — 呢個係最終瓶頸，唔係選題

---

Generated: 2026-12-06 11:01 HKT (script run 11:01, read-only probes done 11:05–11:55)
Cron job `fec17b8749a1` | Mode: Context B (auto-deliver, agent 未 send Telegram)
Zero mutation: 冇改任何 code / config / DB / wiki content（全部 read-only probe）
Probes: `/tmp/probe_topic_candidates.py`, `/tmp/probe_topic_defects.py`, `/tmp/probe_wiki_substance.py`, `/tmp/recompute_topic_corrected.py`, `/tmp/final_topic_ranking.py`, `/tmp/verify_top8_final.py`, `/tmp/probe_hp_source.py`, `/tmp/probe_db_schema.py`, `/tmp/probe_strict_and_military.py`, `/tmp/dryrun_script_quality.py`, `/tmp/probe_hp_lines.py`, `/tmp/probe_recent_reports.py`, `/tmp/probe_stuck_ranking.py`, `/tmp/probe_cache_theme.py`, `/tmp/probe_cache_detail.py`, `/tmp/probe_wiki_api_infobox2.py`
Cross-check sources: en.wikipedia.org (Huracán/Aventador/Gallardo/Murciélago/Diablo/911/Tesla Roadster/Model S) + motortrend.com (Aventador LP700-4 / Huracán LP610-4 Spyder / Diablo VT 6.0 / Murciélago LP670-4 SV) + caranddriver.com (Diablo VT 6.0 / Model S Plaid) + porsche.com newsroom (60 years of 911) + landrover.co.uk + seriouswheels.com + lambocars.com + encycarpedia.com + edmunds.com
