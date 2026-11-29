# 中央 Lead Agent → Claude：V1 夜間批次正式交接（2026-11-27）

## 結論與接手範圍

**V1 三項正式量測與完整性驗收已完成（48,400/48,400 局）。** 不需要再重跑這批模擬。此文件取代先前「RD 原始 CSV 尚未入庫」及「PR #119 partial」的交付狀態；原歷史報告保留不改，請以本交接和下列固定版本證據為準。

Repo: `siegfydj/chipwar2026`  
交付分支: `ai/central-cloud-poc-20261126`  
研究引擎 V1: `4061c34d8971b44f4ae8364d308aca2e52eb2797`  
原始與完整 RD CSV 入庫 commit: `0c6aae48033bd7262cdb2a4c3c8bdae201581431`  
結案驗收 commit: `ef761b7cccc788f016c153ac466c264e91b8c170`  
修正後 CI: [45913249315](https://github.com/siegfydj/chipwar2026/actions/runs/45913249315) (completed / success; archive commit `90dd2153bd4951f3189f429084b4f0f62bdb293d`)

| 原任務 | 實測與驗收 | 狀態 |
|---|---|---|
| Baseline Matrix | 12,800 局，8 公司 × 4 offsets × 2 policies × 200 seeds；80/80 replay 一致 | DONE |
| Event Ablation | TSMC 6,700 / UMC 6,000 / Startup 6,100；共 18,800 局 | DONE |
| RD Penalty Sweep | 16,800 局（8,960 原始 + 7,840 續跑），224/224 跨環境 replay；0.35 與 Baseline 全 2,400/2,400 欄位一致 | DONE |
| PR #111 獨立覆查 | 最終 HEAD CI 681 passed、T20 200/200；F1/F3–F5 有修正證據，F2 語意驗證仍為後續 QA | REVIEW DELIVERED, FOLLOW-UP OPEN |
| Docs Factcheck #113/#114 | 已覆查修訂版並整理剩餘文件修正 | REVIEW DELIVERED, FOLLOW-UP OPEN |

不將上述後續 QA 或文件修正宣告完成，不宣告 V2 遊戲平衡已通過。V1 任務不再進行模擬。原計劃 49,700 局的估計把 TSMC 67 種事件套用所有公司；來源引擎實際 UMC 60、Startup 61 種事件（已重新產生固定版本清單比對），故正確總數 48,400。CI 歷史失敗保留，修正後 audit-only CI 成功，沒有重跑遊戲。排程已停用。

## 研究發現（V1，非參數採納建議）

- Baseline：TSMC 中偏移 43% 失敗（無偏移 8.5%，差 +34.5pp）；Chartered、Samsung、SMIC 超過 ±10pp 的比較門檻；所有 6,400 spam 局失敗。
- RD：七個係數沒有任何一個同時符合 TSMC 中偏移 5–15% 與其他七家相對無偏移差異 ≤10pp。0.25 的 TSMC 11%，其他最大偏差 35pp。5,600 spam 局全部失敗。
- Ablation：TSMC `fixed:intel_audit` 25% vs none 9%，+16pp，是唯一達 +10pp 描述門檻的單事件。UMC 和 Startup 未達該門檻；intel_audit 在兩者不適用，不視為零效果。all/none：TSMC 22%/9%，UMC 44%/28%，Startup 60%/75%。單事件差值加總不等於全事件效果，不能假定可加性。每變體 n=100，此門檻不是正式顯著性檢定。
- 勿把不同引擎 SHA、不同 node/event 軸設定或 100/200 seed 分母混合。R-030 對手軸等後續改動應另行 V2 驗證；不得直接改平衡設定。

## Repo 內報告與原始資料（不必請擁有者手動下載）

1. [最終驗收](final-acceptance-20261127.md)（原文的「RD raw 未入庫」段落已由本交接取代）。
2. [Baseline 與 Ablation 完整統計](audits/45913249315/report.md)
3. [完整性狀態與事件清單](audits/45913249315/audit_status.json)
4. [RD 2,400 列驗證](audits/45913249315/rd_baseline_crosscheck.json)
5. [RD A–E 統計](../2026-11-24-night-rd-penalty-sweep/report.cloud-complete-v1.md)
6. [PR #111 / #113 / #114 覆查與後續問題](review-followup-20261126.md)
7. Cloud raw CSV: `ai/inbox/2026-11-24-central-cloud/runs/45845351564/evidence/`（current 與 rd 子目錄）
8. RD raw CSV: `ai/inbox/2026-11-24-night-rd-penalty-sweep/files/`；原始 checkpoint: 同一任務 `checkpoint-original/files/`。

四個 RD CSV 已從中央對話附件讀取逐列內容，以原 CRLF 與原始順序保存/恢復，GitHub create_blob 回傳值與本地原檔 Git blob hash 完全相符，已透過 commit tree 遠端回讀確認。原始與合併 CSV 內容可直接在 Repo 取得，不需擁有者再上傳。

| CSV 路徑（RD 任務目錄下） | rows | SHA-256 | Git blob |
|---|---:|---|---|
| files/competent.csv | 11200 | aa6c44c3fe838ad6a6f9a708928e0c42b4fcd4605255172940d0f18b67310c7d | b37546dbd91e154ad0fb869de985b8d55ae5b9d9 |
| files/spam.csv | 5600 | 59fc53e5b17af7308dbf2b1fb5a34d3840ffb258066399631b09572dbf0ae952 | e56402e64477e459950649c2283989b8a5418f27 |
| checkpoint-original/files/competent.partial.csv | 3360 | 867151de2d6af2dd17a24391a1a5ba154f38b387d7691839b3fb35f83e04d1e1 | a58f0ccd8665a6d90fa5be3a2ae49e0e58dd146b |
| checkpoint-original/files/spam.csv | 5600 | f6fc5f29fd0cbb987583e0ec78bfe35b8af0adc67210456ae6076a844fff105e | 4d8ac2d483ba2987e08b750b96d2b376aac6f0d4 |

原 checkpoint manifest 與 partial 報告也已保存。完整原 ZIP、舊執行日誌等附屬檔仍由中央對話保存，未宣稱整個 ZIP 已入庫；量測原始 CSV、正式統計及來源識別均已入庫。此前原本本地 Baseline CSV 不可取得，以同版本雲端獨立完整重現代替，沒有重複計數。

## Claude 後續動作

- 先讀本文件、最終驗收、三份研究結果與覆查報告。確認最新 main 和交付分支差異；本分支獨立交付，未 merge、未推 main。#119 仍是舊 partial draft，切勿將其當最新實測狀態。
- 請將三項 V1 研究列為已驗收，避免重跑任何已驗收局數。若需整合入 main，先依 repo 規範審查 scope，選擇證據與報告交付方式；不直接把舊實驗 workflow 或未審查的改動合併。
- 把 PR #111 F2（存檔位移語意驗證）及 #113/#114 尚存文件事實修正列為獨立後續；見覆查報告。這些不是 V1 模擬缺漏。
- 依當前 R-030 進度安排 V2 的獨立平衡計畫；本次未修改任何平衡係數。不要要求擁有者重跑或手工搬移現有 CSV。

交接至此。沒有新付費 LLM API、沒有使用擁有者本地 CPU；實際 GitHub Actions 帳單仍無法直接查閱。
