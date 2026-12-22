# Auto-Wiki Ingestion Report — 2026-12-21 10:01 HKT（星期一）

## 1. 執行狀態

- Script：`scripts/auto_wiki_ingestion.py`
- 實際指令：`.venv/bin/python3 scripts/auto_wiki_ingestion.py`
- 已按 doctrine 移除 cron prompt 嘅無效 `--save`（argparse 只支援 `--dry-run` / `--brand` / `--limit`，帶 `--save` 會 exit 2 靜默失敗）
- Script exit code：**1**（script 自身 idle `sys.exit(1)`，非 crash）
- Stdout 原文：**「⚠️  No eligible brands (all exist or in cooldown). Run with --brand <name> to force.」**
- Run timestamp：**2026-12-21 10:01 HKT**
- Deliver mode：實讀 `cron/jobs.json` → **deliver: origin**（Context B；system 自動投遞，冇自行發 Telegram）
- `wiki/log-ingestion.md`：本 run 只追加 LIVE header + Started，**無 completion line**
- `agent-meta/ingestion-report.md`：idle path 唔寫 report（mtime 停喺 2026-12-20 10:03）→ 由 cron operator 手寫補回（本檔）

## 2. State Snapshot（2026-12-21 census）

- Wiki brand folders（index.md）：**22**
- Wiki series pages：**139**
- Wiki generation pages：**72**
- STALE >30日 嘅 brand .md：**25 個檔案**（全 wiki brand 層老化）
- DB：brands **4** / series **9** / generations **16**（15 published + 1 draft=Audi SQ9）
- DB ↔ Wiki gap：DB 4 brands vs wiki 22 folders —— DB 遠滯後過 wiki（結構性，非本 run 造成）
- 最後成功 ingestion：**2026-06-16**（Porsche，8 series / 7 generations）— 距今 **188 日**，log-ingestion.md 自此只有 idle LIVE header

## 3. Priority Ranking（⚠️ BUG #5-corrupted — 附 operator 重算版）

Script 印出嘅 ranking 係已知 `load_trends()` BUG #5 污染版，本日實證：

- Script 話第 1 名 Porsche `trend=911` —— 實際係從「Porsche 911: 22」抽咗車名入面嘅「911」做分數，**41 倍通脹**（昨日係 19.80x）
- 同場污染：BMW M3 37 被抽做「3」、Tesla Model 3 18 被抽做「3」、Mazda RX-7 0 被抽做「7」
- comp/news/queue 三個 component 繼續 0.0（讀凍結 competitor-report v1 / 空目錄 data/daily-news/ / queue key mismatch），成個 scoring 仍然係裝飾品

**Operator 重算版**（用 script 同一條公式：trend 真值 ÷ max(43) × 0.2，其餘 component 結構性歸零；trend 真值來自 trend-report.md 2026-12-21 07:21 pytrends LIVE）：

1. Mercedes — 0.20（trend 43）
2. Ferrari — 0.18（trend 39）
3. BMW — 0.17（trend 37）
4. Lamborghini — 0.16（trend 35）
5. Porsche — 0.10（trend 22；script 版假第一名）
6. Tesla — 0.08（trend 18）
7. Toyota — 0.04（trend 8）
8. Honda — 0.01（trend 2）
9. Mazda — 0.00（trend 0；script 誤報 7）
10. Bugatti — 0.00（無對應 keyword）

⚠️ 附註：本日 trend 走咗 pytrends 分支（log：Google Trends API live, Fresh=LIVE），velocity=1.00x / src=0 係佔位值唔係真 v3 數——只有 score 係真 Google Trends interest 值。

## 4. Observations

1. **Permanent idle trap 持續**：全部 22 個 hardcoded brand 都有 wiki page，7 日 cooldown 永遠唔會觸發，pipeline 每日 idle、exit 1。呢個係已知設計缺口，唔係本 run 異常。
2. **Brand 層全面 STALE**：25 個 brand .md 超 30 日冇更新；最後成功 ingestion 已經 188 日前（06-16）。
3. **BUG #5 連續重現**：本日 stdout 再次出現 `trend=911` 污染（911 值本身仲同比尋日 22 大咗，係 911 車名數字直接入數），fix（抽 `score:\s*(\d+)` + full keyword match）仍未獲批准執行。
4. 本 run 無資料 mutation（wiki/ DB/ triples/ 都冇寫入），log.md 已 append 一行 `[INGEST] IDLE` 審計記錄。

## 5. Actionable Next Steps（等老闆揀，唔自動執行）

1. `--brand <X>` 強制刷新單一品牌（注意 `ingest_brand()` 內部 page-existence check 未必真係 overwrite）
2. 批准修 `load_trends()` BUG #5（regex 改 `score:\s*(\d+)` + full keyword match），令 priority ranking 有真實意義
3. 批准 idle-path 自動寫 report / 調整 eligibility 邏輯（例如 STALE>30 日嘅品牌重新符合 ingestion 資格），解除 permanent idle trap
4. 針對 25 個 STALE brand page 做一次 series-layer 人手 refresh（`wiki/series/` 先係 populated layer，139 檔）

---
*Report hand-written by cron operator（idle path deficit 補寫）。Data source：本 run stdout + live census probe + trend-report.md 2026-12-21 07:21（pytrends LIVE）。*
