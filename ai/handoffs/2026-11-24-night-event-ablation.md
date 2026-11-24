# 交接：2026-11-24-night-event-ablation

【目標】在偏移「中」下，逐一隔離事件軸上的每個事件（共 65 個），量出哪些事件單獨存在就會推高失敗率；三家公司各做一次。

【背景】
- 專案 `siegfydj/chipwar2026`：晶圓代工經營遊戲。R-030 史實偏移模式會移動事件的發生時間；偏移「中」的失敗率遠高於目標，需要知道是哪些事件貢獻最多（已知嫌疑之一是事件 `intel_audit`）。這次**只量，不調**。
- 失敗＝結局不是 `term`（破產、下市、被併購）。
- 「隔離」的意思：事件軸有 `fixed`（43 個固定日期）與 `window`（22 個視窗）兩組事件；每個變體只保留其中一個事件、其他全部移除；另有 `__none__`（全部移除）與 `__all__`（原樣）兩個對照。節點軸預設關閉，只量事件軸。

【限制】
- 使用分支 `ai/codex-night-batch`；PR 合併後改用 `main`。回報實際 commit SHA。
- **不修改**任何既有檔案。只新增 `ai/inbox/2026-11-24-night-event-ablation/` 底下的檔案。不 merge、不推 `main`。
- 不安裝新套件，不需要網路。不要建議如何修改事件；只回報數據。看不懂的寫進「未完成或不確定」。

【現況】
- 工具：`tools/night_event_ablation.py`（`run`、`summarize`），說明在檔頭。67 個變體 × 100 seed = 6,700 局／公司，1 局約 0.26 CPU 秒，三家公司共約 87 CPU 分鐘。

【請求】
1. `python -m pytest -q tests/test_night_tools.py` 先確認工具正常。
2. 執行（`D=ai/inbox/2026-11-24-night-event-ablation/files; mkdir -p $D`）：
   ```
   for c in tsmc umc startup; do
     python tools/night_event_ablation.py run --out $D/ablation_mid_$c.csv --offset mid --company $c --seeds 1-100 --workers 0
     python tools/night_event_ablation.py summarize $D/ablation_mid_$c.csv > $D/summary_$c.md
   done
   ```
3. 每家公司：依「相對 `__none__` 的失敗率增加（pp）」由高到低列出全部變體（含樣本數）；標出增加 ≥ 10pp 的事件（n=100 時標準誤約 5pp，所以這是約兩個標準誤的門檻，請在報告裡寫明）。
4. 跨公司：列出在三家公司都 ≥ 10pp 的事件，以及只在其中一家出現的事件。
5. 附上 `__all__` 與 `__none__` 的失敗率，並說明「所有單一事件增加量加總」與 `__all__` 的差距（只列數字，不解釋原因）。
6. 特別列出 `intel_audit` 在各公司的結果。

【回傳格式】
- 回報區塊在最前面，再接 `report.md`：SHA、耗時、三家公司的排名表、跨公司表、第 5、6 項的數字，以及只描述數據的觀察。
- 原始檔 `files/ablation_mid_*.csv`、`files/summary_*.md`。以草稿 PR 只新增 `ai/inbox/2026-11-24-night-event-ablation/` 底下的檔案；無推送權限就貼 `report.md` 並說明。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-24-night-event-ablation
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
