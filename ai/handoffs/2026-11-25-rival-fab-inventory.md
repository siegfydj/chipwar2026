# 交接：2026-11-25-rival-fab-inventory

【目標】盤點遊戲中各家代工廠在真實歷史上的晶圓廠（廠址、年份、節點、所有權變動），交回一份 JSON 與簡短報告，讓 PR-012 買賣晶圓廠的「出清清單」以真實廠點為主；真實資料不夠的地方標出來，之後改用虛構廠點。**只做研究，不改程式與資料。**

【背景】
- 專案 `siegfydj/chipwar2026`：晶圓代工經營遊戲（1987～2030）。設計文件 `docs/design/decisions/PR-012-fab-trading.md`（PR #113，分支 `docs/pr012-fab-trading`）決議 9：擁有者 2026-11-25 裁示出清清單以真實史實晶圓廠為主，不足才虛構。
- 遊戲裡的公司（`chipwar/data/competitors.json` 的對手，以及當對手出現的台積電）：`tsmc` 台積電、`umc` 聯電、`chartered` 特許半導體、`samsung` 三星（只算晶圓代工）、`globalfoundries` 格芯、`smic` 中芯、`intel_foundry` 英特爾晶圓代工。
- 遊戲的節點名稱只有這些：`2um, 1.5um, 1um, 0.8um, 0.5um, 0.35um, 0.25um, 0.18um, 0.13um, 90nm, 65nm, 40nm, 28nm, 16nm, 10nm, 7nm, 5nm, 3nm, 2nm`。真實節點請對應到最接近的一個，並保留原始寫法。
- 遊戲重視「好玩」勝過完全還原史實，但這份盤點本身要求**每筆都有來源**，交回後由 Claude 與遊戲資料核對。

【限制】
- 只讀、只回報：不修改 repo 內任何既有檔案。只新增 `ai/inbox/2026-11-25-rival-fab-inventory/` 底下的檔案，不 merge、不推 `main`。
- 範圍：12 吋與 8 吋為主，6 吋以下只在 1987～2000 年間有營運才列。不列封測廠、研發中心、純記憶體或 IDM 自用廠（三星、英特爾只列對外代工用的廠，分不清就列並標 `foundry_use: "uncertain"`）。
- 每一筆至少一個可公開存取的來源（公司年報、官方新聞稿、SEC／證交所申報、政府公告優先；新聞報導次之；Wikipedia 只能當線索，不能是唯一來源）。查不到就填 `null` 並在 `notes` 說明，**不要猜**。
- 只寫公司與廠房的事實，不寫個人、不評論、不引用傳聞。
- 年份一律寫西元年（能查到季就寫季）。

【請求】
1. 對上面 7 家公司，逐一列出每座晶圓廠：
   - `company`（上列 id）、`fab_name`（官方名稱，例如 Fab 12A）、`city`、`country`、
   - `wafer_size_mm`（150／200／300）、
   - `opened`（量產年，`{year, quarter|null}`）、`closed`（關閉年或 null）、
   - `node_range`（`{first, last}`，用遊戲節點名稱；另附 `node_raw` 原始寫法）、
   - `ownership`：所有權變動列表，每筆 `{year, from, to, type: "acquired"|"sold"|"merged"|"spun_off"|"jv", note}`（例如特許被 ATIC 併入格芯、聯電併購日本廠、英特爾把廠轉為代工等），
   - `foundry_use`：`"yes" | "no" | "uncertain"`，
   - `sources`：`[{title, url, publisher, date}]`，
   - `notes`。
2. 每家公司另寫一段摘要：真實廠點數量、哪些年份沒有任何可用廠點（例如遊戲開局年早於該公司成立、或廠房資料查不到），這些就是需要虛構的缺口。
3. 特別標出「適合當出清清單的真實事件」：廠房實際被出售、併購、轉手或關閉的案例（公司、廠、年份、買方、來源）。只列有來源的事實，不推測價格。

【回傳格式】
- `ai/inbox/2026-11-25-rival-fab-inventory/fabs.json`：`{"generated": "YYYY-MM-DD", "fabs": [...], "transfers": [...], "gaps": [{company, years, reason}]}`。
- `ai/inbox/2026-11-25-rival-fab-inventory/report.md`：回報區塊在最前面；接著每家公司一段摘要、轉手事件表、缺口表、查不到或來源互相矛盾的項目。
- 以草稿 PR 只新增上述檔案；環境無法推送時，把 `report.md` 全文和 `fabs.json` 全文貼在回覆裡。

【回報】（必填，放在回覆最前面）
```
=== 回報 ===
任務: 2026-11-25-rival-fab-inventory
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
