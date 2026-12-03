# 本專案版規則 — chipwar2026

- 規則包版本：`DIRECTOR-WORK 3.0.0`（commit `5f8c8f6`，本機路徑 `/home/antigravity/siegfydj/director-work`）
- 運作模式：`general`（一般模式，PO 於 2026-12-03 選定）
- 配套逆向工具庫：`REA 7.0.0`（`/home/antigravity/siegfydj/rea`；本專案為原創遊戲，一般無需逆向，僅在 PO 明確要求時使用且不複製任何受保護資產）

只寫和規則包不同的地方；沒寫的照 `/home/antigravity/siegfydj/director-work/docs/xx`。

| 規則包位置 | 本專案的做法 | 來源（PO-xx / DD-xx） |
|---|---|---|
| `docs/07` 驗收與品質 | 嚴守 **Acceptance Stop Rule**：平衡驗收未達標立刻停止回報，絕不擅改數值或放寬門檻；非 `term` 結局一律計為失敗並分欄呈現；UMC / GF 2018 研發決策分支在 PO 手動試玩前嚴禁改動。UI 採 BeOS-first 視覺方向。 | PO-04（`HANDOFF.md` §2 / §2a） |
| `docs/08` Git 與部署 | 維持 Private repo，絕不改公開或重試 GitHub Pages；部署由 Cloudflare Pages 接管 `main`。**嚴禁直接 push 至 `main`**，所有改動必須走 feature branch + PR；Draft/validation PR 須經指定審查者審查，禁止自我核准。 | PO-04（`HANDOFF.md` §0 / §2 / §4） |
| `BOOTSTRAP` 第 4 步 | 總監段落先寫於本機排除的 `CLAUDE.local.md`（不污染 repo 版控），是否另建 `CLAUDE.md` 開立 `OD-01` 問 PO。 | DD-02 / OD-01 |
| `BOOTSTRAP` 第 6 步 | 非 Claude Desktop 環境無私人 Artifact 網頁工具；依備援規範使用 `DIRECTOR/PO_PENDING.md` 與聊天，並記 `PO_PAGE_URL: NONE reason=not_claude_desktop_no_artifact_db`。 | DD-03 |
| `docs/08` 輸出位置 | 測試與建置暫存輸出放於 repo 外的 `/home/antigravity/director-outputs/chipwar2026`。 | DD-04 |
