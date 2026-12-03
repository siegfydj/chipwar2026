# DIRECTOR_STATE — chipwar2026

UPDATED: 2026-12-03 07:40 +0000
PO_PAGE_URL: NONE reason=not_claude_desktop_no_artifact_db
PO_PAGE_PINNED: no reason=not_claude_desktop_no_artifact_db

## 專案概況

- **目標**：晶圓戰爭（chipwar2026）— 1987–2030 回合制半導體晶圓代工經營模擬遊戲（Python 核心引擎 + Pyodide 單檔 Web 版，BeOS-first 視覺方向，Cloudflare Pages 線上版 `https://chipwar2026.pages.dev`）。
- **目前階段**：`main` 最新 commit `34d12fa`（記錄 PR #114、#131 合併）；遠端目前有 **4 個活躍 Draft PR**：
  - `#132` `[Claude] 試玩回報改善＋接單卡牌戰＋借款簡報（新玩法預設關）`（`claude/project-thread-m4t4zz`，最新 CI `46995663876` 成功，耗時 14m06s）
  - `#130` `[ChatGPT][Draft] R6-I campaign reward matrix and resumable collection sidecar`（`ai/r6-campaign-collection-20261129`）
  - `#128` `[Claude] feat(T21-C5): GIGO「垃圾進，垃圾出」特殊卡：規格與引擎（預設關）`（`claude/project-thread-83aqku`）
  - `#84` `[ART DRAFT] Negotiation Stage V3 — BeOS theater, 2 portrait styles, H/T cards (Gate A)`（`art/negotiation-stage-v3`）
  - 目前尚未建立並鎖定 `DIRECTOR/BRIEF.md`。
- **已知 PO 決定**：一般模式（`general`）、繁體中文回報、納管三專案；既有 `HANDOFF.md` 紀律（Private repo、Cloudflare Pages、絕不直推 `main`、Acceptance Stop Rule、BeOS-first、保留 UMC/GF 2018 待試玩分支、Draft PR 禁止自我核准）。
- **repo / 分支 / worktree / 未提交狀態**：`/home/antigravity/siegfydj/chipwar2026`，分支 `main`（`34d12fa`），僅 1 個 worktree，工作樹乾淨；`DIRECTOR/`、`CLAUDE.local.md`、`.claude/settings.local.json` 已加入 `.git/info/exclude`。
- **build 與測試方式、時間**：
  - 靜態檢查：`python3 -B -m chipwar.lint`
  - 自動測試：`python3 -B -m pytest -q`
  - 單檔 Web 建置：`python3 -B tools/build_web.py --out /home/antigravity/director-outputs/chipwar2026/chipwar.html`
  - 實測時間：本 VM 尚未實跑，暫記 `UNKNOWN`（參考 GitHub Actions 完整 `Validate and build Chipwar2026` 約 14 分鐘）。
- **共用重資源**：大量蒙地卡羅平衡掃描（sweep）較耗 CPU，長時模擬應避免並行干擾；一般 lint/pytest 屬輕量。
- **輸出位置與磁碟**：外部輸出目錄 `/home/antigravity/director-outputs/chipwar2026`；磁碟 `/` 剩餘 `85 GiB`（總計 `98 GiB`，使用率 `9%`）。
- **成品怎麼看**：執行 `lint`、`pytest`、`build_web.py` 確認 0 錯誤，並以瀏覽器開啟建置後的 `chipwar.html` 實際檢視 BeOS 介面、中英文切換與核心流程；平衡相關工單須產出含非 `term` 失敗分欄的完整對照表。

## 各工作線狀態

| 工作線 | 工單 | 狀態 | 下一個 gate |
|---|---|---|---|
| （尚未開線，待初衷卡鎖定與 PO 核准編制） | NONE | 草案 | 第 14 步初衷卡確認 |

## 下一步

1. 送出一般模式第一份建置回報給 PO，請 PO 檢視 `PO_PENDING.md` 中的 `OD-01`～`OD-04`。
2. 進行第 14 步（談需求並撰寫 `DIRECTOR/BRIEF.md`），確認本總監接手範圍以及與既有 4 個 Draft PR（#132、#130、#128、#84）的分工邊界。
3. 初衷卡鎖定並獲 PO 同意後，才建立首批工單與開啟 worker 工作線。
