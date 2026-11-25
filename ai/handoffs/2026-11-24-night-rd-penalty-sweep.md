# 交接：2026-11-24-night-rd-penalty-sweep

【目標】掃描研發早期懲罰係數 `rd_early_penalty_per_year`（目前 0.35），回報各值對各公司、各偏移失敗率的影響。

【背景】
- 專案 `siegfydj/chipwar2026`：晶圓代工經營遊戲。偏移模式（R-030）下，偏移「中」的失敗率遠高於目標；已知原因之一是研發成本在早期的懲罰。這次**只量，不調**。
- 失敗＝結局不是 `term`。稱職機器人 `competent`；擺爛機器人 `spam` 應該仍然失敗。
- 平衡目標（`docs/design/HISTORY_MODE_FX.md` 第 261 行）：偏移「中」下台積電失敗率 5～15%、其餘公司與偏移「無」相差 ±10pp、擺爛機器人仍失敗。

【限制】
- 使用分支 `ai/codex-night-batch`；PR 合併後改用 `main`。回報實際 commit SHA。
- **不修改**任何既有檔案（含 `chipwar/data/config.json`；掃描由工具在記憶體內覆寫）。只新增 `ai/inbox/2026-11-24-night-rd-penalty-sweep/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。不要建議最終數值或判定「哪個值該採用」；只回報數據與目標對照的算式。看不懂的寫進「未完成或不確定」。

【現況】
- 工具：`tools/night_matrix.py`（`--set` 語法與 `tools/sweep.py` 相同，每個值是一個 variant）。1 局約 0.26 CPU 秒；下列兩步共 16,800 局（7 個值），約 73 CPU 分鐘。
- 參數位置：`chipwar/data/config.json` 的 `rd_early_penalty_per_year`（目前 0.35）。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常。
2. 執行（`D=ai/inbox/2026-11-24-night-rd-penalty-sweep/files; mkdir -p $D`）：
   ```
   python tools/night_matrix.py run --out $D/competent.csv --seeds 1-100 --companies all --offsets none,mid \
       --policies competent --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
   python tools/night_matrix.py run --out $D/spam.csv --seeds 1-50 --companies all --offsets none,mid \
       --policies spam --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
   python tools/night_matrix.py summarize $D/competent.csv $D/spam.csv > $D/summary.md
   ```
3. 驗算：0.35 這一組的結果要與 `ai/inbox/2026-11-24-night-baseline-matrix`（若已存在）或 `tools/simulate.py --company tsmc --seed 1` 的現行結果一致；不一致就回報，不要自行解釋。
4. 用 CSV 算出：
   - A. 每個係數值（共 7 個）：台積電稱職機器人在 none 與 mid 的失敗率（含樣本數）。
   - B. 每個係數值（共 7 個）：其餘 7 家公司「mid 失敗率 − none 失敗率」（pp），並列出絕對值最大的公司與數值。
   - C. 每個係數值（共 7 個）：擺爛機器人在 none 與 mid 的失敗率。
   - D. 目標對照表：每個係數值是否滿足三項目標（是／否＋算式）。
   - E. 失敗年份中位數隨係數的變化（稱職、mid、各公司）。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA、耗時、表 A～E、三到五點只描述數據的觀察。
- 原始檔 `files/competent.csv`、`files/spam.csv`、`files/summary.md`。以草稿 PR 只新增 `ai/inbox/2026-11-24-night-rd-penalty-sweep/` 底下的檔案；無推送權限就貼 `report.md` 並說明。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-rd-penalty-sweep
代理: codex
回合: 1
狀態: 完成｜部分完成｜無法完成
完成項目:
未完成或不確定:
需要審查的地方:
來源數: 0
附檔:
=== 回報結束 ===
```
