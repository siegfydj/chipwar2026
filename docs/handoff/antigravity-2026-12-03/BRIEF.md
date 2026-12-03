# 專案初衷卡

- 專案：chipwar2026（晶圓戰爭 · 半導體代工經營模擬遊戲）
- 模式：一般
- 狀態：DRAFT
- 版次：1
- 使用者確認時間：NONE
- 使用者確認原話：NONE
- 一句話：一款致敬 90 年代 KOEI 企業經營模擬遊戲（*Top Management II*）、以真實半導體史（1987–2030，2µm 至 2nm）為舞台的回合制晶圓代工經營模擬遊戲；以興趣與可玩體驗優先，先做出自己真正想玩的遊戲，再透過實際試玩回饋持續打磨。
- 第一階段（草案，待 PO 確認）：承接目前 `main`（`34d12fa`）、Cloudflare Pages 線上版與 `REQUIREMENTS.md`（R-001～R-031），先釐清 4 個既有 Draft PR（#132/#130/#128/#84）歸屬與本階段主軸後再開工。

**只有使用者能改這張卡。** 總監覺得該改，先在待決頁開一題問；使用者同意後才改，版次 +1、狀態回到 DRAFT，再請使用者確認一次。確認後跑 `spec_gate.py approve --brief DIRECTOR/BRIEF.md` 存快照；快照之後卡又被改過，派工會被擋，要重新確認。
每張工單的 `TRACES_TO` 寫它服務的 B 編號；對不到任何一條的工作不派。檢查：
`trace_report.py --orders DIRECTOR/orders --reports <報告資料夾> --decisions DIRECTOR/BRIEF.md --decisions DIRECTOR/DECISION_REGISTER.md`。

## 專案起點與原始開端（考古整理，來源：`遊戲開發企劃基本.md`、`README.md`、`docs/DESIGN.md`、`HANDOFF.md`、`REQUIREMENTS.md`）

- **為什麼產生這個專案**：出發點是「興趣優先、先做出自己真正想玩的遊戲，再以實際試玩回饋改善；是否上架留待累積評價後決定」（`遊戲開發企劃基本.md`）。以 90 年代光榮（KOEI）企業模擬遊戲的樂趣為靈感，結合真實半導體產業史（1987–2030），讓玩家親自扮演晶圓代工廠（TSMC、UMC、Chartered、Samsung、GlobalFoundries、SMIC、Intel Foundry 或新創），在接單履約、製程研發與科技樹、建廠擴產、銀行/債券/IPO 籌資與重大歷史事件（亞洲金融風暴、921、網路泡沫、2008、疫情缺芯等）中做出有長期後果的經營決策。最初從 Gemini 單檔原型起步，逐步重構為資料驅動的 Python 核心引擎（`chipwar/`）＋Pyodide 瀏覽器單檔 Web 版（部署於 Cloudflare Pages）。

| 編號 | 類別 | 內容（依原始文件整理，待 PO 確認修改） | 怎麼算做到 |
|---|---|---|---|
| B-1 | 給誰 | 專案負責人（PO）自己與後續約 5–10 位對半導體歷史／經營策略有興趣的試玩玩家。 | 玩家可透過瀏覽器（Cloudflare Pages 或單檔 `dist/chipwar.html`）或終端機直接開局，不需開發者代操作就能走完完整季度經營循環並想重玩。 |
| B-2 | 一定要有 | 完整的 1987–2030 晶圓代工核心循環（季度接單、建廠生產與良率、48 節點科技樹與技術能力/授權、融資與估值、8 家公司差異化歷史特性、競爭對手 AI、歷史事件與結局）及中英文雙語介面。 | `python3 -B -m chipwar.lint`、`python3 -B -m pytest -q` 與 `tools/build_web.py` 全數通過，瀏覽器實測中英文介面與核心操作流程正確。 |
| B-3 | 一定要有 | 以「可玩體驗驗收」為準繩，並採 BeOS-first 輕量工作站視覺風格（`docs/design/BEOS_VISUAL_DIRECTION.md`），所有美術素材原創。 | 每個階段都有可試玩成果與實際畫面截圖驗證，介面符合 BeOS-first 方向且資訊清晰可做決策。 |
| B-4 | 絕對不要 | 絕不將 Private repo 改公開或重試 GitHub Pages；絕不直推 `main`；絕不違反 Acceptance Stop Rule（平衡驗收未達標時擅自改數值或放寬門檻）；未經 PO 手動試玩前絕不改動 UMC / GlobalFoundries 2018 研發決策分支；避免通用 SaaS / 賽博龐克 / 玻璃擬態風格；Draft/validation PR 絕不自我核准。 | 嚴格走 feature branch + PR、CI 通過與獨立審查；平衡報告分欄列出所有非 `term` 失敗；保留既定平衡與待試玩決策。 |
| B-5 | 做完長怎樣 | 一款自己與試玩者都覺得「玩得懂、決策有感、想再開一局換別家公司挑戰」的半導體經營策略佳作，後續再依評價與法務評估（R-029）決定是否正式發行。 | PO 與試玩回饋確認體驗達標（依 `遊戲開發企劃基本.md` 階段驗收標準）。 |

## 限制

- 零成本（Cloudflare Pages 免費靜態託管、所有素材原創）；Repo 維持 Private。
- 平衡與歷史決策、重大系統方向與法務／真實名稱處理（R-029）由 PO 保留最終裁決權。
- 舊版存檔為測試資料，不要求相容或撰寫遷移腳本（2026-11-23 PO 決定）。

## 未決事項

- 待 PO 確認：4 個遠端 Draft PR（`#132`、`#130`、`#128`、`#84`）各自歸屬與處置方式（`OD-03`）。
- 待 PO 確認：本階段（第一階段）由本總監優先推進的項目（審查現有 PR / 推進 `REQUIREMENTS.md` 特定 R 編號 / 回歸與體驗改善，`OD-04`），以及 `OD-01`、`OD-02`。

## 現成方案調查

- 專案內既有成果：`chipwar/` 完整引擎與資料表、`web/index.html`（Pyodide 前端）、`tools/build_web.py`、324+ 支 pytest 測試、Cloudflare Pages 線上版（`https://chipwar2026.pages.dev`）、`REQUIREMENTS.md`（R-001～R-031）及 4 個既有 Draft PR → **全部沿用，不重寫**。
- `REA` 逆向工具庫：本專案為原創作品，一般無需逆向分析。

## 待預覽（看過真實畫面才能選；不編 B 號、不發待答通知）

- BeOS UI 細部版面與立繪風格（例如 Negotiation Stage V3）：待有真實畫面截圖後再由 PO 挑選。

## 不問使用者、由總監決定的事

- 一般模式下技術選擇均先呈報 PO 確認（見 `PO_PENDING.md`）。

## 改版紀錄

| 版次 | 時間 | 改了什麼 | 誰提的 |
|---|---|---|---|
| 1 | 2026-12-03 08:03 +0000 | 依 `遊戲開發企劃基本.md`、`README.md`、`docs/DESIGN.md`、`HANDOFF.md`、`REQUIREMENTS.md` 整理第一版草案（DRAFT） | 總監（依 PO 指示收集） |
