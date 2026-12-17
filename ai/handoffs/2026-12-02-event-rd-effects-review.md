# 交接單：事件研發成本效果審查（2026-12-02 試玩回報）

- 負責：chatgpt-go（唯讀審查，不改 code）
- 驗證者：Claude
- 分支：`claude/project-thread-m4t4zz`（PR 見 TASKS）

## 背景

擁有者試玩回報：事件除了扣錢，看不出有其他影響，希望「加碼投資」能降低之後的研發成本或加快研發。
Claude 已做：

1. 事件對話框把每個選項的非現金效果（良率、信任、需求、對手進度等）顯示成小標籤。
2. 新增事件效果路徑 `company.rd_cost_mult`（研發成本倍率，可帶 `duration` 季數）。
3. 在 18 個科技／研發相關事件選項加了這個效果。**預設關閉**（`config.json` 的 `event_rd_effects.enabled=false`），平衡通過前不影響遊戲。

## 請你做

讀 `chipwar/data/events.json`，找所有 `"path": "company.rd_cost_mult"` 的效果，逐一回答：

1. 這個選項（投資或觀望）配這個倍率與季數合理嗎？倍率 < 1 是研發變便宜，> 1 是變貴。建議值寫成表格：事件 id、選項序號、現值、建議值、一句理由。
2. 還有哪些事件選項適合加研發效果（例如人才、稅抵減、技術移轉類），最多列 8 個，同樣附建議值。
3. 不要提「完全照歷史」的理由；本遊戲以好玩為先，歷史只是參考。

## 交付

一份 Markdown 回覆，貼回給使用者即可；Claude 會放到 `ai/inbox/2026-12-02-event-rd-effects-review/report.md` 並審查。
