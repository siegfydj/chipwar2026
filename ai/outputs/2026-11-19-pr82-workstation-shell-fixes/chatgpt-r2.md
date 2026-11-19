## R-028 實作與 CI 驗證結果（2026-11-19；ChatGPT 實作者交接）

**HEAD** `294d8c72ab5300c3439a3a22513334815bf4f5f0` · **PR #82 保持 Draft** · 本輪已直接推送所有變更，沒有改 `main`。

### 已完成
- `web/index.html` 加入一組 **單頁全覽 / 工作站分頁** 切換（雙語與 ARIA）；重用原始 DOM 和事件處理，保留七模組工作站視覺及所有實際按鈕。
- 單頁模式展開 `#be-dashboard`、七類 `data-be-view` 視窗和 `directory-panel`，工作站模式仍是只顯示選定分頁。
- `chipwar.ui.layout.v1` 記住使用者模式、`try/catch` 免疫 localStorage 受阻；不更動遊戲存檔、引擎、回合、財務或平衡。
- 加入手機 viewport meta、390px 單欄／桌面多欄版式與模式按鈕布局。
- `tests/test_r028_layout.py` 是真正執行目前前端路由原始碼的 Node VM 回歸測試（pytest 收集），涵蓋共用 DOM、所有模組可見性、模式切換保留草稿輸入、導覽、持久化、storage exception。

### 已通過的 GitHub Actions
[**Run #44532547602**](https://github.com/siegfydj/chipwar2026/actions/runs/44532547602) 在 **目前 HEAD** 上 completed/success：
- lint PASS
- **pytest 325 passed**（包含新增 R-028 路由實測）
- T7、T17 PASS
- **T20 200/200 exact per-seed，difference_count=0**（注意本次基準為 `d5424eb8243b6b5ef74eaacc658e3afaf0c785ab`；等 #77/#75/#74 依序合併後需對最新 `main` 重跑）
- Web build PASS：`dist/chipwar.html` 約 1097 KB
- `node --check` PASS

**Cloudflare Preview：** [試玩雙模式](https://ui-beos-paper-cut-test-previ.chipwar2026.pages.dev/)（Cloudflare 回覆 HEAD `294d8c7` Deploy successful）。

### 待 #74 合併後處理（不能冒充驗收通過）
1. 此 HEAD 尚未包含 `TUTORIAL` 模組；`beRevealTutorialTarget(el)` 僅為對接掛鉤。須待 #74 整合後在所有 10 步定位前呼叫，並在結束／跳過時恢復玩家起始工作區與模式。
2. 由 **非實作者 Claude** 獨立在 390px / 1366×768、淺色/深色、中文/英文執行 Playwright / 人工試玩，量測 no-horizontal-scroll、10 步 spotlight、焦點與輸入保留。
3. 合併仍須依 **#77 → #75 → #74 → #82** 順序，任何本輪成功不得代表可提前合併。

**玩家既有 UAT：** #74 新局／舊存檔＋手機教學、#82 七分頁及工作站外觀均由擁有者確認；新增 R-028 雙模式功能目前仍待最終玩家 UAT。

**本輪狀態：R-028 第一階段程式＋CI 完成；完整 R-020 整合及獨立驗收待前置 PR。**
