# PO 待決頁 — chipwar2026
UPDATED: 2026-12-03 07:40 +0000
回覆方式：本環境為 Google Antigravity（非 Claude Desktop），無私人 Artifact 網頁，因此本檔即為唯一待決頁本機帳。請直接在聊天回覆（例如「OD-01：A；OD-03：先看 PR #132」）或直接填寫下方 ANSWER 欄。總監每一輪會先讀本檔與聊天中未處理的回答（`docs/03`）。

## 未關閉

ID: OD-01
CREATED: 2026-12-03 07:40
STATUS: open
QUESTION: 是否要新增可版控的 `CLAUDE.md` 或修改 `.gitignore`，並請指定本機 commit 使用的 git `user.name` 與 `user.email`？
OPTIONS: A 維持現狀（`CLAUDE.local.md` 與 `DIRECTOR/` 僅留於 `.git/info/exclude`，不動版控），並提供 git 身分 / B 將 `.claude/settings.local.json`、`DIRECTOR/` 寫入 `.gitignore` 並建立 `CLAUDE.md`（走 feature branch，不直推 `main`） / C 暫沿用系統預設 `Antigravity <noreply@github.com>` 且不動版控
RECOMMENDED: 建議 A：不更動 repo 追蹤檔案，並確保未來 feature branch commit 作者正確。
IMAGES: NONE
SOURCE: NONE
ANSWER: 
RESOLUTION: 

ID: OD-02
CREATED: 2026-12-03 07:40
STATUS: open
QUESTION: 是否核准 `DIRECTOR/ACTIVE_WORKSTREAMS.md` 的工作線編制草案，以及是否要在 `.claude/settings.local.json` 安裝選用 `hook_guard.py`？
OPTIONS: A 初衷卡鎖定後先開 1 條 Worker 線，暫不裝 `hook_guard.py` / B 同 A，並同時安裝 `hook_guard.py`（remind 提醒模式） / C 依 PO 指定自訂線數與防護
RECOMMENDED: 建議 A：等第 14 步初衷卡鎖定再決定實際開線數，並在 Antigravity 下避免多裝無效 hook。
IMAGES: NONE
SOURCE: NONE
ANSWER: 
RESOLUTION: 

ID: OD-03
CREATED: 2026-12-03 07:40
STATUS: open
QUESTION: 遠端目前有 4 個 Draft PR（#132 接單卡牌戰、#130 R6-I 獎勵矩陣、#128 T21-C5 GIGO 特殊卡、#84 Negotiation Stage V3 美術），哪些屬於其他線不可動、哪些要交給本總監檢視或接續？
OPTIONS: A 先由總監唯讀盤點四個 PR 狀態與依賴關係後回報，未核准前絕不改動任何現有分支 / B 指定特定 PR 交由本總監接續（請在回覆填 PR 編號） / C 四個 PR 維持他線管理，本總監直接自 `main` 規劃獨立的新階段工單
RECOMMENDED: 建議 A：先低成本釐清四個 PR 的現況與衝突邊界，避免跨線踩踏。
IMAGES: NONE
SOURCE: NONE
ANSWER: 
RESOLUTION: 

ID: OD-04
CREATED: 2026-12-03 07:40
STATUS: open
QUESTION: `chipwar2026` 本階段（初衷卡第一階段）最優先想達成的目標是什麼？
OPTIONS: A 審查與收斂現有 Draft PR（含 #132 / #130 / #128 / #84） / B 依 `REQUIREMENTS.md` 推進下一個尚未實作的功能階段 / C 先整理專案現況與回歸測試，暫不開新功能
RECOMMENDED: 建議於第 14 步談需求時與另兩專案一起排定優先序。
IMAGES: NONE
SOURCE: NONE
ANSWER: 
RESOLUTION: 

## 待預覽（看過真實畫面才選；不發待答、不編 B 號）

- BeOS UI 細節與美術立繪（如 Negotiation Stage V3）：需待真實畫面截圖對照後再由 PO 挑選。

## 已關閉

ID: CH-00
CREATED: 2026-12-03 07:38
STATUS: closed
QUESTION: 要使用一般模式還是小白模式？
OPTIONS: A 一般模式（先建置再談需求，技術問題由 PO 決定） / B 小白模式（快速路徑直接談需求，技術事總監照預設決定）
RECOMMENDED: 建議一般模式（多專案並行且含工具鏈設定）。
IMAGES: NONE
SOURCE: 聊天
ANSWER: (Recommended) General mode (一般模式) — complete DIRECTOR/ setup first, then align on requirements; technical choices (workstreams, tooling, settings) are surfaced to me
RESOLUTION: 已於 2026-12-03 07:38 +0000 登記為 PO-02，寫入 `director_work.json`（`mode: general`）與 `DIRECTOR_OPERATING_RULES.md`。
