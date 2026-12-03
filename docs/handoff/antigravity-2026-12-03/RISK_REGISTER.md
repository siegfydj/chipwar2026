# RISK_REGISTER — chipwar2026

| ID | 風險 | 影響 | 可能性 | 對策 | 負責人 | 狀態 |
|---|---|---|---|---|---|---|
| R-01 | 本環境為 Google Antigravity（未安裝 `claude` CLI），無法跑 `context_probe.py` 與 `claude plugin list`。 | 25 萬壓縮門檻實效與 plugin token 基準為 `NOT_VERIFIED`。 | 高（環境限制） | 照實標記 `NOT_VERIFIED`；切回 Claude Code/Desktop 時補驗。 | 總監 | OPEN |
| R-02 | 遠端目前同時有 4 個活躍 Draft PR（#132、#130、#128、#84），且歷史上由不同 AI 帳號分段推進。 | 未確認歸屬前若動到他線 PR 或重複實作，會造成衝突或違背 `HANDOFF.md` 規則。 | 高 | 已開立 `OD-03` 請 PO 明確界定各 PR 歸屬與接手範圍，未確認前絕不碰他線分支。 | 總監 | OPEN |
| R-03 | `HANDOFF.md` 最後更新時間為 `2026-11-17`，但 `main` 已有 `2026-12-02` 的 PR #114/#131 合併記錄與更新後的 `REQUIREMENTS.md`。 | 若只看 `HANDOFF.md` 舊快照會誤判目前專案階段。 | 中 | 以 live git / GitHub PR / `REQUIREMENTS.md` 為最新事實來源，並於開工前核對。 | 總監 | MITIGATED |
| R-04 | 系統全域 `/etc/gitconfig` 預設身分為 `Antigravity <noreply@github.com>`。 | 本機 commit 作者資訊可能與 PO 預期不符。 | 中 | 已開立 `OD-01` 請 PO 指定 git 身分；所有推送皆須 PO 核准且不得直推 `main`。 | 總監 | OPEN |
