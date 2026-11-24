# 交接：2026-11-24-night-rdsweep-globalfoundries

【目標】掃描研發早期懲罰係數 `rd_early_penalty_per_year`（目前 0.35），回報「格芯（`globalfoundries`）」在各係數值、各偏移下的失敗率。共 2,100 局。

【背景】
- 專案 `siegfydj/chipwar2026`：晶圓代工經營遊戲。偏移模式（R-030）下，偏移「中」的失敗率遠高於目標；已知原因之一是研發成本在早期的懲罰。這次**只量，不調**。
- 失敗＝結局不是 `term`。稱職機器人 `competent`；擺爛機器人 `spam` 應該仍然失敗。平衡目標（`docs/design/HISTORY_MODE_FX.md` 第 261 行）：偏移「中」下台積電失敗率 5～15%、其餘公司與偏移「無」相差 ±10pp、擺爛機器人仍失敗。
- 這一片只含這家公司；8 家公司的片合併後才是完整掃描，合併由 Claude 做。

【限制】
- 使用分支 `ai/codex-night-batch`（含本任務用的工具）；PR 合併後改用 `main`。回報時寫出實際使用的 commit SHA（`git rev-parse HEAD`）。
- **不修改**任何既有檔案（`chipwar/`、`tests/`、`web/`、`tools/`、`docs/`、`REQUIREMENTS.md`、`ai/TASKS.md` 等）。只新增 `ai/inbox/2026-11-24-night-rdsweep-globalfoundries/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。只量，不調參，也不建議數值；看不懂或跑不動的地方寫進【回報】的「未完成或不確定」，不要猜。
- 這是拆分後的其中一片，其他片由別的任務處理；只做這一片，不要補做其他片。
- 係數由工具在記憶體內覆寫，不要改 `chipwar/data/config.json`。

【現況】
- 工具：`tools/night_matrix.py`（`--set` 語法與 `tools/sweep.py` 相同，每個值是一個 variant）。1 局約 0.26 CPU 秒，這一片約 9 CPU 分鐘。
- 參數位置：`chipwar/data/config.json` 的 `rd_early_penalty_per_year`（目前 0.35）。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常（沒有 pytest 又不能安裝就略過，並在回報註明）。
2. 執行：
   ```
   D=ai/inbox/2026-11-24-night-rdsweep-globalfoundries/files; mkdir -p $D
   python tools/night_matrix.py run --out $D/competent_globalfoundries.csv --seeds 1-100 --companies globalfoundries --offsets none,mid \
       --policies competent --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
   python tools/night_matrix.py run --out $D/spam_globalfoundries.csv --seeds 1-50 --companies globalfoundries --offsets none,mid \
       --policies spam --set config.rd_early_penalty_per_year=0.00,0.10,0.15,0.20,0.25,0.30,0.35 --workers 0
   python tools/night_matrix.py summarize $D/competent_globalfoundries.csv $D/spam_globalfoundries.csv > $D/summary_globalfoundries.md
   ```
3. 驗算：下列指令的輸出，必須與 `competent_globalfoundries.csv` 中 `variant=config.rd_early_penalty_per_year=0.35`、`offset=none`、seed 1 的列相同（`mcap`、`cash` 四捨五入到小數 2 位）；不一致就回報，不要自行解釋：
   ```
   python - <<'EOF'
   import sys; sys.path.insert(0, 'tools'); sys.path.insert(0, '.')
   import simulate
   print(simulate.run(1, False, 'competent', 'normal', 'globalfoundries', 'none'))
   EOF
   ```
4. 用 CSV 算出（算式與樣本數都要寫）：
   - A. 每個係數值（共 7 個）：稱職機器人在 none 與 mid 的失敗率，以及 mid 減 none（pp）。
   - B. 每個係數值：擺爛機器人在 none 與 mid 的失敗率。
   - C. 每個係數值：稱職機器人在 mid 的失敗年份中位數與失敗類型占比。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA 與耗時、表 A／B／C、驗算結果、三點只描述數據的觀察。
- 原始檔放在 `ai/inbox/2026-11-24-night-rdsweep-globalfoundries/files/`。以草稿 PR 只新增 `ai/inbox/2026-11-24-night-rdsweep-globalfoundries/` 底下的檔案（`report.md` 與 `files/`）；沒有推送權限就把 `report.md` 貼在回覆裡，並說明檔案無法附上。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-rdsweep-globalfoundries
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
