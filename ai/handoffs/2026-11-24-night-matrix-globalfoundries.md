# 交接：2026-11-24-night-matrix-globalfoundries

【目標】跑基準平衡矩陣中「格芯（`globalfoundries`）」這一片：4 種偏移 × 2 種機器人 × 200 個 seed = 1,600 局，交回原始 CSV 與彙整表。

【背景】
- 專案 `siegfydj/chipwar2026`：Python 引擎的晶圓代工經營遊戲（1987～2030）。偏移（offset）是 R-030 史實偏移模式：`none`（史實）、`small`、`mid`、`big`。
- 失敗＝結局不是 `term`（破產 `bankruptcy`、下市 `delisting`、被併購 `acquisition`）。機器人 `competent`（稱職）與 `spam`（一直蓋廠，應該明顯更差）。
- 每局結果只由自己的 seed 決定，與工作程序數、分片方式無關。全部 8 片合併後就是完整基準；合併由 Claude 做。
- 這次**只量，不調**。平衡目標（`docs/design/HISTORY_MODE_FX.md` 第 261 行）：偏移「中」下台積電失敗率 5～15%、其餘公司與偏移「無」相差 ±10pp、擺爛機器人仍失敗。

【限制】
- 使用分支 `ai/codex-night-batch`（含本任務用的工具）；PR 合併後改用 `main`。回報時寫出實際使用的 commit SHA（`git rev-parse HEAD`）。
- **不修改**任何既有檔案（`chipwar/`、`tests/`、`web/`、`tools/`、`docs/`、`REQUIREMENTS.md`、`ai/TASKS.md` 等）。只新增 `ai/inbox/2026-11-24-night-matrix-globalfoundries/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。只量，不調參，也不建議數值；看不懂或跑不動的地方寫進【回報】的「未完成或不確定」，不要猜。
- 這是拆分後的其中一片，其他片由別的任務處理；只做這一片，不要補做其他片。

【現況】
- 工具：`tools/night_matrix.py`（`run`、`summarize`），說明在檔頭。1 局約 0.26 CPU 秒，這一片約 7 CPU 分鐘；`--workers 0` 用滿所有 CPU。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常（沒有 pytest 又不能安裝就略過，並在回報註明）。
2. 在 repo 根目錄執行：
   ```
   D=ai/inbox/2026-11-24-night-matrix-globalfoundries/files; mkdir -p $D
   python tools/night_matrix.py run --out $D/matrix_globalfoundries.csv --seeds 1-200 --companies globalfoundries \
       --offsets none,small,mid,big --policies competent,spam --workers 0
   python tools/night_matrix.py summarize $D/matrix_globalfoundries.csv > $D/summary_globalfoundries.md
   ```
3. 重現性檢查：另跑下列指令，輸出的 5 列必須與 CSV 中 `offset=mid`、`policy=competent`、seed 1～5 的列逐欄相同（`mcap`、`cash` 在 CSV 中四捨五入到小數 2 位）：
   ```
   python - <<'EOF'
   import sys; sys.path.insert(0, 'tools'); sys.path.insert(0, '.')
   import night_matrix as nm
   for s in range(1, 6):
       print(nm.run_job(((), 'globalfoundries', 'mid', 'competent', s)))
   EOF
   ```
4. 用 CSV 算出下列表格（算式與樣本數都要寫）：
   - A. 偏移 × 機器人：局數、失敗數、失敗率、95% Wilson 信賴區間。
   - B. 稱職機器人：偏移 small／mid／big 的失敗率減偏移 none 的失敗率（pp）。
   - D. 稱職機器人失敗局的失敗年份分布（每個偏移：最小、Q1、中位、Q3、最大）與三種失敗類型的占比。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA 與耗時、表 A／B／D、重現性檢查結果、三點只描述數據的觀察。
- 原始檔放在 `ai/inbox/2026-11-24-night-matrix-globalfoundries/files/`。以草稿 PR 只新增 `ai/inbox/2026-11-24-night-matrix-globalfoundries/` 底下的檔案（`report.md` 與 `files/`）；沒有推送權限就把 `report.md` 貼在回覆裡，並說明檔案無法附上。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-matrix-globalfoundries
代理: chatgpt
回合: 1
狀態: 完成｜部分完成｜無法完成
完成項目:
未完成或不確定:
需要審查的地方:
來源數: 0
附檔:
=== 回報結束 ===
```
