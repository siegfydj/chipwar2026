# 中央 Lead Agent 交接：2026-11-24-night-baseline-matrix

```text
=== 回報 ===
任務: 2026-11-24-night-baseline-matrix
代理: codex
回合: 3（中央 Lead Agent 交接）
狀態: 部分完成（正式執行已回報成功；原始數據尚未進入 GitHub、未獨立審查）
完成項目: 交接單及來源工具已讀；執行器及防覆寫續跑器已提交；使用者在本地完整跑完 12,800 局，回報 COMPLETE / 12,800 rows / 192.755 秒 / 16 CPU；本交接只新增專屬 inbox 檔案。
未完成或不確定: 真實 matrix.csv、summary.md、repro_check.csv、report_completed.md 與 logs 尚未提交至 GitHub；本代理無法直接讀取使用者 G: 磁碟；未獨立核對實際失敗率、CI、表 A–D、重現性 CSV 與 log；PR 描述仍保留舊的受阻狀態。
需要審查的地方: 取得並保存既有本地實測檔；對 12,800 列、64 組、Wilson 95% CI、差值、目標對照、失敗年份與 10 列重現性進行獨立驗證；確認 SHA 與保護既有檔案。
來源數: 0
附檔: GitHub 上的 report.md、run_baseline.py、run_baseline_continue.py、本交接檔；使用者本地實測檔尚未同步。
=== 回報結束 ===
```

## 0. 交接宣告與不可違反事項

**使用者最新指示（2026-11-24）：本任務改由中央 Lead Agent 統籌。原代理停止新增工作；不再要求使用者在本地電腦執行任何模擬。** 本文件為唯一新增的收尾交接成果。此後不再自主開發、跑測試、追加 PR 或修改報告；後續全部交由中央 Lead Agent。

嚴禁修改任何既有檔案；只允許在本任務專屬 `ai/inbox/2026-11-24-night-baseline-matrix/` 下增加檔案。不 merge、不推 main、不調參、不重寫歷史、不覆寫或刪除已取得的真實輸出，不以合成或推測數據補缺。PR #118 保持 Draft 待 Lead 審查。

## 1. 身份、Branch、SHA、PR

| 類別 | 已確認值 | 說明 |
|---|---|---|
| Repo | `siegfydj/chipwar2026` | Private GitHub repo |
| 原任務 | `2026-11-24-night-baseline-matrix` | 完整 8 公司 × 4 偏移 × 2 策略 × 200 seed |
| 原交接單位置 | `ai/handoffs/2026-11-24-night-baseline-matrix.md` | 在**原始 commit** 上可讀；現行來源分支已移除、拆成 8 份子任務 |
| 原始交接 SHA | `4061c34d8971b44f4ae8364d308aca2e52eb2797` | 此 SHA 含原始交接單及工具 |
| 原始分支 | `ai/codex-night-batch` | 交接前遠端 HEAD：`651237b0e14431375658ad39ca8279e460d66944` |
| 本次執行/提交分支 | `ai/codex-night-baseline-matrix-report-20261124` | **不是 main** |
| 使用者實跑顯示的 HEAD | `762151b354c07d8e2bcc47ce3a8912a0e5a5e8a6` | 來自使用者貼出的 PowerShell stdout |
| PR | [#118](https://github.com/siegfydj/chipwar2026/pull/118) | Open、Draft、未合併；base = `ai/codex-night-batch` |
| 本交接寫入前 PR HEAD | `762151b354c07d8e2bcc47ce3a8912a0e5a5e8a6` | 本交接 commit 會使 PR HEAD 前進，請以 GitHub 新 commit 為準 |
| 實跑本地 checkout | `G:\Repos\chipwar2026` | 僅有路徑及終端輸出，代理無法存取該磁碟 |

## 2. 真實已完成的量測 — 證據與邊界

使用者提供的 PowerShell 原始輸出：

```text
PS G:\Repos\chipwar2026> python ai/inbox/2026-11-24-night-baseline-matrix/run_baseline_continue.py
warning: unable to find all commit-graph files
warning: unable to find all commit-graph files
Source HEAD: 762151b354c07d8e2bcc47ce3a8912a0e5a5e8a6 | branch: ai/codex-night-baseline-matrix-report-20261124 | CPUs: 16
Only creating new paths under G:\Repos\chipwar2026\ai\inbox\2026-11-24-night-baseline-matrix
warning: unable to find all commit-graph files
COMPLETE: G:\Repos\chipwar2026\ai\inbox\2026-11-24-night-baseline-matrix\report_completed.md rows= 12800 elapsed_s= 192.755
```

- **已知實際事實：** 本地執行器回報 `COMPLETE`，輸出列數 `12800`，CPU 數 `16`，執行器總耗時 `192.755 秒`。commit-graph 警告沒有阻止此次執行。
- **從原始碼可核對的成功路徑：** `run_baseline_continue.py` 只有在前置 pytest、`night_matrix.py run --workers 0`、`summarize`、獨立重跑、12,800 列/64 組驗證、TSMC mid seed 1–5 兩策略共 10 列逐欄比對、追蹤檔無變更等步驟成功後才輸出 `COMPLETE`。
- **仍不能聲稱已獨立驗證：** 本代理沒有得到真實 CSV、正式 log、完成報告的原文；無法見證其數值、哈希、信賴區間或每項測試明細。不能將已觀察的 `COMPLETE` 等同於中央 Lead 完成獨立審核。

正式結果的 **預期本地檔案路徑**（由已讀執行器原始碼確定，並非 GitHub 現存檔證據）：

```text
ai/inbox/2026-11-24-night-baseline-matrix/
  report.md                  # GitHub 上既有，早期受阻報告；勿覆寫
  run_baseline.py            # GitHub 上既有
  run_baseline_continue.py   # GitHub 上既有
  report_completed.md        # 使用者本地已由 COMPLETE 路徑產生；GitHub 尚未提交
  files/
    matrix.csv               # 使用者本地真實 12,800 局輸出；GitHub 尚未提交
    summary.md               # 使用者本地原工具彙整；GitHub 尚未提交
    repro_check.csv          # 使用者本地 10 局重跑結果；GitHub 尚未提交
    test_night_tools.log
    matrix_run.log
    summary_run.log
    repro_run.log
```

**真實資料保留原則：** 原地保留以上既有本地檔案，不要求重新模擬，不刪除、不清理、不覆寫、不製造假的 CSV。若中央 Lead 有取得既有檔案的渠道，應先保存原始位元組及核對檔案雜湊；當前 GitHub 連線只能確認遠端尚未取得成果，無法代表本地不存在。

## 3. GitHub 已提交成果與尚未移交的成果

交接寫入前，PR #118 已有且只包含下列三個新增檔：

1. `ai/inbox/2026-11-24-night-baseline-matrix/report.md`：早期受阻及 A–D 計算定義，**並非實跑後報告**。
2. `ai/inbox/2026-11-24-night-baseline-matrix/run_baseline.py`：第一版量測/報表工具，既有 `report.md` 會阻擋其輸出；勿在現有工作樹重跑覆寫。
3. `ai/inbox/2026-11-24-night-baseline-matrix/run_baseline_continue.py`：續跑器，採全新輸出路徑及防覆寫檢查；使用者這次成功執行的是此檔。

此次交接只另新增 `LEAD_HANDOFF_2026-11-24.md`；不修改上述檔案，也**不**將 `report_completed.md` 或其他尚未取得原始內容的檔案偽造提交。

## 4. 尚待中央 Lead Agent 統籌的事項

1. **保全原始實測檔：** 先找回使用者此次 `COMPLETE` 所產生的 `matrix.csv`、`summary.md`、`repro_check.csv`、`report_completed.md`、四份 log。此為**資料交接**，不是要求使用者重新執行模擬。沒有既有檔案就明確標記無法驗證。
2. **驗證數據完整性：** 確認 12,800 列、唯一組合及 `8×4×2=64` 組各 `n=200`、結局種類及 seed 範圍。
3. **獨立統計審核：** A 每組失敗率及 Wilson 95% CI；B competent 的各偏移相對 none 差值（pp）；C TSMC mid 5–15%、其餘公司 mid vs none ±10pp、spam 各偏移有失敗；D competent 失敗年份 min/Q1/median/Q3/max 及破產/下市/併購占比。未看到原始 CSV 不推估任何百分比或結論。
4. **重現性與來源：** 依 `repro_check.csv` 核對 TSMC/mid seeds 1–5 的兩種政策，共 10 列逐欄一致；檢視 `test_night_tools.log` 的實際結果，記錄 `git rev-parse HEAD` `762151b...`，並確認遊戲/工具程式碼相對 `4061c34...` 沒有差異。
5. **後續 PR 管理由 Lead 決策：** PR #118 目前為 Draft，PR body 還是早期「未量測」狀態；在原始數據歸檔、審查通過前不要當作完成，也不要 merge 或推 main。請注意來源分支已把原任務拆成 8 個公司任務，避免把完整矩陣重複統計或誤認為不同資料集。
6. **邊界：** 本代理現停止；後續新增提交、審查、子任務協調均由中央 Lead Agent 接手。

## 5. 可重現指令 — 供中央 Lead 審計使用，不是要求使用者執行

### 只讀檢查（無需重跑）

```powershell
git rev-parse HEAD
git status --short
Get-ChildItem ai/inbox/2026-11-24-night-baseline-matrix/files
Get-Content ai/inbox/2026-11-24-night-baseline-matrix/report_completed.md
Get-Content ai/inbox/2026-11-24-night-baseline-matrix/files/test_night_tools.log -Tail 30
Get-Content ai/inbox/2026-11-24-night-baseline-matrix/files/matrix_run.log -Tail 30
```

### 原本已成功使用的指令（**只作 provenance，不要求再次執行**）

```powershell
python ai/inbox/2026-11-24-night-baseline-matrix/run_baseline_continue.py
```

該程式所執行的矩陣核心命令：

```text
python tools/night_matrix.py run --out ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv --seeds 1-200 --companies all --offsets none,small,mid,big --policies competent,spam --workers 0
python tools/night_matrix.py summarize ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv
python tools/night_matrix.py run --out ai/inbox/2026-11-24-night-baseline-matrix/files/repro_check.csv --seeds 1-5 --companies tsmc --offsets mid --policies competent,spam --workers 0
```

**重要：不應在已有實測輸出的目錄再次執行上述寫入命令。** 目前原始檔應留存供中央 Lead 接收與審計。不得要求使用者重新跑 12,800 局。

## 6. 原交接與任務拆分提醒

- 原交接單永久定位（固定來源 commit）：https://github.com/siegfydj/chipwar2026/blob/4061c34d8971b44f4ae8364d308aca2e52eb2797/ai/handoffs/2026-11-24-night-baseline-matrix.md
- 原任務定義 12,800 局；`ai/codex-night-batch` 後來新增 `2026-11-24-night-matrix-{tsmc,umc,chartered,samsung,globalfoundries,smic,intel_foundry,startup}.md` 8 份交接，各 1,600 局，改由 Claude 合併。應由 Lead 決定採單次整體結果或各公司切片，不重複計數。
- PR #118：https://github.com/siegfydj/chipwar2026/pull/118

## 7. 最終停止宣告

此交接僅記錄已發生的事實及已取得實測結果的**所在位置**，未再執行模擬。自本文件新增完成起，原代理不再追加任何工作。中央 Lead Agent 接管後續資料保全、驗證、GitHub 審查與跨任務協調。
