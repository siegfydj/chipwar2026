# 工單：PR #74、#77 合併前修正，以及 #74、#75、#77 的驗證

- 日期：2026-11-19
- 開單：Claude（依 `docs/handoff/PR_REVIEW_74_75_77_82_2026-11-19.md`）
- 對應需求：R-020、R-012（#74）、R-021（#75）、R-022（#77）

| 部分 | 內容 | 誰做 |
|---|---|---|
| A | 修正 #74 和 #77 | 一個 Claude Code 對話（改程式與推送由 Claude Code 負責） |
| B | 驗證 #74、#75、#77 | Codex，或另一個 Claude 對話 |

依擁有者 2026-11-19 的規則：這三個 PR 都是 Claude 實作的，**B 的驗證者不能是做 A 的同一個對話**。

不得合併任何 PR、不得推送 `main`，PR 保持 Draft。

---

## 合併順序（已定）

**#77 → #75 → #74 → #82**。四個 PR 合在一起只會有兩個文字衝突：

1. #75 和 #77 都改了 `web/index.html` 的 `const FILES = [...]` 同一行。保留兩邊的檔案（聯集）即可。如果 #77 照 A-2 把匯率檔從清單移除，就只剩 #75 新增的三個檔案。
2. #74 和 #82 都在 `</style>` 前加了 CSS，兩段都保留。

每合併一個，都要等 CI 全部通過再合下一個。Claude 已用這個順序在本機整合，全部 CI 步驟都通過（見審查報告 §1）。

---

## A-1　PR #74（T6 新手教學）

分支 `claude/project-thread-a3zh79`，head `0119c5f`。

1. **只對新局自動顯示**。
   - 現況：`TUTORIAL.sync()` 只檢查「是否看過」，所以有自動存檔的老玩家，部署後下次開遊戲會在局中跳出教學。
   - 改法：自動顯示要多一個條件，即目前是還沒進行任何一季的新局（`(S.history || []).length === 0`。新局開始時 `history` 是空的，已確認）。
   - 手動按「教學」不受限制。
2. 把 `main` 合併進分支（文字上不會衝突），重跑 CI。
3. 補瀏覽器自動化證據（Playwright 或同等工具），逐條對應 R-020 的驗收條件：
   - (a) 新局自動顯示、已玩過幾季的存檔不顯示；
   - (b) 重看與 Esc 都可用，結束後事件視窗會回來；
   - (c) 10 步聚光框的寬高都大於 0；
   - (d) 中英切換；
   - (e) 390px 寬手機沒有橫向捲動。
4. 更新 PR 內文：開頭加「對應需求：R-020、R-012」「驗證者：（填 B 的執行者）」；測試結果改成合併 `main` 後的數字。

與 #82 的相容（P1-2）由 #82 負責，**本 PR 不用改**。

## A-2　PR #77（PR-010 多幣制與匯率資料）

分支 `claude/project-thread-a69nkr`，head `22135c4`。

1. **更新標題與內文**。
   - 現在寫「只改文件，不動程式碼」，但實際加了：
     - `chipwar/data/fx_history.json`（21,249 行）
     - `chipwar/fx_data_lint.py`
     - `lint.py` 掛勾
     - `tests/test_fx_data_lint.py`
     - `FILES` 清單
   - 「後續」段寫「等 Perplexity 交回 CSV」，但資料已改從 FRB G.5／H.10（經 FRED）取得（commit `0ca9063`）。
   - 合併後內文會被自動寫進 `REQUIREMENTS.md` 的合併紀錄，所以必須正確。
   - 開頭加「對應需求：R-022」「驗證者：（填 B 的執行者）」。
2. **匯率資料不打包進網頁**（擁有者 2026-11-19）。
   - 現況：`tools/build_web.py` 會把 `chipwar/data/*.json` 全部內嵌進單檔網頁，並強制 `FILES` 清單要列出每一個檔案，所以 378 KB 的匯率資料被打包進去（內嵌後約 439 KB）。但引擎目前完全沒用到它。
   - 改法：
     - 在 `build_web.py` 加一個「不打包」清單，放入 `data/fx_history.json` 和 `fx_data_lint.py`；
     - 從 `web/index.html` 的 `FILES` 移除這兩個檔案；
     - Python 端的 lint 與測試照常讀取。
   - 加一個測試：網頁打包結果不含 `fx_history`，且 `FILES` 清單與打包內容一致。
   - 驗收：打包後大小回到和 `main` 相近（`main` 目前是 1063 KB）。
3. **按需讀取的設計**寫進 `docs/design/HISTORY_MODE_FX.md`（新增一節，給之後的匯率引擎 PR 照做）：
   - 建置時，`build_web.py` 把 `fx_history.json` 另存成網頁旁邊的獨立檔（例如 `dist/data/fx_history.json`）。這樣 Cloudflare 的建置指令不用改。
   - 玩家開始需要歷史匯率的模式時，網頁先 `fetch` 這個檔、寫進 Pyodide 的檔案系統，再呼叫 Python 開新局。Python 引擎是同步執行的，所以必須在呼叫前讀好。
   - 架空模式不需要這個檔（用模型產生匯率）。
   - 讀取失敗時：顯示雙語錯誤、不開局，可改選架空模式。
   - 直接打開單檔 HTML（`file://`）時無法 `fetch`，歷史模式要提示「需要從網站開啟」。
4. 重跑 CI；T20 200 局必須逐位元相同。

## A-3　PR #75（T10 高管引擎）

**不改程式**，只需要：
- 把 `main` 合併進分支，`FILES` 衝突依上面第 1 點處理；
- 內文開頭加「對應需求：R-021」「驗證者：（填 B 的執行者）」。

擁有者 2026-11-19 已決定兩件事，請寫進 PR 內文：
- 接受中芯失敗率 −10pp（`t10_balance_report.py` 的判定是 CHECK）；
- 真人原型特殊角色可以預設顯示，或改以 Q 版呈現。

---

## B　驗證（Codex 或另一個 Claude 對話）

每個 PR 都在合併 `main` 之後的 head 上驗證，逐條對照 `REQUIREMENTS.md` 的驗收條件。通過的條件：
- 勾選框打勾；
- 證據填成「類型｜commit:檔案::測試名｜日期」；
- 填上驗證者與驗證日期。

狀態只改到 `review`，合併後由合併者改 `done`。

| PR | 要跑的檢查 | 預計時間 |
|---|---|---|
| 全部 | `python -m chipwar.lint`、`python -m pytest -q`、`python tools/t7_balance_report.py --runs 50`、`python tools/tech_capability_report.py --runs 50`、`python tools/t20_compare.py --base-ref <main SHA>`、web build、`node --check` | 約 5 分鐘 |
| #74 | 上面 A-1 第 3 點的瀏覽器檢查，自己重跑一次，不能只看實作者的截圖 | 約 10 分鐘 |
| #75 | `python tools/t10_balance_report.py --runs 200`。Claude 2026-11-19 的結果：中芯 36% → 26%，其他公司在 ±2pp 內，判定 CHECK。數字要能重現 | 約 12 分鐘 |
| #75 | 存檔：v7 往返相同、v1～v6 可讀；`special_characters=false` 時 exec_050～054 不出現 | 約 5 分鐘 |
| #77 | 匯率 lint 0 錯誤；抽查 3 筆匯率與公開資料一致（Claude 已抽查 1987-01：TWD 35.30、JPY 154.83、KRW 862.87）；打包大小 | 約 10 分鐘 |

Pyodide CDN 在部分環境連不上。這時可以：
- 用 CPython 跑 `chipwar.webapi` 代替 Pyodide 測試網頁（只替換 `loadPyodide`，頁面程式不改）；Claude 的做法見審查報告 §1；
- 或直接用 Cloudflare 預覽網址測試。

驗證結果寫在各 PR 的留言，格式：PR｜head SHA｜每個條件的結果與證據｜結論（可合併／需修改）。
