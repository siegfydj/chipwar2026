# 中央 Lead Agent 交接 — 2026-11-24

=== 回報 ===
任務: 2026-11-24-docs-factcheck
代理: chatgpt
回合: 最終交接
狀態: 已交接，停止作業；量測已完成，文件修正待 Lead
完成項目: 47 項靜態查核、200 局獨立模擬、5 局完整 replay、10 局原生工具交叉比對、原始資料封存。
未完成或不確定: 原作者四分位算法、R-032 正式決議來源、靜態文件矛盾修正；外部 SEC 連結沿用上一輪紀錄，本次未重新查證；原作者 /tmp 腳本未取得。
需要審查的地方: 見下方；不代表整體 PR 可合併。
附檔: simulation-evidence.tar.gz（原始 CSV、summary.json、實際執行腳本）
=== 回報結束 ===

## 版本與範圍
- Repo: siegfydj/chipwar2026
- 寫入分支: ai/codex-night-batch
- 本次交接前分支 HEAD: a3821de08d83308f42aa383b30a1d32876872abb
- 量測基準 main: 764f74565a28228a9e8683dd5474d0abe350dd43
- 原始交接所在 commit: 4061c34d8971b44f4ae8364d308aca2e52eb2797
- 原始報告 commit: df041b6151aea5b027d1d545d18e4e762609d412
- 重現腳本 commit: a229ea553ef2768b30b7cf68b554f15392ed8f83
- 補充報告 commit: faaca52b37e8e79418ddd6279a507d22cefedf25
- PR #113 docs/pr012-fab-trading：查核 HEAD b5e97315d8619ac22915f1d8f63eba6d13a2ae7b。
- PR #114 docs/pr018-comeback-run：查核 HEAD 6f3d31e26843d72df639006fe1f67eb3f49da9dd。
- PR #115 研究筆記引用：2c213ce2d44aa5a4845d1e150d1b025331c330cf，非本次正式審查目標。
- 原報告 report.md 及 followup.md 保持原樣；以下量測結果取代其中「尚未重跑」的狀態，而不覆寫原始記錄。

## 真實量測（已完成）
TSMC、normal、competent、none/mid 各 seed 1–100，5 CPU workers，Python 3.13.5，15.972 秒含複驗。原始 CSV 200 資料列；完整 replay 5/5，原生 simulate.run 結局/日期/節點比對 10/10。
| 統計 | none | mid |
|---|---:|---:|
| 存活 | 91 | 56 |
| 流動性破產 | 8 | 40 |
| 淨值破產 | 0 | 4 |
| 下市 | 1 | 0 |
| 被併購 | 0 | 0 |
| 失敗率 | 9% | 44% |
| 存活平均廠數 | 28.54945 | 29.01786 |
| 存活平均舊廠數 | 24.71429 | 25.5 |
| 失敗平均廠數 | 20 | 18.27273 |
| 失敗平均舊廠數 | 18.66667 | 16.86364 |
| 失敗年份 min | 2002 | 2002 |
| 中位數 | 2014 | 2013 |
| Q3 inclusive | 2018 | 2014 |
| Q3 exclusive | 2020.5 | 2014 |
| max | 2026 | 2030 |

F14/F15 已重現，F16 原文為約略值（依上述精確值），F17 的 44% 已重現；門檻本身見原報告。C09 除 none Q3=2019 外均重現，Q3 需作者交代算法。不可把量測一致視為玩法有效或 PR 整體通過。

## 原始證據與重現
simulation-evidence.tar.gz 原始檔案封存，沒有改寫逐局內容：
- factcheck.csv：SHA256 83261f92fd8b819c26f3571041fee3a0055e270b08863f85508bdc74aa6a0c7f
- summary.json：完整統計、replay 與交叉比較
- chipwar-factcheck-reproduce-archive.py：實際執行的腳本，內含當時 Linux 固定路徑。
- tar.gz SHA256 a0b982ffa815413fb48ba4d2257f0873f0cc7835cb70be188afe0afc29e9df9e；Git blob 3771f324ecf97de4cb40e8f01af2f3628e6835b6。
原始碼由擁有者提供 git archive ZIP，上一輪核對 commit 註記及 chipwar/data tree、simulate.py blob；Windows CRLF 正規化後一致。最初 clone DNS 失敗已由 ZIP 解除。封存腳本的 SHA 欄位是固定值，需在執行前自行驗證 checkout/tree，不可把欄位當驗證。以下為 Lead/代理環境重現參考，不要求擁有者執行：
~~~bash
git fetch origin main ai/codex-night-batch
git worktree add --detach /tmp/chipwar-factcheck-764f745 764f74565a28228a9e8683dd5474d0abe350dd43
mkdir -p /mnt/data /tmp/chipwar-factcheck-evidence
tar -xzf ai/inbox/2026-11-24-docs-factcheck/simulation-evidence.tar.gz -C /tmp/chipwar-factcheck-evidence
sha256sum /tmp/chipwar-factcheck-evidence/factcheck.csv
git -C /tmp/chipwar-factcheck-764f745 rev-parse HEAD
python /tmp/chipwar-factcheck-evidence/chipwar-factcheck-reproduce-archive.py
~~~
在 Linux 使用獨立工作目錄且避免覆蓋原始封存；腳本會輸出至 /mnt/data/chipwar-factcheck-results。上述是重現指令而非本次另行執行。既有 reproduce.py 也可在乾淨 Git worktree 使用 --repo/--out/--workers 0，但它不是實際執行的 archive 版本，且沒有原生交叉比較。

## 未完成事項 / Lead 接手
- PR #113 F04 營運費公司倍率、F06/F13 觀察與推論、F12 exit 年度語義、手續費公式單位一致。
- PR #114 C07/C08 上市條件及估值分母、C14 原型與旗標區別、C15 可虛構化非強制及特殊角色關閉行為、C17 高管倍率範圍、C18 R-032 正式來源、C21 未驗證推論、C23 WorldSpec 未實作軸與跨公司延續。
- C09 none Q3 2019 的算法不明，保留差異。原作者 /tmp 腳本未取得，不影響已完成獨立量測。
- C01：followup.md 保存先前回報的 SEC URLs；本次僅封存，未獨立重新查證外部網頁，中央 Lead 如採用應核驗來源。不得把外部指控當事實。
- 尚未確認 PR 最新 HEAD 或作者修正狀態，審查僅限上述固定版本。
- 結論 CHANGES_REQUIRED（文件事實與證據範圍），未批准合併。無需擁有者提供其他本地模擬或人工操作。

## 停止條件
依擁有者最後指令，僅在原任務 inbox 新增交接及證據，不修改原檔、不開 PR、不 merge、不推 main。完成遠端回讀即停止，全部後續由中央 Lead Agent 統籌。
