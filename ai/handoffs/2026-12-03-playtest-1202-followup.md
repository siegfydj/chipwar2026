# 交接單：12/02 試玩回報後續（卡牌戰、小遊戲、研發素材）

- 交出：Claude（2026-12-03）
- 接手：由使用者指定的 AI（建議 chatgpt-a 做程式、chatgpt-go 做數值審查）
- 分支：`claude/project-thread-m4t4zz`，PR #132（Draft）。所有改動都已推上去，工作樹乾淨。
- 驗證者：Claude 或使用者

## 1. 擁有者已拍板的決定（不要再問）

- 企業情報移出側邊欄，併入「經營報告」。（已完成）
- 每張訂單都要打卡牌戰，可以跳過交給 AI 代打。AI 代打勝率約一半（53%）擁有者說「剛好」，**不要再調**。
- 研發、借款兩個小遊戲都做全新的。研發的獎勵是「素材」（加分，不是必要條件）。
- 借款：剪刀石頭布屬性相剋的問答（銀行簡報），擁有者同意。
- 研發團隊：每季 3 選 1 招募，Q 版頭像，零件隨機組合（參考 FEH 小人物那種配件組合風格，但必須是原創美術）。
- 新系統一律**預設關閉**，平衡通過前不打開。遊戲未上市，存檔格式可以改，不用寫遷移。
- 遊戲以好玩為先，歷史只是參考。

## 2. 已完成（都在 PR #132）

| 功能 | 檔案 | 設定開關 | 測試 |
| --- | --- | --- | --- |
| 訂單頁：已簽合約可收合、產能條、建任何已研發節點（修 0.25um 卡住）、顧問提示 | `web/index.html`、`chipwar/webapi.py` | — | `tests/test_playtest_1202.py` |
| 事件選項的非現金效果小標籤；事件研發成本效果 `company.rd_cost_mult` | `chipwar/events.py`、`data/events.json` | `event_rd_effects` | 同上 |
| 接單卡牌戰（3 回合、6 種牌、客戶在意的牌×2、報價必勝但降價 5%） | `chipwar/order_battle.py` | `order_battle` | `tests/test_order_battle_loan_quiz.py` |
| 接單戰卡面美術（SVG 原創插圖、翻牌動畫、牌背） | `web/index.html`（`OCARD_ART`、`ocard`、`showBattle`） | — | 瀏覽器截圖檢查 |
| 銀行簡報問答（借款利率 ±） | `chipwar/loan_quiz.py`、`data/loan_quiz.json` | `loan_quiz` | 同上 |
| 研發團隊招募（R/SR/SSR、專長降研發費、上限 30%、最多 5 人） | `chipwar/rd_team.py` | `rd_team` | `tests/test_rd_team.py` |
| Q 版頭像零件產生器（髮型、眼、嘴、眼鏡、依專長的服裝、配件，以 `look` 為種子） | `web/index.html`（`CHIBI`、`rdTeamPanel`） | — | 截圖檢查 |
| 研發素材：製程數據（量產＋調機小遊戲）、客戶共同開發（接單戰對領先客戶大勝） | `chipwar/rd_materials.py` | `rd_materials` | `tests/test_rd_materials.py` |
| 調機小遊戲（3 旋鈕、4 次試跑、太高／太低／剛好提示，可 AI 代打） | `web/index.html`（`showTune`、`rdMaterialsPanel`） | — | 截圖檢查 |

全部測試：721 passed（2026-12-02）。之後只改了 `web/index.html` 的卡面，沒動 Python。

### 平衡結果（機器人，各 60 局，`tools/balance_rd_extras.py`）

- 全關：5/60 失敗。開素材：1/60，約早一年到 28nm、7nm。
- 研發團隊簽約金 `cost_base` 原本 5 會讓積極招募的機器人前期破產（22/40），已降到 2（4/60，略優於全關）。

## 3. 還沒做的事（依建議順序）

1. **談判卡、融資卡的卡面**：目前純文字（`meeting-card`，`web/index.html` 約 2031、2211 行）。照接單戰 `OCARD_ART` 的做法，依卡片 `category` 或 `stance` 畫 SVG 插圖和卡框。擁有者問過「卡牌戰為何都沒有卡片美術」，這是最直接的下一步。
2. **手繪美術替換（選做）**：Q 版零件和卡面都是程式畫的。若要手繪，請出一套分層 PNG/WebP 零件（髮型前／後、眼、嘴、服裝 5 種、配件），尺寸對齊 `viewBox 0 0 100 120`，再改 `CHIBI.svg` 用 `<image>` 疊圖。卡面同理（100×64）。必須是原創，不能用 FEH 素材。
3. **數值調整**：
   - `event_rd_effects` 的 18 個倍率還沒審（見 `handoffs/2026-12-02-event-rd-effects-review.md`，chatgpt-go 待辦）。
   - `rd_materials` 對機器人約快一年，若擁有者覺得太強，先調 `pct_per_data`（0.05）或 `reward_auto`（1.5）。
   - 接單戰的 `rival_edge_*` **不要動**（AI 代打勝率已拍板）。
4. **全部開關的整合平衡**：在所有 R-030 軸接完之前，不要把這些開關改成預設開。
5. PR #128 和 #132 都改了 `web/index.html` 的 `const FILES = [...]` 那一行，後合併的那個要解衝突：保留兩邊的檔案。新增 Python 檔一定要加進這行，否則網頁版讀不到。

## 4. 怎麼跑

```bash
python3 -m pytest -q                       # 全部測試
python3 tools/balance_rd_extras.py 60      # 研發團隊／素材平衡（off / mat / team / both）
python3 tools/build_web.py                 # 產生 dist/chipwar.html
```

- 新的 ActionError 代碼要加進 `chipwar/data/action_errors.json`，新模組要加進 `chipwar/action_error_lint.py` 的 `SOURCES`。
- 沒有網路的環境看網頁：`python3 tools/build_web.py --pyodide-base /pyodide/` 後跑 `python3 tools/browser_checks/serve_stub.py . dist/chipwar.html 8765`，用 Playwright 開 `http://127.0.0.1:8765/`。

### 完整試玩版

擁有者的試玩連結：https://claude.ai/artifact/XpkD7qFo6xSKeGYHvyA1ow （私人）。它是「PR #128 + 本分支」合併後，在本機把以下開關打開建出來的，**這些開關沒有提交到 repo**：

`executives`、`fx`、`event_rd_effects`、`order_battle`、`loan_quiz`、`rd_team`、`rd_materials` 的 `enabled` 都設為 `true`。

建法：`python3 tools/build_web.py --pyodide-base pyodide/ --inline-stdlib <python_stdlib.zip>`（artifact 環境擋 CDN）。接手的 AI 若無法發佈 artifact，交 `dist/chipwar.html` 給使用者即可。

## 5. 交付方式

- 程式改動推到新分支或本分支，開 Draft PR，說明列出測試結果。
- 數值審查交一份 Markdown，放 `ai/inbox/2026-12-03-playtest-1202-followup/`。
