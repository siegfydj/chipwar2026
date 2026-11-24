# AI 任務

狀態：todo → review（已收到回覆，待 Claude 審查）→ done／blocked。交接單在 `handoffs/<任務>.md`。

| 任務 | 負責 | 狀態 | 說明 |
| --- | --- | --- | --- |
| 2026-11-18-requirements-inventory | chatgpt | done | 功能盤點與初版需求清單草稿；回覆後由 Claude 整合進 `REQUIREMENTS.md`。驗證者不得是實作者，審查可請 gemini 或使用者。交接單：`handoffs/2026-11-18-requirements-inventory.md`。2026-11-19 Claude 審查後整合為 R-001～R-027，見 `outputs/2026-11-18-requirements-inventory/review.md`；原始回覆在 PR #80 |
| 2026-11-19-pr82-workstation-shell-fixes | chatgpt | todo | 修正 PR #82 工作站介面外殼（R-026）與雙介面（R-028），並與 R-020 教學相容。驗證者：Claude。第 1～3 次交付已審查（`outputs/2026-11-19-pr82-workstation-shell-fixes/review.md`）：教學整合通過；仍需修改。第 4 回合：必修 A 對比度、B 單頁跳轉被頂部列蓋住、D 手機單頁模式教學定位；#74 合併後同步 main（9 處衝突採 #82 版本）。交接單：`handoffs/2026-11-19-pr82-workstation-shell-fixes.md`，修正清單見 review.md §4、§6.4 |
| 2026-11-24-night-baseline-matrix | codex | todo | 離峰全速：8 家公司 × 4 種偏移 × 2 種機器人 × 200 seed（12,800 局）基準矩陣；只量不調。工具 `tools/night_matrix.py`；用分支 `ai/codex-night-batch`。交接單：`handoffs/2026-11-24-night-baseline-matrix.md` |
| 2026-11-24-night-rd-penalty-sweep | codex | todo | 掃描 `rd_early_penalty_per_year`（7 個值 × 8 公司 × none／mid，16,800 局）；只量不調。交接單：`handoffs/2026-11-24-night-rd-penalty-sweep.md` |
| 2026-11-24-night-event-ablation | codex | todo | 偏移「中」逐一隔離 65 個事件（台積電、聯電、新創各 6,700 局）；只量不調。工具 `tools/night_event_ablation.py`。交接單：`handoffs/2026-11-24-night-event-ablation.md` |
| 2026-11-24-pr111-independent-review | codex | todo | 獨立唯讀審查 PR #111（R-030 對手軸）：測試、T20 配對、七個重點檢查。交接單：`handoffs/2026-11-24-pr111-independent-review.md` |
| 2026-11-24-docs-factcheck | codex | todo | 唯讀查核 PR-012（#113）與 PR-018（#114）設計評估文件的【觀察】與數字是否與 main 相符。交接單：`handoffs/2026-11-24-docs-factcheck.md` |
