# 交接：2026-11-24-night-ablation-startup

【目標】在偏移「中」下，對「新創（`startup`）」逐一隔離事件軸上的每個事件（共 65 個，另有 2 個對照變體），量出哪些事件單獨存在就會推高失敗率。6,700 局。

【背景】
- 專案 `siegfydj/chipwar2026`：晶圓代工經營遊戲。R-030 史實偏移模式會移動事件的發生時間；偏移「中」的失敗率遠高於目標，需要知道是哪些事件貢獻最多（已知嫌疑之一是事件 `intel_audit`）。這次**只量，不調**。
- 失敗＝結局不是 `term`（破產、下市、被併購）。
- 「隔離」：事件軸有 `fixed`（43 個固定日期）與 `window`（22 個視窗）兩組事件；每個變體只保留其中一個事件、其他全部移除；另有 `__none__`（全部移除）與 `__all__`（原樣）兩個對照。節點軸預設關閉，只量事件軸。
- 這一片只含這家公司；三家公司（台積電、聯電、新創）的片合併後做跨公司比較，由 Claude 做。

【限制】
- 使用分支 `ai/codex-night-batch`（含本任務用的工具）；PR 合併後改用 `main`。回報時寫出實際使用的 commit SHA（`git rev-parse HEAD`）。
- **不修改**任何既有檔案（`chipwar/`、`tests/`、`web/`、`tools/`、`docs/`、`REQUIREMENTS.md`、`ai/TASKS.md` 等）。只新增 `ai/inbox/2026-11-24-night-ablation-startup/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。只量，不調參，也不建議數值；看不懂或跑不動的地方寫進【回報】的「未完成或不確定」，不要猜。
- 這是拆分後的其中一片，其他片由別的任務處理；只做這一片，不要補做其他片。

【現況】
- 工具：`tools/night_event_ablation.py`（`run`、`summarize`），說明在檔頭。1 局約 0.26 CPU 秒，這一片約 29 CPU 分鐘；`--workers 0` 用滿所有 CPU。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常（沒有 pytest 又不能安裝就略過，並在回報註明）。
2. 執行：
   ```
   D=ai/inbox/2026-11-24-night-ablation-startup/files; mkdir -p $D
   python tools/night_event_ablation.py run --out $D/ablation_mid_startup.csv --offset mid --company startup --seeds 1-100 --workers 0
   python tools/night_event_ablation.py summarize $D/ablation_mid_startup.csv > $D/summary_startup.md
   ```
3. 依「相對 `__none__` 的失敗率增加（pp）」由高到低列出全部變體（含樣本數）；標出增加 ≥ 10pp 的事件（n=100 時標準誤約 5pp，所以這是約兩個標準誤的門檻，請在報告裡寫明）。
4. 附上 `__all__` 與 `__none__` 的失敗率，並說明「所有單一事件增加量加總」與 `__all__` 的差距（只列數字，不解釋原因）。
5. 特別列出 `intel_audit` 的結果。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA 與耗時、第 3 項排名表、第 4、5 項的數字、三點只描述數據的觀察。
- 原始檔放在 `ai/inbox/2026-11-24-night-ablation-startup/files/`。以草稿 PR 只新增 `ai/inbox/2026-11-24-night-ablation-startup/` 底下的檔案（`report.md` 與 `files/`）；沒有推送權限就把 `report.md` 貼在回覆裡，並說明檔案無法附上。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-ablation-startup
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
