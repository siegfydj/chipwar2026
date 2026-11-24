=== 回報 ===
任務: 2026-11-24-night-baseline-matrix
代理: codex
回合: 1
狀態: 部分完成
完成項目: 已讀 ai/codex-night-batch 的交接單；確認指定來源 HEAD 4061c34d8971b44f4ae8364d308aca2e52eb2797；檢閱 night_matrix.py、test_night_tools.py、simulate.py、公司清單與平衡目標；只在指定 inbox 目錄新增 run_baseline.py；已在隔離的合成資料 fixture 驗證分析器能檢核 12,800 列、10 列重現性比對並產生 A～D 表（此為程式邏輯測試，非遊戲實測）。
未完成或不確定: 正式前置 pytest 未執行；12,800 局正式矩陣未執行；尚無真實 matrix.csv、summary.md；重現性實測未執行；A～D 失敗率、Wilson 信賴區間、失敗年份、目標對照均無真實數據。容器不能解析 github.com，且本地沒有 chipwar2026 checkout，因此不能在本次環境跑原始程式。不能由 GitHub 讀取權限推定本地執行權限。既有 GitHub Actions 的測試不能代替本矩陣。
需要審查的地方: 需在原始工具可執行的環境檢查完整測試、12,800 列原始 CSV、10 列逐欄重現性、A～D 算式與 95% Wilson 區間；確認實跑 git rev-parse HEAD；此稿不得視為已完成量測或通過平衡目標。
來源數: 0
附檔: report.md、run_baseline.py；matrix.csv 與 summary.md 尚無，無法附上
=== 回報結束 ===

# 2026-11-24 Night Baseline Matrix — 部分完成報告

## 1. 基準來源與執行狀態

- Repository: `siegfydj/chipwar2026`
- 指定來源分支：`ai/codex-night-batch`
- GitHub 讀取確認的來源 HEAD SHA：`4061c34d8971b44f4ae8364d308aca2e52eb2797`
- 預定樣本：8 公司 × 4 偏移（none/small/mid/big）× 2 機器人（competent/spam）× 200 seed = **12,800 局**。
- 來源公司 ID：tsmc, umc, chartered, samsung, globalfoundries, smic, intel_foundry, startup。
- 真正量測環境的 `git rev-parse HEAD`：**未取得**。此處引用的是遠端分支 HEAD，不可當作模擬執行期間的 HEAD。
- 正式量測耗時：**未取得**。不得引用原交接單的 CPU 時數估計為本次實跑結果。
- 正式前置測試 `python -m pytest -q tests/test_night_tools.py`：**未執行**；不得稱 9 tests passed。來源 PR #116 描述的先前測試不是本次測試。
- 環境障礙：本地容器沒有 repo checkout；`git ls-remote https://github.com/siegfydj/chipwar2026.git` 因 DNS 無法解析 github.com 而失敗。透過已授權 GitHub 連線能讀原始程式，但無法把 connector 連線視作容器 git clone 能力。

## 2. 表 A：公司 × 偏移 × 機器人失敗率及 Wilson 95% CI

**狀態：未完成，無原始 CSV，所有 64 組資料未量測。**

待實測時計算：`n = 該組遊戲總局數`、`k = outcome != term 的局數`、`p=k/n`，使用 `z=1.959963984540054`：

`d = 1+z²/n`、`center=(p+z²/(2n))/d`、`half=z×sqrt(p(1-p)/n+z²/(4n²))/d`，95% CI = `[center-half, center+half]`。預期每格 `n=200`，需由 CSV 實際驗證。

## 3. 表 B：稱職機器人相對 none 的失敗率差

**狀態：未完成。** 以每家公司 `100×[k(X)/n(X)−k(none)/n(none)] pp` 分別比較 small、mid、big 與 none。無數據時不填 0 或估值。

## 4. 表 C：目標對照

**狀態：未完成，不可標示是或否。**

- 台積電 competent/mid：`5 ≤ 100×k_mid/n_mid ≤ 15`。
- 其餘 7 公司 competent/mid 相對 none：`abs(100×[k_mid/n_mid−k_none/n_none]) ≤ 10`（pp）。
- 每家公司 × 各偏移的 spam：`k_spam > 0`。
- 是否符合皆應由實測 CSV 求得，不以舊 PR 或手動試跑數字代替。

## 5. 表 D：稱職機器人失敗年份與類型占比

**狀態：未完成。** 只取 competent 且 outcome != term 的列；每偏移先合併 8 家，再按公司分組。年份取 `year` 的西元年；Q1/Q3 採含端點線性插值、median 採中位數，列 min/Q1/median/Q3/max；bankruptcy/delisting/acquisition 各占 `該類型失敗數/本組失敗局數`。無失敗則表格應填 `-`，不是 0%。

## 6. 重現性檢查

**正式測試未完成。** 指定 TSMC、mid、seed 1～5，兩種機器人共 10 列重跑，逐欄比較原矩陣中對應列。只有一致才可寫 PASS。

## 7. 已實施的產物與驗證範圍

新增 `run_baseline.py`，可在具有完整 repo checkout 的環境執行以下步驟（無外部套件安裝）：

1. 前置 pytest（增加 `-p no:cacheprovider` 與 `PYTHONDONTWRITEBYTECODE=1`，避免產生既有原始碼目錄的 cache 檔）。
2. 完整矩陣（嚴格使用 `--workers 0`，不分片），輸出 `files/matrix.csv`。
3. 原工具 `summarize`，輸出 `files/summary.md`。
4. TSMC/mid/seed 1～5 × 2 政策的獨立重跑，輸出 `files/repro_check.csv` 並以 CSV 欄位字串逐一比對。
5. 檢查 12,800 列、64 格各 200 seed、唯一性、結局種類；自 CSV 產生表 A～D、觀察事實、測試紀錄與耗時，寫入 `report.md`。

分析器只以**隔離合成資料**進行控制流程測試，確認 12,800 列輸入與 10 列重新核對能完成報表；測試所用人工局數與失敗率均非 Chipwar 真實遊戲輸出、未提交，也不構成實際 benchmark。

## 8. 可重現操作

在指定原始基準分支的完整工作樹內，將此新增腳本置於原路徑後，自 repo 根目錄執行：

```bash
python ai/inbox/2026-11-24-night-baseline-matrix/run_baseline.py
```

**注意：** 該腳本的矩陣工具使用寫入模式建立輸出，僅可在這個任務目錄下尚無 `report.md`、`files/matrix.csv`、`files/summary.md`、`files/repro_check.csv` 的乾淨輸出位置執行；已存在的檔案不可直接重跑覆寫。此草稿 PR 已包含本報告 `report.md`，故若要在工作樹執行，須先在另一個乾淨工作樹或新分支、同樣指定路徑下跑測試並以**新增**方式帶回產物；不能修改本草稿 PR 的既有檔案。

依照不得修改任何既有檔案的限制，本回合不刪除、不覆寫、不合併、不推 main，不提交任何偽造的 matrix.csv / summary.md。

## 9. 觀察到的事實（限已確認事實）

1. 交接單明列完整基準矩陣預期 12,800 局。
2. 原工具的 `--workers 0` 以 `os.cpu_count()` 選擇 worker 數。
3. 原工具以 `outcome != term` 定義失敗，輸出包含破產、下市與併購等分類。
4. 指定來源 branch `ai/codex-night-batch` 在讀取時的遠端 HEAD 為 `4061c34d8971b44f4ae8364d308aca2e52eb2797`。
5. 在本次環境無真實遊戲矩陣數據，因此沒有任何可據以計算或推論的失敗率、平衡達標率與失敗年份分布。

**本報告結論僅為「部分完成」，不得當成測量成功。**
