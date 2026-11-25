# 交接：2026-11-24-night-baseline-matrix

【目標】在離峰時段用全部 CPU 跑完整平衡基準矩陣（8 家公司 × 4 種偏移 × 2 種機器人 × 200 個 seed，共 12,800 局），交回原始 CSV 與彙整表。

【背景】
- 專案 `siegfydj/chipwar2026`：Python 引擎的晶圓代工經營遊戲（1987～2030）。偏移（offset）是 R-030 史實偏移模式：`none`（史實）、`small`、`mid`、`big`。
- 失敗＝結局不是 `term`（破產 `bankruptcy`、下市 `delisting`、被併購 `acquisition`）。機器人 `competent`（稱職）與 `spam`（一直蓋廠，應該明顯更差）。
- 每局結果只由自己的 seed 決定，與工作程序數、分片方式無關（`tests/test_night_tools.py` 驗證過）。
- 這份基準之後要拿來做平衡調整與設計判斷；**這次只量，不調**。

【限制】
- 使用分支 `ai/codex-night-batch`（含本任務用的工具）；PR 合併後改用 `main`。回報時寫出實際使用的 commit SHA（`git rev-parse HEAD`）。
- **不修改**任何既有檔案，不改 `chipwar/`、`tests/`、`web/`、`tools/`、`docs/`、`REQUIREMENTS.md`。只新增 `ai/inbox/2026-11-24-night-baseline-matrix/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件（只用標準函式庫與專案現有檔案）。不需要網路。
- 不要自行判斷「該不該調參」或建議數值；只回報數據與算式。看不懂或跑不動的地方寫進【回報】的「未完成或不確定」，不要猜。

【現況】
- 工具：`tools/night_matrix.py`（子指令 `run`、`summarize`），說明在檔頭。1 局約 0.26 CPU 秒，全矩陣約 55 CPU 分鐘；`--workers 0` 用滿所有 CPU。
- 平衡目標（來源：`docs/design/HISTORY_MODE_FX.md` 第 261 行）：偏移「中」下台積電失敗率 5～15%、其餘公司與偏移「無」相差 ±10pp、擺爛機器人仍失敗。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常（失敗就停下來回報）。
2. 在 repo 根目錄執行：
   ```
   mkdir -p ai/inbox/2026-11-24-night-baseline-matrix/files
   python tools/night_matrix.py run --out ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv \
       --seeds 1-200 --companies all --offsets none,small,mid,big --policies competent,spam --workers 0
   python tools/night_matrix.py summarize ai/inbox/2026-11-24-night-baseline-matrix/files/matrix.csv \
       > ai/inbox/2026-11-24-night-baseline-matrix/files/summary.md
   ```
   若環境可以同時開多個工作，可改成 `--shard i/4`（i=1..4）分開跑再把 CSV 合併，結果必須與不分片相同。
3. 重現性檢查：任選台積電、偏移 `mid`、seed 1～5，另跑一次，與矩陣內對應的列逐欄比對，應完全相同。
4. 用 CSV 算出下列表格（算式與樣本數都要寫）：
   - A. 每家公司 × 偏移 × 機器人的失敗率（含 95% 信賴區間，簡單的 Wilson 區間即可）。
   - B. 稱職機器人：每家公司「偏移 X 的失敗率 − 偏移 none 的失敗率」（pp）。
   - C. 目標對照：台積電在 mid 是否落在 5～15%；其餘公司在 mid 與 none 差是否 ≤10pp；擺爛機器人在各偏移是否仍有失敗。只列「是／否」與算式，不下結論。
   - D. 稱職機器人失敗局的失敗年份分布（各偏移合併與分公司：最小、四分位、中位、最大）與三種失敗類型的占比。

【回傳格式】
- 回報區塊在最前面，再接 `report.md` 正文：標題、使用的 SHA 與耗時、表 A～D、重現性檢查結果、三到五點「觀察到的事實」（只描述數據）。
- 原始檔：`files/matrix.csv`、`files/summary.md`（若分片，另附各分片 CSV）。以 PR 方式（草稿）只新增 `ai/inbox/2026-11-24-night-baseline-matrix/` 底下的檔案；沒有推送權限就把 `report.md` 貼在回覆裡，並說明 CSV 無法附上。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-baseline-matrix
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
