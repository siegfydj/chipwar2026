# 交接：2026-11-25-r030-balance-retest

> **狀態：blocked。** 等 R-030 所有偏移軸（事件、節點、對手、目錄里程碑、人物、經濟）都合併進 `main` 才開始。Claude 會在 `ai/TASKS.md` 把狀態改成 todo，並在下方【現況】填入要用的 main SHA；在那之前請勿執行。

【目標】R-030 史實偏移模式所有軸接上後，做一次完整的平衡重測：8 家公司 × 4 種偏移 × 2 種機器人 × 200 seed＝12,800 局，另加研發懲罰掃描，交回原始 CSV 與彙整表。**只量，不調。**

【背景】
- 專案 `siegfydj/chipwar2026`：Python 引擎的晶圓代工經營遊戲（1987～2030）。偏移（offset）：`none`（史實）、`small`、`mid`、`big`。
- 失敗＝結局不是 `term`（破產 `bankruptcy`、下市 `delisting`、被併購 `acquisition`）。機器人 `competent`（稱職）與 `spam`（一直蓋廠，應明顯更差）。
- 平衡目標（`docs/design/HISTORY_MODE_FX.md` 第 261 行附近，第 12 條）：偏移「中」下台積電失敗率 5～15%、其餘公司與偏移「無」相差 ±10pp、擺爛機器人仍失敗。擁有者 2026-11-24 裁示：所有軸接上後再整體調，所以這次量完由 Claude 依數據提出調整。
- 可對照的舊數據：`ai/handoffs/2026-11-24-night-baseline-matrix.md`、`2026-11-24-night-rd-penalty-sweep.md` 及其回報（PR #118、#119），還有 `night-matrix-<公司>`、`night-rdsweep-<公司>` 各分片（若已交回，見 `ai/inbox/`）。每局只由自己的 seed 決定，與工作程序數、分片無關。

【限制】
- 使用【現況】寫的 main SHA；回報時寫出實際 `git rev-parse HEAD`。
- **不修改**任何既有檔案。只新增 `ai/inbox/2026-11-25-r030-balance-retest/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。只量，不調參，也不建議數值。
- **必須能實際執行 repo 的 checkout**。如果環境拿不到 repo 或跑不動 Python，直接回「無法完成」並寫明原因，**不要**改寫成靜態推導或估算，也不要編造任何數字（先前兩個夜間任務因此 blocked）。

【現況】
- 要用的 main SHA：（待 Claude 填入）
- T20 基準 ref：（待 Claude 填入）
- 工具：`tools/night_matrix.py`（`run`、`summarize`），說明在檔頭。1 局約 0.26 CPU 秒；主矩陣約 55 CPU 分鐘，研發掃描約 50 CPU 分鐘。`--workers 0` 用滿所有 CPU。

【請求】
1. `python -m pytest -q` 全部通過、`python -m chipwar.lint` 0 errors、`python tools/t20_compare.py --base-ref <基準 ref，由 Claude 填在【現況】>` PASS（偏移「無」應與史實逐位元相同）。任一項不過就停下回報，不要繼續量。
2. 主矩陣：
   ```
   D=ai/inbox/2026-11-25-r030-balance-retest/files; mkdir -p $D
   python tools/night_matrix.py run --out $D/matrix.csv --seeds 1-200 --companies all \
       --offsets none,small,mid,big --policies competent,spam --workers 0
   python tools/night_matrix.py summarize $D/matrix.csv > $D/summary_matrix.md
   ```
3. 研發懲罰掃描（稱職機器人，7 個值 × 2 偏移 × 8 公司 × 100 seed＝11,200 局；值與 2026-11-24 的分片相同，可直接對照）：
   ```
   python tools/night_matrix.py run --out $D/rdsweep.csv --seeds 1-100 --companies all \
       --offsets none,mid --policies competent --workers 0 \
       --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35
   python tools/night_matrix.py summarize $D/rdsweep.csv > $D/summary_rdsweep.md
   ```
4. 重現性檢查：用 `night_matrix.run_job` 重跑台積電 `mid`、`competent`、seed 1～5，與 CSV 對應列逐欄相同（`mcap`、`cash` 四捨五入到小數 2 位）。
5. 用 CSV 算出（算式與樣本數都要寫）：
   - A. 公司 × 偏移 × 機器人：局數、失敗數、失敗率、95% Wilson 信賴區間。
   - B. 稱職機器人：每家公司 small／mid／big 減 none 的失敗率差（pp），並標出超出 ±10pp 的格子。
   - C. 台積電 `mid` 稱職機器人失敗率是否落在 5～15%。
   - D. 稱職機器人失敗局的失敗年份分布（每個公司 × 偏移：最小、Q1、中位、Q3、最大）與三種失敗類型占比。
   - E. 研發掃描：每個值 × 偏移 × 公司的失敗率表。
   - 與舊數據（若有）對照：同一格的差異。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA 與耗時、第 1 步檢查結果、表 A～E、重現性檢查、三點只描述數據的觀察。
- 原始檔放在 `ai/inbox/2026-11-25-r030-balance-retest/files/`，以草稿 PR 只新增這個目錄；沒有推送權限就貼 `report.md`，並說明 CSV 無法附上。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-25-r030-balance-retest
代理: chatgpt-a
回合: 1
狀態: 完成｜部分完成｜無法完成
完成項目:
未完成或不確定:
需要審查的地方:
來源數: 0
附檔:
=== 回報結束 ===
```
