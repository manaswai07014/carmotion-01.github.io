# 📋 Topic Priority Report V2 — 2026-12-15（Operator 審計版）

## ⚠️ DATA FRESHNESS
- **Script run**: exit 0，`.venv/bin/python3 scripts/topic_priority_v2.py --save`
- **Generated**: 2026-12-15 11:02 HKT
- **Output**: `exports/topic-priority/priority-2026-12-15.md`（5,794 B, mtime 11:02:06）+ `latest-report.md`（5,794 B, mtime 11:02:07）
- **Pre-run baseline**: `latest-report.md` = 2026-12-14 11:01:54 → **fresh write confirmed**
- **Delivery mode**: `deliver=origin`（job `fec17b8749a1`）= Context B，agent 不自行發 Telegram
- **Production code**: **未修改**（scoring/parsing 改動需老闆批准）

---

## 1. Script 原始 Top 8（照抄 report，唔加判斷）

| # | Topic | Score | Wiki 旗標 | 分解 |
|---|-------|-------|-----------|------|
| 1 | Ferrari 458 Italia | 67.3 | ✅ Wiki Ready | trend 20.3 + YT 25 + news 7 + blue 15 |
| 2 | Ferrari 488 GTB | 67.3 | ⚠️ No Wiki | 同上 |
| 3 | Ferrari F40 | 67.3 | ✅ Wiki Ready | 同上 |
| 4 | Ferrari LaFerrari | 67.3 | ✅ Wiki Ready | 同上 |
| 5 | Ferrari 812 Superfast | 67.3 | ✅ Wiki Ready | 同上 |
| 6 | Lamborghini Huracan | 59.9 | ⚠️ No Wiki | trend 19.9 + YT 25 + news 0 + blue 15 |
| 7 | Lamborghini Aventador | 59.9 | ⚠️ No Wiki | 同上 |
| 8 | Lamborghini Gallardo | 59.9 | ⚠️ No Wiki | 同上 |

**問題**：8 個入面只有 2 個係真係 script-ready（McLaren 720S / KTM X-Bow，都唔喺呢個 list）。

---

## 2. 六個 production defects（連續第 11 日重現）

### DEFECT 1 — Trend 分支係 pytrends，velocity/src 全部係佔位值
`agent-meta/trend-report.md` → `## Data Source` = **Google Trends API (live)**（pytrends branch），所以無 RSS v3 段，`vel=1.00x src=0` 全部係 placeholder。

Read-only RSS v3 probe（**冇 call `save_today_to_history()`**，唔污染 7 日 velocity 基數）：

| Keyword | RSS v3 score | velocity | sources |
|---------|--------------|----------|---------|
| BMW M3 | **67** | 2.00x | 46 |
| Nissan GT-R | 39 | 2.00x | 45 |
| Tesla Model 3 | 35 | 1.46x | 39 |
| Porsche 911 | 27 | 0.93x | 33 |
| GR Supra | 27 | 2.00x | 38 |
| Toyota Supra | 26 | 1.89x | 39 |
| hypercar | 26 | 0.85x | 44 |
| Mercedes AMG | 22 | 0.51x | 42 |
| Ferrari | 20 | **0.52x** | 53 |
| Lamborghini | 20 | **0.35x** | 48 |
| Honda NSX | 20 | 0.78x | 40 |

→ Ferrari 58 / Lamborghini 57 係 pytrends 品牌級數字，RSS v3 真值跌到 20 / 0.35x。

### DEFECT 2 — News 係品牌級，唔係 model 級
`score_candidate()` line 270-271 = `model_lower in item.lower() or brand_lower in item.lower()`。
Ferrari 5 個 model 全部 +7，全部源自**同 1 篇**品牌新聞：brief #13「Ex-Ferrari Exec Enrico Galliera Takes Over Maserati」（無任何 Ferrari 車款）。
嚴格 model 級 match（word boundary + distinctive token + 必須同 brand 共現）今日只有：
- **BMW M3 → 1 篇**（brief #1 Evo：Mercedes-AMG C53 … not a BMW M3 rival）✅ 真命中
- Mazda 6 → 1 篇（Mazda 6e 誤配）❌ false positive

### DEFECT 3 — Blue ocean 用 2026-04-29 hardcode
| Brand | Hardcode | LIVE（兩 channel 加總） | 影響 |
|-------|----------|--------------------------|------|
| ferrari | 4 | 6 | 假 +15 |
| porsche | 4 | 6 | 假 +15 |
| lamborghini | 4 | 6 | 假 +15 |
| bmw | 18 | 29 | 假 +10 |
| mercedes | 16 | 34 | 假 +10 |
| toyota | 20 | 48 | 假 +3 |
| honda | 12 | 30 | 假 +3 |
| nissan | 10 | 25 | 假 +3 |
| mclaren | 1 | 1 | ✅ |
| aston martin | 2 | 1 | ✅ |
| bugatti | 2 | 2 | ✅ |

### DEFECT 4 — Wiki gate flat-glob 假陰性
`get_wiki_coverage()` 用 `brand_dir.glob('*.md')` → 只有 **32** 個 series；真實 rglob = **139** 個 .md（**25 個有 node，114 個 stub = 82.0%**）。

Script 標「No Wiki」嘅 Top 8 逐項人手驗：
- ✅ Lamborghini Gallardo = **假陰性**（`wiki/series/lamborghini/gallardo/gallardo.md` 存在，401 B，0 node）
- ❌ Ferrari 488 GTB = **真 gap**（只有 308/599/365/296 GTB，冇 488）
- ❌ Lamborghini Huracan / Aventador = **真 gap**
- ❌ Lamborghini Murcielago = **真 gap**（folder 拼錯做 `murcilago`）

Script 標「✅ Wiki Ready」嘅 Ferrari 458 Italia：generator 讀到 506 B 嘅 `ferrari-458-italia.md`（0 node），**唔會**讀到 2,182 B / 3 node / 9 HP 嘅 `ferrari-458.md`。

### DEFECT 5 — Recency penalty 係 phantom path
`get_recent_topics()` 讀 `exports/competitor/latest-report.md` → **唔存在** → penalty 由無生效。
真路徑 `agent-meta/competitor-analysis-phase2-enhanced.md` 嘅 Early Warning scope：Pontiac (12-09) / Ford in NASCAR (12-08) / The Birth of the Motorcycle (12-12) / Bicycle Evolution (12-10) → 只有 **Ford** 應該被扣 10 分。

### DEFECT 6 — Generator 讀唔到絕大部分頁面 + 車款錯配
全池 128 個候選，script-ready = **只有 2 個**：
- **McLaren 720S**（`mclaren-720s.md`, 3,347 B, 5 nodes）— **但 5 個 HP 全部係 `?`**
- **KTM X-Bow**（`xbow-series.md`, 8,201 B, 11 nodes，有 HP）← 唯一有完整數據嘅

其他：
- Aston Martin DBS **只可以用 slug `aston-martin`**（`aston martin` / `aston_martin` 都返 NO PAGE）→ 3 nodes，但 prod 寫 2007–2015（Wikipedia 真值 **1967–1972**）、node 3 錯標「B4 GT (2017–2023)」（其實係 DBS Superleggera）、HP 全部 `?`
- Bugatti Chiron / Veyron 讀到 497 B stub → 0 nodes，engine 錯寫 4.0L（真值 Chiron 8.0 L W16 quad-turbo 1,103 kW / 1,600 PS Super Sport；Veyron 7,993 cc W16 1,001 PS）
- Bugatti Centodieci 讀到 prod=('1998','present') eng=4.0L turbo（真值 2019–, 8.0 L W16）
- Tesla `tesla-models.md` 10,132 B / **18 nodes**（`🅿️ #N:` 格式），但 `_parse_series_page()` 只識 `## Node N:` → **讀 0 nodes**，出 degraded script

---

## 3. 新發現（今日新增）

### NEW A — YT API daily quota 被 script 自己燒光
128 個 audit probe → **47 個 HTTP 429**。YT 總數改為從舊 report 回收 + 已飽和假設（≥1,250 = 25 pt 上限）。
⚠️ 今日 cron log 顯示「Daily Topic Priority HTTP 429」——即係 script 自己跑嗰陣已經撞 quota。

### NEW B — `wiki/generations/` 72 個 .md，只有 3 個有 node
全部係 McLaren P1。Brand folder 只有 7 個（chevrolet / honda / mazda / mercedes-amg / nissan / porsche / subaru）。
→ `script_generator --save` 寫入時會**新建 folder**，唔係 append 現有 root-level 檔。

### NEW C — 45.0 分 tie band 有 18 個候選
Aston Martin / Bugatti / Koenigsegg 三個 brand 全部「0 trend + 0 news + max blue + saturated YT」→ 齊 45.0 分。
Script 用字母序 tie-break（純任意）。今次用明示 tie-break 解決：**news desc → trend desc → blue asc → generator nodes desc → wiki HP desc → 名稱**。

### NEW D — Tesla 扭力單位互換
`tesla-models.md` Model S Plaid 寫「1,050 lb-ft (1,424 Nm)」；Wikipedia 真值 **1,050 N·m (770 lb-ft)** — 兩個單位互換。

### NEW E — Mazda 6e 令 Mazda「6」+7 分
Model 名 `6` 太短，substring match 撞到「Mazda 6e」。

---

## 4. 修正後 Top 8（RSS v3 model-aware trend + 嚴格 model 級 news + LIVE/cache blue ocean + rglob wiki + scoped recency）

| # | Topic | Score | Trend | News | Blue | Wiki 三層 | 建議 |
|---|-------|-------|-------|------|------|-----------|------|
| 1 | **BMW M3** | 58.5 | 67 (2.00x, 46 src) | 1 ✅ | 29 對手片 = 飽和 | ❌ 完全冇 page | 今日唯一有真新聞 + 真熱度，但要由零建 wiki |
| 2 | **Tesla Model 3** | 57.2 | 35 (1.46x, 39 src) | 0 | cache 1 = 超藍海 | ⚠️ `tesla-models.md` 有 18 nodes 但 generator 讀 0 | 要先修 generator parser |
| 3 | **Aston Martin DBS** | 45.0 | 0 | 0 | LIVE 1 = 超藍海 | ✅ 6 nodes / 1 HP；generator 只行 `aston-martin` slug → 3 nodes | Wiki 數據要修（1967–1972、HP、node 3 錯標） |
| 4 | **Aston Martin Valkyrie** | 45.0 | 0 | 0 | LIVE 1 | ⚠️ `valkyrie/valkyrie.md` 413 B / 0 node | 要建 |
| 5 | **Aston Martin DB11** | 45.0 | 0 | 0 | LIVE 1 | ❌ 冇 series page（只有 `generations/db11.md`） | 要建 |
| 6 | **Aston Martin DB9** | 45.0 | 0 | 0 | LIVE 1 | ❌ 完全冇 page | 要建 |
| 7 | **Aston Martin One-77** | 45.0 | 0 | 0 | LIVE 1 | ❌ 完全冇 page | 要建 |
| 8 | **Aston Martin Vantage** | 45.0 | 0 | 0 | LIVE 1 | ⚠️ 2 個 stub，0 node | 要建 |

Just outside：Bugatti Bolide / Centodieci / Chiron / Divo / Tourbillon / Veyron（全部 45.0）· Koenigsegg Agera / CC850 / CC8S / Gemera / Jesko / Regera（45.0）· McLaren 570S / 600LT / 675LT / 720S（45.0）

---

## 5. 結構性盲點（今日新聞有、但 ranking 完全見唔到）

全部已用 Wikipedia API `action=query&titles=` 驗證 **page 存在**：

| Story | 今日 brief | Wikipedia | 點解入唔到排名 |
|-------|-----------|-----------|----------------|
| **Mercedes-AMG C53** | #1（Evo，671bhp EV + 假波檔） | ✅ EXISTS | BRAND_SERIES['Mercedes'] 冇 C53 |
| **Rivian R2** | #8（ArsTechnica 2027 評測） | ✅ EXISTS | BRAND_SERIES 冇 Rivian |
| **Lucid Gravity / Cosmos** | #6（Lucid 新平台） | ✅ EXISTS | BRAND_SERIES 冇 Lucid |
| **Cupra Leon** | #3（Evo Sub8 級） | ✅ EXISTS | BRAND_SERIES 冇 Cupra |
| **Maserati Tridente** | #7（MotorTrend V8 概念車） | ✅ EXISTS | BRAND_SERIES 冇 Maserati |
| **GMC Sierra** | #10（TTAC，1968 trim badge 起點） | ✅ EXISTS | BRAND_SERIES 冇 GMC |
| **Subaru Trailseeker EV** | #11（InsideEVs 續航） | ✅ EXISTS | BRAND_SERIES 冇 Subaru |
| **Mitsubishi i-MiEV** | #12（TTAC 廢車場） | ✅ EXISTS | BRAND_SERIES 冇 Mitsubishi |

---

## 6. Military / Utility 主題 = 最大藍海，但 0 素材

`agent-meta/competitor-analysis-theme-2026-12-15.md`（09:02 LIVE）：

- @kizzombie **82 shorts / 37 viral / top 56,643,482 views**，最後上片 **54 日前**（對手已退出 = 注意力真空）
- 對手已證爆款格式（180d avg 1,017,318 views；365d avg 1,296,545）
- 我哋 `wiki/series` **0 個 military/utility script-ready page**
- 天然對應 `#militaryvehicles`（viral lift 3.36x）
- ⚠️ 需要先做內容，**今日開唔到機**

Motorcycle 係第二藍海（kiz 25/10 + moto 18/3，motomorfosis 2 日前仲有上片），同樣 0 script-ready page。

---

## 7. 今日最值得做（老闆推薦）

1. **BMW M3 Evolution (1986–present)** — 今日唯一「真熱度 + 真新聞」雙命中（RSS v3 67 = 全日第一 + brief #1 提及）。BMW wiki 完全冇 page，要由零建，但呢個係最有爆款潛力嘅題材。
2. **Tesla Model 3 Evolution (2017–present)** — cache 只有 1 個對手 short（超藍海）+ RSS v3 35。wiki 數據其實齊（18 nodes、Model 3 Performance 450 hp / Long Range AWD 346 hp / RWD 283 hp），**但要先修 `script_generator` 嘅 node parser 讀 `🅿️ #N:` 格式**，否則出 degraded script。
3. **Military/Utility 首支片**（例如 Soviet Armored Cars / Military Trucks Evolution）— 對手 54 日冇碰呢個 format、藍海最大、對應 3.36x hashtag。但要先做 wiki，唔係今日即拍。

**跨品牌分散建議**：McLaren 720S（唯一 script-ready + 5 nodes）或者 KTM X-Bow（唯一有完整 HP 數據）— 兩者今日排名 45.0 / 較後，但係最快出片嘅選擇。

---

## 8. Evidence

- `exports/topic-priority/priority-2026-12-15.md` · `latest-report.md`
- `agent-meta/topic_priority_audit_2026-12-15.json`（128 候選全掃描）
- `agent-meta/topic_priority_corrected_2026-12-15.json` · `topic_priority_final_2026-12-15.json`
- `agent-meta/topic_priority_readiness_2026-12-15.json`（三層 readiness）
- `agent-meta/topic_priority_wikipedia_2026-12-15.json`（Wikipedia infobox）
- `agent-meta/topic_priority_invisible_2026-12-15.json`（盲點存在性驗證）
- `agent-meta/topic_priority_audit_2026-12-15.py` 等 6 個審計 script
- `wiki/log.md` → `[2026-12-15 11:16] [TOPIC-V2-AUDIT]`（append-only，write-race 雙重確認後寫入）

**Read-only 聲明**：除 `wiki/log.md` 一行 append 外，冇改 wiki / DB / report 任何資料；冇改 code / config / permission / cron / service / credential。
