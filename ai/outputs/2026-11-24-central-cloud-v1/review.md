# Claude 驗收：V1 夜間批次（中央 Lead Agent 交付，2026-11-27）

**結論：V1 三項量測（基準矩陣、事件消融、研發懲罰掃描）驗收通過，狀態 done，共 48,400 局，不再重跑。** 這是 V1 引擎 `4061c34` 的量測，不代表 V2（目前 main）的平衡通過。

來源：分支 `ai/central-cloud-poc-20261126` HEAD `daecdac`，交接文件 `ai/inbox/2026-11-24-central-cloud/CLAUDE_HANDOFF_20261127.md`。本 PR 把該分支的報告、稽核與原始 CSV 原樣搬進 main（檔案內容逐位元相同），**不含** `.github/workflows/night-batch-cloud.yml`（見下方「沒有搬進 main 的東西」）。

## Claude 實際檢查了什麼（只讀 CSV，未跑任何模擬）

| 項目 | 交接宣稱 | Claude 從 repo 內 CSV 重算 |
|---|---|---|
| 基準矩陣列數 | 12,800 | 12,800 |
| TSMC 稱職 無／中 失敗率 | 8.5% / 43% | 8.5% / 43.0% |
| 擺爛機器人 | 6,400 局全失敗 | 6,400/6,400 |
| 事件消融列數與變體數 | 18,800；TSMC 67、UMC 60、Startup 61 | 18,800；67／60／61 |
| TSMC `fixed:intel_audit` vs none | 25% vs 9% | 25% vs 9% |
| 消融 all/none | TSMC 22/9、UMC 44/28、Startup 60/75 | 相同 |
| RD 四個 CSV 列數與 SHA-256 | 11,200／5,600／3,360／5,600，雜湊見交接表 | 全部相同 |
| RD 係數 0.25：TSMC 中、其他最大偏差 | 11%、35pp | 11%、35pp |
| RD 沒有任何係數同時達標 | 是 | 是（0→0%/13pp … 0.35→44%/38pp） |

重播、跨環境 224 列比對與 0.35 對 Baseline 的 2,400 列比對採用中央的 CI 紀錄（run 45913249315 成功），Claude 沒有重做。

## V1 研究結論怎麼用

- 只當作「V1 引擎的描述性結果」與「V2 的對照組」。不得與 V2 的局數合併計算失敗率（引擎 SHA 不同、對手軸與 #127 修正都改變了結果）。
- 已被後續修正處理的發現：研發加價不對稱與開局期事件（`intel_audit`）在 #127（main `579815c`）修正，該 PR 的量測在 `ai/inbox/2026-11-27-rd-offset-balance/`，同樣是另一個引擎版本，不與 V1 合併。
- 還沒有結論的：Chartered、Startup 在偏移「中」比「無」容易；SMIC 在偏移下變難。列入 V2 計畫的必查項目。
- 沒有依 V1 修改任何平衡係數。

## 沒有搬進 main 的東西

- `.github/workflows/night-batch-cloud.yml`：寫死 V1 SHA、含 V1 專用的重播閘門，且未經審查。留在中央分支當參考；V2 需要的雲端執行流程另外寫、另外審（見 `ai/handoffs/2026-11-25-r030-balance-retest.md`）。
- PR #119（舊的 8,960 局部分交付）：已被本次完整交付取代，關閉不合併；原始 checkpoint 檔已在 `ai/inbox/2026-11-24-night-rd-penalty-sweep/checkpoint-original/`。

## 另案追蹤（不屬於 V1 模擬）

- PR #111 F2（存檔 enter/exit 語意驗證）、#113/#114 文件事實修正：見 `ai/inbox/2026-11-24-central-cloud/review-followup-20261126.md`，由另一條工作處理。
