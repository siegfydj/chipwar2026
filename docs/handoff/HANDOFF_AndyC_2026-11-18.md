# chipwar2026 一週交接清單｜給 AndyC

> 交接日：2026-11-18（週三）｜期間：一週，到 2026-11-25 左右
> 交接人：Siggy 專案的 Claude（Lead）｜接手：AndyC（另一個 Claude 帳戶，全職開發）
> 本文件依 2026-11-18 的 repo 狀態整理（main = `8081a0d`，PR #76 已合併）。**開工前請先自己核對 GitHub 即時狀態，本文件只是快照。**

---

## 0. 第一天先做的事（照順序）

1. 讀 `HANDOFF.md`（全文，特別是 §0 接手規程、§2 守則、§2a 驗收停止規則、§3 驗證指令、§7 不可更動的決定）。
2. 讀 `docs/handoff/NEXT_TASKS.md`（T1～T21 全部任務的規格與狀態）。
3. 讀 `REQUIREMENTS.md`（PR #76 剛導入的需求規格骨架，尚未登記需求）與 llm-router 的 `AGENTS.md`（多 AI 分工規則）。
4. 跑一次驗證，確認環境正常：
   ```bash
   python -m chipwar.lint
   python -m pytest -q
   python tools/build_web.py --out dist/chipwar.html
   ```
5. 列出開啟中的 PR，和下方 §2 對照，有出入先問 Siggy。

---

## 1. 使用者規則（必守）

| 規則 | 說明 |
|---|---|
| **不清楚就先問，不要猜** | 任何解讀有兩種以上可能、或會改變設計方向，先跟 Siggy 確認再動手。沉默不等於同意。 |
| **能分流就分流** | 寫作初稿、研究、資料整理、美術交給 Gemini／ChatGPT／Perplexity，Claude 負責拆解、架構、改 repo、審查。流程見 llm-router `AGENTS.md`。API 預算每月 10～20 美元，新的付費自動化要先問。 |
| **新系統預設關閉** | 每個新系統都要有 `enabled` 開關，預設 `false`，平衡驗收通過前不開。關閉時遊戲行為必須和原本完全一樣。 |
| **所有金額單位用 USD** | 內部帳本統一美元。T10 薪資以 USD 百萬／年儲存，用 `executives.usd_to_money()` 轉換。 |
| **真實人物以史實為準** | 預設用真實創辦人／高管；虛構角色只在架空模式。之後會做「一鍵去名化」（顯示層遮名），和架空角色（資料層）是兩件事。 |
| **不准直推 main** | 每個任務一條 feature branch＋Draft PR。CI 要綠。 |
| **驗收停止規則** | 平衡驗收沒過就**立刻停下回報**，不准調其他數值硬湊過關。任何非正常結束（破產、下市、被併購）都算失敗。 |
| **Draft PR 不自行合併** | 合併由 Siggy 決定。不得自我核准。 |
| **不可更動的決定** | 聯電 2018／格芯 2018 先進製程分支等 Siggy 試玩；Samsung／Intel 偏安全低成長、Chartered 偏困難（HANDOFF §7）。 |
| **視覺方向** | BeOS-first，全部原創素材（`docs/design/BEOS_VISUAL_DIRECTION.md`）。 |
| **爭議設計開五人小組** | 依 `docs/design/PANEL_REVIEW.md`，決議存 `docs/design/decisions/PR-0xx-*.md`。 |
| **語言** | 跟 Siggy 溝通用繁體中文。 |

---

## 2. 目前開啟中的 PR（2026-11-18）

| PR | 內容 | 狀態 | 卡在哪裡 | AndyC 要做的事 |
|---|---|---|---|---|
| [#74](https://github.com/siegfydj/chipwar2026/pull/74) | T6 遊戲內新手教學＋手機 viewport 修正 | Draft | **等 Siggy 合併** | 不用動；若 main 前進產生衝突，合併 main 解衝突。 |
| [#75](https://github.com/siegfydj/chipwar2026/pull/75) | T10 高管引擎（屬性、職位、忠誠、挖角），預設關閉 | Draft | **等 Perplexity 的創辦人資料** | 資料回來後轉檔、驗證、併入（見 §3-P1）。 |
| [#77](https://github.com/siegfydj/chipwar2026/pull/77) | 多幣制、歷年匯率、史實／架空模式規格 v0.2（PR-010），只有文件 | Draft | **等 Perplexity 的匯率 CSV** | 資料回來後轉檔驗證；規格已定案部分可先開實作計畫（見 §3-P2）。 |
| [#71](https://github.com/siegfydj/chipwar2026/pull/71) | T14 工作包 A：64 個原創頭像零件、48 位指派、離線預覽 | Draft | **等 ChatGPT 修訂** | ChatGPT 交回後用 `tools/check_portraits_draft.py` 驗收。 |
| [#60](https://github.com/siegfydj/chipwar2026/pull/60) | PR #57 審查後續文件＋T0 角色揭露規則 | Draft | **等 Siggy 自己審閱** | 不用動，等 Siggy 指示。 |

最近已合併：#61（T7 結局文字可設定）、#76（需求規格骨架）、#73（T19 F2 IPO／公司債／現增談判）、#70（T19 F1b 擔保品）、T21 C1～C4（#64～#68）、T18（#62）、T20 Phase A（#56）。

---

## 3. 本週建議優先順序

> 下列順序 Siggy 已於 2026-11-18 確認。「之後」區的項目動工前仍要先問。

### P1｜T10 高管引擎收尾（PR #75）
- 等 Perplexity 回覆 `/mnt/project-files/chipwar/t10/founders_research_brief_v2.md` 的 JSON（7 家公司，各 1 位領導人＋最多 2 位核心高管）。
- 回來後：轉成遊戲資料、加 lint、補測試，薪資一律 USD 經 `usd_to_money()`。
- 已核准：`exec_049` 企業間諜 → 玩家挖角機率 +15%；情報／秘密行動效果等 TECH_CAPABILITY §8／T13 再做。
- T10 範圍包含領域經理（`docs/design/TECH_CAPABILITY.md` §6）。
- 分工：引擎由 Claude；Web UI（PR-B）以工單交 ChatGPT；個人簡介交 Gemini。
- 系統維持預設關閉。

### P2｜多幣制與史實／架空模式（PR #77 → 實作）
已定案（Siggy 2026-11-18 確認），不要重新討論：
- 玩家**每季**一回合（共 176 回合），引擎內每回合跑 **3 個月份子步驟**（月／季／年三層結算）。`months_per_turn=3`，**不做 `ticks_per_year`**。
- 匯率資料用**月資料**；每月換算一次，季末只重估外幣餘額。2026 年後的匯率用固定種子的 OU 均值回歸。
- **v1 一次做完所有幣別**：TWD、KRW、SGD、CNY、USD、JPY、EUR、1999 年前的 NLG／DEM。
- 匯兌損益進損益表；內部帳本 USD，每家公司有 `home_ccy`，UI 可切換本幣／美元。
- v1 含簡易避險：每季 0／50／100%，成本 1%／年，電腦對手固定 50%。
- 模式：情境／人物／經濟三軸 × 史實／變化／架空三級，三個預設組合，預設純史實。
- `fx.enabled` 預設 `false`；舊存檔遷移用固定 `balance_twd_per_usd=32`。
- 規格：`docs/design/HISTORY_MODE_FX.md`＋`docs/design/decisions/PR-010-*`；資料需求：`docs/handoff/PERPLEXITY_fx_history.md`（專案資料夾 `fx-mode/` 也有副本）。
- 匯率 CSV 回來後放 `docs/handoff/incoming/fx/<幣別>.csv`，轉檔並驗證（缺值、危機月份註記、ECB 報價方向）。
- 實作前先把分期計畫給 Siggy 看。

### P3｜PR 維護與審查
- #74、#75、#77、#71 隨 main 前進保持可合併、CI 綠。
- #71 ChatGPT 修訂交回後驗收；特殊人物 exec_049～054 不在該工單內。
- #60 由 Siggy 自己審閱，等指示再處理。

### P4｜REQUIREMENTS.md 功能盤點（可交給其他 AI 起草）
- `REQUIREMENTS.md` 的「下一步」：盤點現有功能 → 對應 R 編號 → `docs/evidence/feature-inventory.md`，再登記需求與驗收條件。
- 建議先讓 Gemini 起草盤點，Claude 審查。**之後每個 PR 說明要寫「對應需求：R-xxx」**。

### 之後（本週不一定做到，動工前一定要問）
- **去名化功能**（一鍵遮蔽所有真實姓名，顯示層）：定稿後才做。
- **T13** 商譽、外交與計略（`docs/design/EXECUTIVES_FACTIONS.md`）。
- **T14／T15** 頭像整合、逐筆訂單戰鬥（`PORTRAITS.md`、`ORDER_COMBAT_SYSTEM.md`）。
- 其餘 T1～T21 未完成項目見 `NEXT_TASKS.md`。

---

## 4. 等 Siggy 提供或決定的事

| 項目 | 需要什麼 | 影響 |
|---|---|---|
| Perplexity 創辦人資料 | Siggy 把 brief v2 貼給 Perplexity 並回收 JSON | P1 |
| Perplexity 匯率 CSV | 一次一個幣別，共 8 個 | P2 |
| ChatGPT 頭像修訂 | ChatGPT 交回 PR #71 修訂 | P3 |
| 合併 PR #74 | Siggy 試玩後合併 | — |
| PR #60 | Siggy 自己審閱 | P3 |
| 聯電／格芯 2018 分支試玩 | Siggy 手動試玩 | 不可擅改 |

---

## 5. 慣例與工具

- **驗證**：每個 PR 都要過 `python -m chipwar.lint`、`python -m pytest -q`、`python tools/build_web.py --out dist/chipwar.html`。新增 Python 模組要加進 `web/index.html` 的 `FILES` 清單。
- **部署**：Cloudflare Pages，https://chipwar2026.pages.dev（main 自動部署）。
- **外部 AI 交件**：放 `docs/handoff/incoming/`，Claude 驗證後才轉成 `chipwar/data/*.json`。外部 AI 不直接寫 repo（ChatGPT 例外：可開 PR，但仍需 Claude 審查）。
- **llm-router**：`python3 llm_route.py --task <類型> --input brief.md --out reply.md`；writing／code 走 OpenAI，research／long-doc／translate 走 Gemini。每份交接單結尾附【回報】區塊（`docs/report-block.md`）。
- **⚠️ 外部 AI 工單位置（Siggy 2026-11-18 決定）**：依 llm-router `AGENTS.md`，本週起派給其他 AI 的工作一律放 chipwar2026 repo 的 `ai/`：`ai/TASKS.md`（任務與狀態）、`ai/handoffs/<任務 ID>.md`（交接單）、`ai/inbox/`（回覆收件）、`ai/outputs/`（原始回覆與審查）。目前 repo 還沒有 `ai/`，第一次派工時建立。**每次派工和回收都要記得讀寫這裡**，回收時用 `python3 hub.py check --repo <chipwar2026 路徑>` 歸檔。舊的 `docs/handoff/` 工單保留不搬。
- **事實正確性**：Gemini 和 Perplexity 衝突時以 Perplexity 查證為準；查不到寫 null，不要編。
- **存檔版本**：新系統改動存檔結構時要升版並寫遷移。
- **回報**：只報已驗證的結果，分清楚「已 commit／CI 通過／已合併／已部署」。
- **交接更新**：狀態有實質變化就更新 `HANDOFF.md` 與 `NEXT_TASKS.md`。
- **用量計量表**：只在本機 session 檢查，雲端 session 不要碰（`.claude/CLAUDE.md`）。

---

## 6. 一週結束時請交回

1. 更新後的 `HANDOFF.md`、`NEXT_TASKS.md`。
2. 本週 PR 清單（編號、狀態、CI、卡在誰）。
3. 仍待 Siggy 決定的事項清單。
4. 本週交給其他 AI 的工單與回收狀態。
