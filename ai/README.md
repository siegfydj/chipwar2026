# ai/：派給其他 AI 的工作

本專案派給 ChatGPT、Gemini、Perplexity、Grok、Copilot 的工作全部放在這裡。llm-router 只提供共用規則（回報區塊格式）與工具 `hub.py`。

| 路徑 | 內容 |
| --- | --- |
| `TASKS.md` | 任務清單與狀態 |
| `handoffs/<任務 ID>.md` | 交接單。能連 GitHub 的 AI 直接讀這裡和交接單【先讀】列出的專案檔案；其他 AI 由使用者貼上全文 |
| `inbox/` | 使用者把 AI 的回覆（文字或圖片）丟進來，檔名隨意 |
| `outputs/<任務 ID>/` | Claude 從 inbox 歸檔的原始回覆（`<代理>-r<回合>.md`、`files/`）與審查紀錄 `review.md` |

## 流程

1. Claude 寫交接單到 `handoffs/`，並在 `TASKS.md` 加一列。
2. 對能連 GitHub 的 AI，只要說：「讀 siegfydj/chipwar2026 的 `ai/handoffs/<任務 ID>.md`，照做。」不能連的就貼全文。
3. AI 的回覆開頭必須有回報區塊（格式見 llm-router 的 `docs/report-block.md`，每份交接單結尾也附了）。
4. 使用者把回覆丟進 `inbox/`，對 Claude 說「去檢查 repo」。
5. Claude 執行 llm-router 的 `python3 hub.py check --repo <本 repo 路徑>`：歸檔到 `outputs/`、`TASKS.md` 改為 review；再逐一審查、寫 `review.md`，把可用成果放進正式位置，需要修正就寫下一回合交接。

注意：Gemini 一個對話只能附一個 repo，而且是匯入當下的快照；交接單有更新時要重新匯入。
