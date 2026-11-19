# AI 任務

狀態：todo → review（已收到回覆，待 Claude 審查）→ done／blocked。交接單在 `handoffs/<任務>.md`。

| 任務 | 負責 | 狀態 | 說明 |
| --- | --- | --- | --- |
| 2026-11-18-requirements-inventory | chatgpt | done | 功能盤點與初版需求清單草稿；回覆後由 Claude 整合進 `REQUIREMENTS.md`。驗證者不得是實作者，審查可請 gemini 或使用者。交接單：`handoffs/2026-11-18-requirements-inventory.md`。2026-11-19 Claude 審查後整合為 R-001～R-027，見 `outputs/2026-11-18-requirements-inventory/review.md`；原始回覆在 PR #80 |
| 2026-11-19-pr82-workstation-shell-fixes | chatgpt | todo | 修正 PR #82 工作站介面外殼（R-026，與 R-020 相容）：深色模式對比、教學相容、移除雙畫風與「BeOS」字樣、總覽改視窗式、工作區 #28394A 等。驗證者：Claude。交接單：`handoffs/2026-11-19-pr82-workstation-shell-fixes.md` |
