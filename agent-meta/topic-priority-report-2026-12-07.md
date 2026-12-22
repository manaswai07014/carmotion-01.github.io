# 📋 Topic Priority Report V2 — 2026-12-07 (交付審計版)

- Script: `scripts/topic_priority_v2.py --save` → exit 0
- Output: `exports/topic-priority/priority-2026-12-07.md` + `latest-report.md` (both 5,804 B, mtime 11:02:27)
- Interpreter: `.venv/bin/python3` (cron prompt 寫 bare `python3`, 已改 venv)
- Delivery: cron job `fec17b8749a1` `deliver: "origin"` = Context B → system auto-deliver, agent 無自行 send Telegram
- Production code: **未改動**（scoring/parsing 改動需老闆批准）

---

## Script 原生 Top 8（未經修正）

1. Ferrari 458 Italia — 69.4 ✅Wiki
2. Ferrari 488 GTB — 69.4 ⚠️No Wiki
3. Ferrari F40 — 69.4 ✅Wiki
4. Ferrari LaFerrari — 69.4 ✅Wiki
5. Ferrari 812 Superfast — 69.4 ✅Wiki
6. McLaren 720S — 62.5 ✅Wiki
7. McLaren 570S — 62.5 ⚠️No Wiki
8. McLaren 600LT — 62.5 ⚠️No Wiki

Wiki Gaps 段（script 自己寫）: Ferrari 488 GTB / McLaren 570S / McLaren 600LT / Lamborghini Huracan / Lamborghini Aventador → 建議 `--brand Ferrari|McLaren|Lamborghini`

---

## 已重現嘅 6 個缺陷（今日全部命中）

### 缺陷 1 — Trend basis MIXED + last-write-wins
Production `load_trend_report()` 只讀到 9 個 keyword。pytrends 主表（Ferrari 64 / Lamborghini 64 / Mercedes AMG 51 / JDM 48 / BMW M3 42）同 RSS v3 appendix（Porsche 911 40 / BMW M3 29 / hypercar 23 / Nissan GT-R 22 / GTR R35 22）混合，**BMW M3 42 → 29 被覆寫**。
Production 然後將 **brand-level** keyword 套落同品牌全部 5 個車型 → `Ferrari`（64）令 5 部 Ferrari 各攞 22.4 分（真實 RSS v3 Ferrari = 20，vel 0.67x 下跌）。
真實 RSS v3 排序（`trend-report.md` appendix 07:22 read-only probe）: Porsche 911 = 40（📈1.42x, 33 源）> BMW M3 = 29（📈1.53x, 36 源）> hypercar = 23 > Nissan GT-R = 22 > GTR R35 = 22 > Toyota Supra = 21。

### 缺陷 2 — News 係 BRAND-level，唔係 model-level
`model_lower in item.lower() or brand_lower in item.lower()`。
今日 20 條 brief 實測（字邊界 + shared-code 排除）：
- Ferrari 全部 5 車型 → 各 +7（+14），但**全部源於同一條** brief #2「McLaren's next Ferrari-fighting supercar…」— model-level 命中 **0**
- McLaren 全部 3 車型 → 各 +14（+14），源於 brief #2 同 #16（兩條都講 McLaren，但**冇一條講 720S/570S/600LT**）— model-level 命中 **0**
- 真 model-level 命中只有 2 條: Porsche 911 → brief #19（Jalopnik 911 GT3 vs Turbo）；Honda NSX → brief #5（TopGear 碳纖維 NSX）

### 缺陷 3 — Blue ocean 用 stale hardcode
LIVE 表（competitor report 09:02，API LIVE，14 brand rows）: ferrari 6 / porsche 6 / lamborghini 6 / bmw 29 / mercedes 34 / nissan 25 / honda 30 / toyota 48 / mclaren 1 / bugatti 2 / aston martin 1 / maserati 1 / bentley 1 / rolls-royce 3。
Script 用 2026-04-29 hardcode: ferrari 4 / porsche 4 / lamborghini 4 / bmw 18 / mercedes 16 / honda 12 / toyota 20 / nissan 10 → Ferrari/Porsche/Lamborghini 錯 +15（真值 6 應該 +10）；audi/tesla/ford/mazda/vw **冇 LIVE row** 但 script 當佢哋係數字（8/8/14/6）。
Cache fallback（`agent-meta/competitor-cache.json` 09:02, 901 shorts）可補: audi 10 / tesla 1 / ford 55 / mazda 8 / vw 16 / dodge 26 / chevrolet 30 / jeep 7 / subaru 8。

### 缺陷 4 — Wiki gate false-negative（flat glob vs 139 rglob files）
`get_wiki_coverage()` 用 `brand_dir.glob('*.md')` → 只 match 32 個 flat file；真實 `rglob` = **139 個 .md**。
今日 script 報「⚠️ No Wiki」嘅 3 個 entry：Ferrari 488 GTB（真 gap）、McLaren 570S（真 gap）、McLaren 600LT（真 gap）。
但 script **漏報**咗實際存在嘅頁：Porsche 911 (1,786 B / 4 nodes)、Porsche Panamera (1,644 B / 4 nodes)、Porsche Boxster (430 B stub)、Porsche Taycan (415 B stub)、Lamborghini Gallardo (395 B stub)、Honda NSX (1,242 B / 4 nodes)、Tesla Model S（`tesla-models.md` 7,341 B / 18 nodes）、Bugatti Chiron/Veyron (461 B stub)。
Wiki 層整體: 139 series files = **25 個有 nodes / 114 個空殼（82%）**；72 generations files。

### 缺陷 5 — Recency penalty 死機（phantom path）
`get_recent_topics()` 讀 `exports/competitor/latest-report.md` → **唔存在**（該 dir 係空）→ penalty 從不生效。真路徑係 `agent-meta/competitor-analysis-phase2-enhanced.md`。
正確 scope 應該只係 Early Warning upload titles（今日 4 條: Dodge 12-06 / Iconic Cars vs Concepts 12-05 / Fast & Furious Chargers 12-03 / Nissan Record Holders 11-30）→ 只有 Nissan 會被扣。

### 缺陷 6 — Generator 讀唔到頁 + model mis-match
`script_generator.read_series_page()` 今日實測:
- Porsche 911 → **NO_PAGE**（nested dir `porsche/911/911.md`）
- Porsche 718 Cayman / Boxster / Panamera / Taycan → **NO_PAGE**
- McLaren 570S / 600LT → **NO_PAGE**
- Ferrari 458 Italia → 讀到 `ferrari-458-italia.md`（470 B 空殼）→ 0 nodes（而 `ferrari-458.md` 有 3 nodes 但 generator 永遠唔揀佢）
- Ferrari 488 GTB → 讀 **`ferrari-308-gtb.md`**（prod 1973–1994 / 3.0L turbo — 完全錯車）
- McLaren 720S → **全 pool 唯一真 script-ready**（5 nodes，但 **5 個 HP 全部係 `?`**）
- Tesla Model 3/S → 讀到 `tesla-models.md`（18 nodes）但 parse 0 nodes（格式係 `🅿️ #N:`，parser 只識 `## Node N:`）

---

## 修正後 Top 8（RSS v3 真 trend + strict model-level news + LIVE/cache gaps + rglob wiki + scoped recency）

| # | 題材 | 修正分 | 真 model news | Wiki (rglob) | Generator |
|---|------|--------|--------------|--------------|-----------|
| 1 | Porsche 911 | 56.0 | 1 (Jalopnik 911 GT3) | `porsche/911/911.md` 1,512 B / 4 nodes | NO_PAGE |
| 2 | Tesla Model 3 | 52.0 | 0 | 無（`tesla-models.md` 只含 Model S 格式） | NO_PAGE |
| 3 | Bugatti Chiron | 45.0 | 0 | `bugatti-chiron.md` 461 B / 0 nodes | reachable, 0 nodes |
| 4 | McLaren 570S | 45.0 | 0 | 無 | NO_PAGE |
| 5 | McLaren 600LT | 45.0 | 0 | 無 | NO_PAGE |
| 6 | McLaren 720S | 45.0 | 0 | `mclaren-720s.md` 2,721 B / 5 nodes | **reachable, 5 nodes, HP 全部 `?`** |
| 7 | Tesla Model S | 45.0 | 0 | `tesla-models.md` 7,341 B / 18 nodes | reachable, parse 0 nodes |
| 8 | Ferrari 458 Italia | 42.0 | 0 | `ferrari-458-italia.md` 470 B / 0 nodes | reachable, 0 nodes |

Just outside: Ferrari 488 GTB / 812 Superfast / F40 / LaFerrari 42.0 · Honda NSX 42.0（trend 7 + news 7，但 blue 3 因 honda 30）· Lamborghini Aventador 42.0 · Porsche 718 Cayman / Boxster / Panamera / Taycan 35.0

---

## 今日可即刻開工嘅選擇

**真正 script-ready 只有一個：Ferrari 458（用 `Ferrari 458` 而唔係 `Ferrari 458 Italia`）**
已實測 dry-run 輸出（11:21）：
```
🎬 Generating Shorts script for: Ferrari 458
  ✓ Wiki series page found — 3 nodes
HOOK: Ferrari 458 — one car that defined a generation from 2011 465HP 🔥
Specs Referenced: Ferrari 458 | 4.0L | 465 HP | 2011–2015
```
⚠️ 已知資料錯誤（沿用舊 wiki）：Production 2011–2015（真值 2009–2015）、Engine 4.0L（真值 4.5L F136 V8）、HP 570/465 混用（真值 465 PS / 520 Nm）。要用就必須先校正 wiki，唔可以直接出片。

**McLaren 720S** 係 pool 唯一 generator 有 nodes 嘅頁，但 5 個 HP 全部 `?`，出嚟嘅腳本會有空洞位。

---

## 結構性不可見題材（今日真新聞，但入唔到候選表）

| 題材 | 今日來源 | 點解入唔到 |
|------|---------|-----------|
| **McLaren McL 820**（750S 後繼，3.0L twin-turbo V6 hybrid，820 PS / 809 bhp，0–100 <3s，2027 上市） | brief #2 Evo + TopGear + PistonHeads + Terraworld 交叉確認 | `BRAND_SERIES['McLaren']` 冇 McL 820 / 750S；`wiki/series/mclaren/` 只有 650s / 720s / evolution-full |
| **Honda NSX 碳纖維 JAS Tensei 量產版** | brief #5 TopGear | 有入表（Honda NSX），但 blue ocean 死於 honda 30 shorts |
| **Ford 70 萬部召回（2 死）** | brief #13 MotorTrend + #14 ArsTechnica | `BRAND_SERIES['Ford']` 只有 Mustang/GT/F-150/Focus RS/Fiesta ST；`wiki/series/ford/` **完全唔存在** |
| **Bentley Continental GT 高迪聯名** | brief #18 Carscoops | `BRAND_SERIES['Bentley']` 冇 Continental GT；`wiki/series/bentley/` 冇呢個 page |
| **Tesla Cybercab 少量開賣** | brief #7 InsideEVs | `BRAND_SERIES['Tesla']` 有 Cybertruck 但冇 Cybercab |

---

## Military / Utility theme（藍海訊號）

Competitor cache 901 shorts 主題掃描: military 71 shorts、truck 73 shorts（兩頻道合計）。
`@kizzombie` 呢類題目包括「World War I Armored Cars」「WWII Military Motorcycles: 8 Legends」「WWII German Tanks Evolution」「Volvo Trucks Evolution (1928-Present)」。
Wiki 覆蓋: `ford` / `dodge` / `hummer` / `jeep` / `land rover` / `gmc` / `mack` / `volvo` / `scania` / `iveco` **全部 MISSING**；只有 `chevrolet` (8 files) 同 `mercedes-amg` (4 files) 有。
天然對應 `#militaryvehicles`（viral lift 3.36x）。
⚠️ Cache 內 `viewCount` 全部係 0（今日 cache 冇 view 數），所以 top view 排序無效，只能用 shorts 計數。

---

## Pre-Delivery Checklist

- [x] Report 有 freshness stamp（11:02:27 HKT，pre-run 11:01:32 → 確認新寫入）
- [x] YouTube API 狀態已驗證（23 個 query 全部 HTTP 200，**0 個 429**）
- [x] 分數唔係全部 0 / 全部一樣（修正版 56.0 → 42.0 有梯度）
- [ ] Top pick 有 ✅Wiki — **唔過關**（修正版 #1 Porsche 911 有頁但 generator NO_PAGE；唯一 script-ready 嘅 Ferrari 458 排 #8）
- [x] 6 個缺陷全部人手重現並附實測證據

## Actionable next steps（俾老闆揀，operator 無自動執行）

1. **修 `topic_priority_v2.py` 嘅 4 個解析 bug**（trend 混表 + last-write-wins / news 改 model-level 字邊界 / blue ocean 改讀 LIVE table + cache fallback / wiki gate 改 rglob + brand_dir.name）。改 scoring code 需老闆批准。
2. **修 `script_generator.py::read_series_page()`**（glob → rglob + exact-path 優先 + 要求檔名真係含 model token，修 488 GTB → 308 GTB 誤配）+ 支援 `🅿️ #N:` node 格式。
3. **修 `get_recent_topics()` phantom path**，scope 收窄到 Early Warning 段。
4. **補 wiki 內容**（唔係建頁，係填內容）: Ferrari 458 (3 nodes 但 HP/年份錯)、McLaren 720S (5 nodes HP 全部 `?`)、Porsche 911 (4 nodes 但 prod 1950–2053 錯)、Honda NSX (4 nodes prod 1980–2026 錯)。
5. **手建 `wiki/series/ford/`、`wiki/series/bentley/continental_gt/`** — 因為 `auto_wiki_ingestion --brand X` 對已存在品牌係 guaranteed no-op（`brand_exists()` = True 全部）。
6. **加 McL 820 / 750S 落 `BRAND_SERIES['McLaren']`** — 今日最大新聞題材。

## 無做嘅事

- 無改任何 production code / config / cron / 權限
- 無寫 wiki 頁、無改 wiki 既有頁（除咗 script_generator dry-run 自己寫嘅 `[SCRIPT] Ferrari 458` log 行）
- 無自行發 Telegram（Context B，system auto-deliver）
- 無用 `--save` 跑 script_generator（只做 dry-run 驗證；dry-run 冇寫 wiki/generations）
