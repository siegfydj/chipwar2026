# 交接：2026-11-25-r030-balance-retest（V2 平衡驗證）

> **狀態：blocked。** 等 R-030 剩餘三軸（目錄里程碑、人物、經濟）合併進 `main` 才開始（擁有者 2026-11-24、2026-11-25 裁示：所有軸接上後再整體調）。Claude 會在 `ai/TASKS.md` 改成 todo，並在【現況】填入 V2 SHA；在那之前請勿執行。
>
> 2026-11-27 Claude 依 V1 夜間批次結果（48,400 局，`ai/outputs/2026-11-24-central-cloud-v1/review.md`）改寫本單，取代原本的「R-030 平衡重測」版本。

## 1. 版本與資料分離（最重要）

| 代號 | 引擎 | 內容 | 用途 |
|---|---|---|---|
| V1 | `4061c34` | 事件＋節點軸，無對手軸 | 已驗收、凍結。只當對照組 |
| #127 量測 | main `d102845`＋修正分支 | 對手軸＋研發加價改史實年＋開局 8 季事件不動 | 診斷用，已凍結（`ai/inbox/2026-11-27-rd-offset-balance/`） |
| **V2** | 【現況】填入的單一 main SHA | R-030 全部軸 | 本任務 |

規則：
- V2 所有局數必須來自同一個 SHA。中途 main 有變動也不換；若必須換，整批重跑並改用新目錄。
- 輸出只放在 `ai/inbox/v2-balance-<SHA 前 7 碼>/`。每個分片目錄要有 `source_sha.txt`、`python_version.txt`、`manifest.json`（列數與 CSV 的 SHA-256），格式同 V1 的中央交付。
- 報告中的失敗率**只用 V2 的列計算**。與 V1、#127 的比較只能放在獨立的「對照」表，標明各自 SHA 與樣本數，不得加總、平均或合併分母。
- 不修改任何引擎、資料或設定檔；只量不調，也不建議數值（調整由 Claude 依數據另開 PR）。

## 2. 量測設定

- 使用 V2 SHA 上 `chipwar/data/config.json` 的預設值，不加 `--set`（研發掃描除外）。報告要列出實際的 `history_offset`、`rd_early_penalty_per_year`、`fx.enabled` 值。2026-11-27 時 main 的值為：`opening_quarters`＝8、`rd_shift_cost_per_year`＝0、`rd_early_penalty_per_year`＝0.35、`fx.enabled`＝false。
- GIGO 特殊卡（PR #128）預設關閉，V2 不開。之後若要開，另做獨立量測。
- 樣本數：決策格（稱職機器人 × none／mid）每格 **300 seed**。#127 的經驗是 seed 1–100 全部達標、換成 101–300 就不達標，100 局不足以下結論。
- 機器人 `competent`、`spam`；失敗＝結局不是 `term`。

## 3. 請求（依序；任一步不過就停下回報）

1. 閘門：`python -m pytest -q` 全過、`python -m chipwar.lint` 0 errors、`python tools/t20_compare.py --base-ref <T20 基準 ref>` PASS（偏移「無」逐位元相同）。
2. **主矩陣**：8 公司 × 4 偏移（none、small、mid、big）× 2 機器人。稱職 seed 1–300，擺爛 seed 1–100（8×4×300＋8×4×100＝12,800 局）。
   ```
   D=ai/inbox/v2-balance-<SHA7>/files; mkdir -p $D
   python tools/night_matrix.py run --out $D/matrix_competent.csv --seeds 1-300 --companies all \
       --offsets none,small,mid,big --policies competent --workers 0
   python tools/night_matrix.py run --out $D/matrix_spam.csv --seeds 1-100 --companies all \
       --offsets none,small,mid,big --policies spam --workers 0
   ```
3. **事件消融（偏移「中」，稱職，seed 1–100）**：TSMC、SMIC、Chartered、Startup 四家（V1 只做 TSMC、UMC、Startup；SMIC 和 Chartered 是 #127 後仍超出 ±10pp 的兩家）。事件清單由 V2 SHA 的 `tools/night_event_ablation.py` 產生，**依公司不同**，不要套用別家的數量。
4. **研發係數掃描（稱職，none／mid，seed 1–100）**：`config.rd_early_penalty_per_year=0.25,0.30,0.35`，只做這三個值（V1 已證明 0–0.20 讓 TSMC 失敗率低於 5%）。
5. **匯率格（R-030 驗收第 8 條、R-022 第 418 行）**：`--set fx.enabled=true`，8 公司 × none／mid × 稱職 × seed 1–100。
6. 重現性：每家公司 mid、competent、seed 1–10 重跑，與 CSV 逐欄相同。

估計總量約 12,800＋1,800×4（依實際事件數）＋4,800＋1,600 ≈ 26,000 局，以 V1 的 0.26 CPU 秒／局估約 2 CPU 小時。

## 4. 報告內容（只描述數據）

- A. 公司 × 偏移 × 機器人：局數、失敗數、失敗率、95% Wilson 區間。
- B. 稱職：每家 small／mid／big 減 none（pp），同時給差值的 95% 區間，標出點估計超出 ±10pp 的格，以及區間整個在 ±10pp 外的格（兩種分開標）。
- C. TSMC mid 稱職失敗率與 Wilson 區間，是否落在 5–15%。
- D. 失敗年份分布（最小、Q1、中位、Q3、最大；**寫明分位數方法**）與三種失敗類型占比。
- E. 消融：每個事件 − `__none__` 的差（pp），每格 n＝100，標明不是顯著性檢定。
- F. 研發掃描與匯率格的失敗率表。
- G. 對照表（獨立）：同一格在 V1、#127、V2 的數字並列，各標 SHA 與 n。

## 5. 執行方式

- 建議由中央 Lead Agent（chatgpt-a）以 GitHub Actions 執行，沿用 V1 中央流程的做法（固定 SHA checkout、Python 版本固定、分片、manifest、只在手動 dispatch 時跑模擬）。V1 的 `night-batch-cloud.yml` 寫死 V1 SHA，**不要直接重用**；請在 `ai/central-v2-<SHA7>` 分支新增 V2 專用 workflow，SHA 由輸入參數帶入，並在報告列出 run 編號。
- 不合併、不推 `main`。以草稿 PR 交回，只新增 `ai/inbox/v2-balance-<SHA7>/` 與該 workflow。
- 拿不到 repo 或跑不動就回「無法完成」，不要估算或編造數字。

## 6. 交回後 Claude 會做的事

1. 驗收：列數、雜湊、抽樣重算（不重跑整批）。
2. 依 B、C 判斷是否達標。不達標時依 E 找出主要事件，再提出偏移相關參數的修正 PR，修正後的量測用新的 SHA 與新目錄（V2.1），不與 V2 合併。
3. 必查問題：Chartered、Startup 在偏移「中」反而比「無」容易的原因；SMIC 偏移後變難的原因。

## 【現況】

- V2 SHA：（待 Claude 填入；R-030 剩餘三軸合併後）
- T20 基準 ref：（待 Claude 填入）
- 2026-11-27 main：`6bae466`（含事件、節點、對手軸、#127 修正；尚缺目錄里程碑、人物、經濟三軸）

## 【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-25-r030-balance-retest
代理: chatgpt-a
回合: 1
狀態: 完成｜部分完成｜無法完成
引擎 SHA:
Actions run:
完成項目:
未完成或不確定:
需要審查的地方:
附檔:
=== 回報結束 ===
```
