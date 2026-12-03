# Decision Register — chipwar2026（append-only；新決定加在對應段落末尾，舊的不刪，被取代的標 SUPERSEDED）

## A. PO 決定（不再詢問）
| ID | 日期時間 | 決定 | 為什麼 | 來源（聊天 / 待決頁 OD-xx / CLAUDE.md） | 狀態 |
|---|---|---|---|---|---|
| PO-01 | 2026-12-03 07:38 +0000 | 以 `director-work`（DIRECTOR-WORK 3.0.0）納管 `pictlogicaff`、`retro_research`、`chipwar2026` 三個專案，並以 `rea` 作為配套逆向分析工具庫。 | PO 明確指定三個目標專案與工具鏈。 | 聊天（初始提示 + 選擇題 A1） | ACTIVE |
| PO-02 | 2026-12-03 07:38 +0000 | 採用一般模式（`general`）：先完成 `DIRECTOR/` 建置，再談需求，技術選項送交 PO 決定。 | PO 於模式選擇題 `CH-00` 選定一般模式。 | 聊天（選擇題 CH-00 / A2） | ACTIVE |
| PO-03 | 2026-12-03 07:38 +0000 | 所有總監回報與 `DIRECTOR/` 紀錄使用繁體中文。 | PO 明確指定回報與文件語言。 | 聊天（選擇題 A3） | ACTIVE |
| PO-04 | 2026-12-03 07:40 +0000（讀到時間） | 沿用 `HANDOFF.md` 既有核心規則：Private repo、Cloudflare Pages 部署、嚴禁直接 push 至 `main`、Acceptance Stop Rule、BeOS-first 視覺方向、保留 UMC/GF 2018 待試玩分支、Draft/validation PR 禁止自我核准。 | 本專案既有規則永遠優先於規則包。 | `HANDOFF.md` | ACTIVE |

## B. 總監決定（可回退，事後記錄）
| ID | 日期時間 | 決定 | 理由 | 影響範圍 | 回退方式 | 驗收案例 | 狀態 |
|---|---|---|---|---|---|---|---|
| DD-01 | 2026-12-03 07:40 +0000 | 將 `DIRECTOR/` 置於專案根目錄 `/home/antigravity/siegfydj/chipwar2026/DIRECTOR/` 並透過 `bootstrap_repo.py` 寫入 `.git/info/exclude`。 | 遵循 DIRECTOR-WORK 3.0.0 R3 預設位置，單一資料夾即可交接且不進版控。 | 本機工作副本與 `.git/info/exclude` | 移除 `DIRECTOR/` 與 `.git/info/exclude` 對應行 | `git -C /home/antigravity/siegfydj/chipwar2026 check-ignore -q DIRECTOR/ → exit 0` 且 `git status --short → 空` | ACTIVE |
| DD-02 | 2026-12-03 07:40 +0000 | 總監段落寫入本機排除的 `CLAUDE.local.md`（不更動版控檔案），是否另建 `CLAUDE.md` 開立 `OD-01` 問 PO。 | `<RULES>` 為本機路徑且未獲 PO 核准更動 repo，符合 BOOTSTRAP 第 4 步第 2 點。 | 本機 `CLAUDE.local.md` 與 `.git/info/exclude` | 刪除 `CLAUDE.local.md` | `git -C /home/antigravity/siegfydj/chipwar2026 check-ignore -q CLAUDE.local.md → exit 0` | ACTIVE |
| DD-03 | 2026-12-03 07:40 +0000 | 非 Claude Desktop 環境無私人 Artifact 網頁工具，待決頁採用 `DIRECTOR/PO_PENDING.md` 加聊天備援，並記 `PO_PAGE_URL: NONE reason=not_claude_desktop_no_artifact_db`。 | 遵守 BOOTSTRAP 第 6 步第 4 點備援規範。 | `DIRECTOR_STATE.md`、`PO_PENDING.md` | 未來切回 Claude Desktop 時補發 Artifact | `python3 -I -X utf8 DIRECTOR/tools/setup_check.py --strict DIRECTOR → exit 0` | ACTIVE |
| DD-04 | 2026-12-03 07:40 +0000 | 指定外部測試與建置輸出目錄為 `/home/antigravity/director-outputs/chipwar2026`。 | 避免測試產物與 `dist/` 覆寫影響工作副本。 | 未來工單輸出路徑 | 改為 PO 指定目錄 | `test -d /home/antigravity/director-outputs/chipwar2026 → exit 0`（首次輸出時建立） | ACTIVE |

## C. 待 PO 決定（鏡像待決頁；以待決頁為準）
| ID | 開立時間 | 問題 | 建議 | 狀態（open / answered / closed） |
|---|---|---|---|---|
| CH-00 | 2026-12-03 07:38 +0000 | 要使用一般模式還是小白模式？ | 建議一般模式（已由 PO 選定並結案） | closed |
| OD-01 | 2026-12-03 07:40 +0000 | 是否需要新增可版控的 `CLAUDE.md` 或修改 `.gitignore`，並確認本機 commit 用的 git 身分？ | 建議維持 `CLAUDE.local.md` + `.git/info/exclude` 不動版控，並請 PO 提供正式 git 姓名與 email。 | open |
| OD-02 | 2026-12-03 07:40 +0000 | 是否核准 `ACTIVE_WORKSTREAMS.md` 的工作線編制草案，以及是否要在 `.claude/settings.local.json` 安裝選用 `hook_guard.py`？ | 建議初衷卡鎖定後先開 1 條 Worker 線，Antigravity 下暫不裝 `hook_guard.py`。 | open |
| OD-03 | 2026-12-03 07:40 +0000 | 遠端現有 4 個 Draft PR（#132、#130、#128、#84）中，哪些歸屬其他 AI 執行線（不得碰觸）、哪些要納入本總監審查或接續？ | 建議先維持唯讀，由 PO 明確劃分各 PR 歸屬與優先順序，避免跨帳號踩踏。 | open |
| OD-04 | 2026-12-03 07:40 +0000 | `chipwar2026` 下一階段（初衷卡第一階段）最希望本總監先處理哪一個目標（例如審查現有 PR、推展特定 T 階段功能、或 UI 修正）？ | 建議於第 14 步談需求時明確鎖定，並維持所有平衡停機規則不變。 | open |
