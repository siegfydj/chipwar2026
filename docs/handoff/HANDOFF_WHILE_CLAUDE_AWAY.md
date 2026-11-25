# Claude 暫離期間交接總表（2026-11-11 → 下週二 Claude 用量重置）

> 給 ChatGPT／Gemini／Perplexity 與使用者。Claude（Lead）用量用完，下週二重置後回來接手審查。
> 這份是**唯一的待辦清單**，依序執行即可。每個任務都附「可直接貼上的指令」與「驗收標準」。
> 規則以 `HANDOFF.md` 為準：feature branch＋PR、**不推 main**、只回報實際執行結果（測試數、CI 結果、PR 連結）。

---

## 0. 目前狀態（main = `24464a2`，2026-11-13；PR #31 已合併）

| 項目 | 狀態 |
|---|---|
| 部署 | Cloudflare Pages：https://chipwar2026.pages.dev（main 合併即自動部署） |
| 測試 | 138 passed；`python -m chipwar.lint` 0 errors；8 家公司平衡在目標內（2026-11-13 實測） |
| T1 清理 Gemini Actions | ✅ 完成（PR #10） |
| T3 卡牌資料 | ✅ 完成 |
| T4 P1 卡牌談判引擎 | ✅ 完成（PR #17） |
| T5 市場／晶圓廠／曝光機資料 | ✅ 完成（PR #18，ChatGPT；Gemini 重做已取消） |
| T7 公司結局 | ✅ 完成（PR #21） |
| T8 科技樹時間河道＋迷霧 | ✅ 完成（PR #22）；後續美術改版在 PR #28（進行中，獨立於下列順序） |
| T9 動畫＋音效回饋 | ✅ 完成（PR #23）；規格 `docs/design/FEEDBACK_FX.md`，之後的介面一律沿用 `FX`／`SFX` |
| T4 P2 會議畫面 | ✅ 完成（PR #25） |
| 走勢圖開局錯誤 | ✅ 已修（PR #26） |
| **T2 企業名錄面板** | ✅ 已合併（PR #30）；目前畫面已可用，後續像素風改版併入最終 UI 視覺階段 |
| T6 遊戲內教學 | ⬜ 腳本在 `docs/handoff/incoming/gemini_t6_tutorial_script.json`；P2 已完成，可以做 |
| T4 P3 史實劇本戰 | ↪ 納入新 T15 Order Combat，不再獨立建引擎；保留史實／模擬標示與 Huawei 不觸發規則 |
| T10 高管 | 🟡 資料草稿在 main：`docs/handoff/incoming/executives_draft.json`（54 位）；引擎與介面未做。exec_049～054 必須原樣保留，依審查紀錄處理 |
| T14 頭像（五片組裝像素畫） | ⬜ 未開始；規格 `docs/design/PORTRAITS.md`；頭像零件要在此任務中原創製作，repo 內目前沒有素材 |
| T15 逐筆訂單戰鬥系統 | 🆕 已核准設計：`docs/design/ORDER_COMBAT_SYSTEM.md`；依賴 T10 高管與 T14 像素頭像；每筆訂單獨立戰鬥，整合原 T4 P3 |
| T16 特別事件／產業年曆 | 🆕 已核准設計：`docs/design/SPECIAL_EVENTS.md`；涵蓋年度半導體／電腦大會、2026 NVIDIA 創辦人致敬、exec_051 台灣參訪／夜市鏈 100% 觸發、敵對陣營擁有 exec_049 時 Alice 對 Jensen 的 100% 必敗反制，以及曝光後高機率政府監管／聽證會連鎖；依賴 T10，8-bit 視覺沿用 T14／FX／SFX |
| T11～T13 廠區／機台／商戰 | ⬜ 未開始；規格 `docs/design/EXECUTIVES_FACTIONS.md` |
| T4 P4／P5 預算審議、事件卡牌化 | ⬜ 只有大綱，等 Claude 寫規格 |

**現在的執行順序（ChatGPT，一次一項）：T6 → T10 → T14 → T16（特別事件／產業年曆）→ T15（逐筆訂單戰鬥；整合原 T4 P3）→ T11 → T12。** T2、T7、T8、T9、T4 P2 與事件視窗 PR #31 已完成。本檔較後面的舊任務表為歷史紀錄，與此順序衝突時以本段為準。

## 新增視覺決策（2026-11-16）

- **BeOS-first 是全遊戲 UI 的主要視覺與互動方向**，不是只套用在企業名錄。設計語彙、色票起始值、視窗規則與響應式行為見 `docs/design/BEOS_VISUAL_DIRECTION.md`。
- **T2b 企業情報檔案**是 PR #30 已完成之企業名錄的後續改版：名錄只保留 Logo／名稱，詳細資料點擊後開啟企業檔案，並依 T0–T4 情報等級揭露。
- 目前先完成視覺與資訊架構規格；不提早製作正式 Logo，不改現有企業資料或平衡。實作依資料揭露、API、UI、美術定稿四階段進行。
- T2b 設計規格 PR 與 T20 PR #56 分離；PR #56 由另一執行帳號處理，本工作不改動該分支。

## 2026-11-17 狀態更新（依 GitHub 即時資料）

- PR #57 已於 2026-11-16 合併，merge commit：`79b295bd`。其 CI run #212 成功；job 步驟包含資料檢查、test suite、T7 50-seed、T17 capability-gap、standalone web build 與 JavaScript syntax check。
- PR #57 的回溯審查發現 T0 角色篩選可能洩漏完整主資料關係；修正原則是「全部」顯示名錄全體，客戶／競爭對手篩選只使用玩家已知關係。詳見 `docs/handoff/reviews/PR57_REVIEW_2026-11-17.md`。
- T2b 目前仍是設計規格，Phase A 尚未開始；不應把它誤報為已實作。
- PR #56 仍為 Open，分支 `feature/t20-phase-a-engine-contract`，目前 head `eb1c522`；GitHub draft flag 為 false，最新 Actions run #222 成功。此 PR 由另一執行帳戶處理，本工作不得改動。

---|---|
| 部署 | Cloudflare Pages：https://chipwar2026.pages.dev（main 合併即自動部署） |
| 測試 | 114 passed；`python -m chipwar.lint` 0 errors |
| T1 清理 Gemini Actions | ✅ 完成（PR #10） |
| T2 企業名錄 | 🟡 資料完成（`docs/handoff/incoming/directory_draft.json`，28 家，已經 Perplexity 查證）；**遊戲面板未做** |
| T3 卡牌資料 | ✅ 完成（cards／committee／order_battles） |
| T4 P1 卡牌談判引擎 | ✅ 完成（PR #17）。網頁版暫以「幕僚自動談判」代替會議畫面 |
| T4 P2 會議畫面 | ⬜ 未開始 |
| T4 P3 史實劇本戰 | ⬜ 未開始 |
| T4 P4／P5 預算審議、事件卡牌化 | ⬜ 只有大綱（`docs/design/PLAYTEST_2026-11-11.md` §3、§4），**等 Claude 回來寫規格** |
| T5 市場／晶圓廠／曝光機資料 | ❌ Gemini 第一版全是「待查」，退件，等重做 |
| T6 新手教學 | ✅ 遊戲內教學已由 Claude 實作（2026-11-18，`web/index.html` 的 `TUTORIAL`）；腳本 `docs/handoff/incoming/gemini_t6_tutorial_script.json` |
| T7 公司結局（破產／下市／被併購） | ⬜ 未開始（P1 已合併，可以開始） |
| T8 科技樹時間河道＋迷霧 | ⬜ 未開始 |
| T9 動畫＋音效回饋（2026-11-12 追加） | ⬜ 未開始；規格 `docs/design/FEEDBACK_FX.md`。現有基礎：`SFX` 8-bit 音效 |
| T10～T13 高管／廠區／機台／商戰（2026-11-12 追加） | ⬜ 未開始；規格 `docs/design/EXECUTIVES_FACTIONS.md`，排在既有清單之後 |

---

## 1. 執行順序與分工

**ChatGPT 一次只做一項**：這些任務都會改到 `engine.py` 或 `web/index.html`，同時做會互相覆蓋。前一個 PR 合併後才開始下一個。

| 順序 | 任務 | 負責 | 為什麼這個順序 |
|---|---|---|---|
| 1 | **T7 公司結局** | ChatGPT | 試玩回饋最直接的問題（什麼都不做卻不會倒） |
| 2 | **T8 科技樹河道＋迷霧** | ChatGPT | 只改介面，風險低 |
| 2.5 | **T9 動畫＋音效回饋** | ChatGPT | 只改介面；先做好 `FX` 模組，後面的面板與會議畫面直接沿用 |
| 3 | **T2 企業名錄面板** | ChatGPT | 資料已就緒 |
| 4 | **T4 P2 會議畫面** | ChatGPT | 取代自動談判，最有感的新功能 |
| 5 | **T6 遊戲內教學** | ChatGPT | 等 P2 完成，教學第 9 步才能介紹會議 |
| 6 | **T4 P3 史實劇本戰** | ChatGPT | 依賴 P2 畫面 |
| 平行 | **T5 資料重做** | Gemini（Deep Research）→ Perplexity 抽查 | 純研究，不碰 repo |
| 平行 | **UMC／GF 2018 分支試玩** | 使用者 | 只能人工判斷 |
| Claude 回來後 | T4 P4／P5 規格、T5 機制設計、全部 PR 的總驗收 | Claude | — |

**每個 ChatGPT 指令開頭都加這行：**
```
Repository: siegfydj/chipwar2026 (private). Follow HANDOFF.md exactly: feature branch + PR, never push to main, never merge, report only verified outcomes (test count, lint output, CI result, PR link). If you cannot run Python on the private repo, ask the user for a ZIP of latest main and say so — never claim results you did not run.
```

**每個 PR 的共同驗收：** `python -m chipwar.lint` 0 errors；`python -m pytest -q` 全過；`python tools/build_web.py --out dist/chipwar.html` 成功；CI `build` 與 Cloudflare Pages 綠燈；不改既有平衡數值（除非任務明說可調哪個區塊）；手機寬度無橫向捲動。

---

## 2. 任務指令（直接複製貼上）

### ① T7 公司結局（ChatGPT）
```
Do task T7, spec in docs/design/PLAYTEST_2026-11-11.md §1. Start from latest main (includes T4 P1 card negotiation; keep its behaviour).
Add config.json "end_states" block and three end states: bankruptcy (existing rule OR negative book equity 4 consecutive quarters), delisting (listed and share price < 1 or market cap < 50 for 4 quarters), acquisition (listed, market cap < 5% of the strongest rival's estimated value and player stake < 30% for 4 quarters). Warn from the first quarter in danger (log + red banner in web UI, zh/en) with quarters remaining. Remove the artificial market-cap floor so negative equity shows market cap/share price 0 (never negative). Game-over screen shows the reason and the numbers.
With end_states.enabled=false the game must be bit-identical to current main (add a regression test like tests/golden_disabled_history.json). Save version +1, backward compatible.
Balance: TSMC normal 50 runs must stay 5–15% bankrupt (all end states combined); report all 8 companies (baseline main vs this branch, bankrupt/50, delta pp). Tune only the end_states block.
```
驗收：三種結局各有測試；disabled 時逐位元相同；8 家公司平衡表在 PR 描述內。

### ② T8 科技樹時間河道＋迷霧（ChatGPT）
```
Do task T8, spec in docs/design/PLAYTEST_2026-11-11.md §2: replace per-tech year labels with a horizontal era "river" (1987→2030 axis, lanes by kind, prerequisite lines, a "this year" marker), and fog of war — a tech shows its name/effect only when it is researched, researchable, or at least one prerequisite is done; otherwise show a "?" card with no name, effect or year. zh/en, phone width (only the river scrolls horizontally). UI only: web/index.html and minimal webapi.py state fields; no rule changes. Include phone + desktop screenshots in the PR.
```
驗收：未解鎖技術不洩漏名稱與年份；規則不變（114 項測試照過）。

### ②-2 T9 動畫＋音效回饋（ChatGPT，T8 之後）
```
Do task T9, spec in docs/design/FEEDBACK_FX.md (read it fully; its §3 table is the acceptance checklist). Every player action and every event outcome must have a visible animation/graphic effect AND a sound, in the style of business sim games (floating +/- money text, rolling numbers, coin particles, build/unlock banners, event cards that flip to show the result, an end-of-quarter report). Build one FX module next to the existing SFX (Web Audio, synthesized, no asset files, no CDN) and extend feedback() to drive both from state differences, not from message text. Add an "Animations: on / reduced / off" setting, honour prefers-reduced-motion, keep every effect skippable and ≤1.2s, phone width OK. UI only: web/index.html plus read-only webapi.py fields; no rule, data or balance changes. Do not copy art, music or assets from any existing game. PR must include the §3 table ticked row by row and phone + desktop captures.
```
驗收：`FEEDBACK_FX.md` §3 每一列都有效果與音效；關動畫／靜音各自有效；引擎與資料無變更。**之後的 T2、P2、T6、P3 都必須沿用 `FX`／`SFX`。**

### ③ T2 企業名錄面板（ChatGPT）
```
Do task T2. The data is already prepared and verified: docs/handoff/incoming/directory_draft.json (28 entries; notes in docs/handoff/incoming/gemini_t2_customers_notes.md). Do not change its facts.
1. Move it to chipwar/data/directory.json.
2. Lint checks in chipwar/lint.py: unique ids; node ids only from tech_nodes.json (or "待查"); active [start,end] with start<=end; roles match non-null as_customer/as_rival; rival ids that also exist in competitors.json must match. Add tests.
3. Add a "企業名錄 / Company Directory" panel in web/index.html (zh/en via the existing i18n): filter by role (customer/rival), each company shows segment, active years, and a milestone/node-history timeline; English mode shows name_en. Phone width. Add the file to the FILES manifest.
No engine or balance changes.
```

### ④ T4 P2 會議畫面（ChatGPT）
```
Implement T4 phase P2 per docs/design/CARD_BATTLE_ENGINE.md §10 P2 (engine core from P1 is on main: chipwar/negotiation.py).
webapi.py: meeting_state(), play_card(card_id), end_round(), auto_meeting(). Replace the P1 stop-gap (web auto-negotiates meetings) with a real meeting screen in web/index.html: committee member cards (weights as bars), support bar, hand (AP, costs, requirements, why a card is unplayable), rival play log, "委任幕僚 / Delegate to staff" button that calls auto_meeting. zh/en, phone width. Keep the CLI auto-negotiation fallback.
No engine rule or balance changes; all existing tests must pass. Include phone + desktop screenshots.
```

### ⑤ T6 遊戲內教學（ChatGPT，P2 合併後）
```
Do task T6 using the reviewed script docs/handoff/incoming/gemini_t6_tutorial_script.json (10 steps zh/en, notes in gemini_t6_tutorial_notes.md). Because T4 P2 is merged, use the "_after_t4" text for step 9. Implement a skippable, replayable first-game tutorial in web/index.html that highlights each step's target area (header, offers, rnd, fabs, finance, event, next, report, rivals); remember "seen" in localStorage wrapped in try/catch; confirm the next-quarter button label matches step 7. UI only.
```

### ⑥ T4 P3 史實劇本戰（ChatGPT，P2 合併後）
```
Implement T4 phase P3 per docs/design/CARD_BATTLE_ENGINE.md §8 and §10 P3: scripted historical battles from order_battles.json for TSMC players, "historical" vs "simulated" labelling shown in the UI, historical outcome shown next to the player's result. Add "battle": false and "contender_status": {"smic": "simulated_alternative"} to the Huawei 2020 case (no card battle), with lint checks. Also fix case nvidia_tsmc_riva128zx_1998 to record dual sourcing (SGS-Thomson + TSMC), per Perplexity verification. Balance: TSMC normal 50 runs stays within 5–15% bankrupt; report all 8 companies.
```

### ⑦ T5 資料重做（Gemini，開 Deep Research 模式，新對話）
```
上一版所有數值皆為「待查」，無法使用，請用網路搜尋重做 Part A、B、C。「待查」只用於確實找不到公開來源的格子；有公開財報或業界報告的數據（TSMC 年報營收、資本支出、產能；TrendForce／IC Insights 的晶圓代工總營收；ASML、Nikon、Canon 年報的出貨台數與營收）請直接給數值，並標 confidence（high/med/low）與 basis（來源名稱與年份）。估算值可用整數或區間並標 low，但不要留空。不要寫真人姓名。每個 Part 一則訊息，JSON 放在 code block。
Part A：1987–2030 每年 {year, foundry_revenue_usd_b, foundry_wafer_shipments_k8eq_per_year, leading_node_share, cycle(boom/normal/bust), confidence, basis}；2026 起加 "projection": true。1996、1998、2001、2009、2023 請考慮 bust。
Part B-1：TSMC 1987–2025 每年 {year, fabs, capacity_k8eq_per_month, capex_usd_b, revenue_usd_b, confidence, basis}。
Part B-2：10 個世代（2um–0.8um、0.5–0.25um、0.18–0.13um、90–40nm、28nm、16/14nm、7nm、5nm、3nm、2nm）：{node_class, wafer_size_inch, capacity_wafers_per_month, cost_usd_b, build_months, litho_scanners, euv_scanners, confidence, basis}。
Part B-3：竹科、南科、中科、海外廠的量化限制：首座廠年份、用水（萬噸/日）、用電（MW）。南科約 2000 年起有廠、中科 Fab 15 約 2011 年投產。
Part C：{"suppliers":[{"id":"asml","share_by_year":{"1987":..,...,"2025":..},"metric":"revenue 或 units"}...], "tool_generations":[{gen, first_ship_year, units_per_year, price_range_usd_m, confidence, basis}], "milestones":[{year, text_zh, confidence}]}。EUV 分兩筆：NXE:3100（2010 預量產）、NXE:3400B（2017 量產）。milestones 要含：2002–2004 浸潤式提案、Nikon 浸潤式落後、2012 客戶共同投資 ASML、EUV 配貨優先、2019–2023 對中國 EUV/DUV 出口管制、2023 首台 High-NA 交給 Intel 奧勒岡。
完成後用「分享 → 匯出至 Google 文件」並給我真實連結。
```
參考值（用來抽查，非給 Gemini）：TSMC 營收（US$B）1994≈0.7、2000≈5.0、2010≈13.3、2020≈45.5、2024≈90；capex 2021≈30、2022≈36、2023≈30；晶圓代工總營收 2010≈30、2020≈85、2024≈130–140。
回來後：交 Perplexity 抽查 TSMC 財務與 ASML 市占，再由 ChatGPT 依 `NEXT_TASKS.md` T5 規格放進 `chipwar/data/`（只放資料＋lint，不改引擎）。

---

## 3. 審查方式（Claude 不在時）

- **ChatGPT 的 PR**：使用者看 CI 兩個綠燈＋PR 描述裡有實際測試數與平衡表才合併；沒有實際命令輸出的 PR 先不要合併，留給 Claude 回來驗收。
- **Gemini 的資料**：一律匯出成 Google 文件（真實連結，不能是 Gemini 自己編的網址），先存 `docs/handoff/incoming/`，由 Perplexity 抽查，**不要直接放進 `chipwar/data/`**。
- **常見問題**：Gemini 讀不到私人 GitHub，需要附資料時請用 Google 文件；ChatGPT 若無法在私人 repo 執行 Python，請下載 main 的 ZIP 給它。

## 4. 不能動的決定（使用者已確認）

- **特殊人物 exec_049～054**：必須保留穩定 ID 與角色資料。依使用者最新決定，`exec_051` 的顯示姓名、小傳與外觀可進一步虛構化修飾，避免直接對應 Jensen Huang；`exec_049` Alice Huang 是唯一可完整顯示角色名與原創角色設定者，不遮字。Alice 的遊戲間諜事件仍屬遊戲劇情，不宣稱為現實事實。詳見 `docs/handoff/incoming/executives_draft_notes.md`。
- **公司名稱匿名化延後至最後發行階段**：開發中保留穩定內部 ID；只在最終內容／視覺階段替換顯示名稱、商標與識別圖，不得破壞歷史資料與存檔相容性。
- 三星、英特爾低破產率是刻意設計；特許半導體約 52% 破產維持。
- UMC 2018、GlobalFoundries 2018 的「繼續投資先進製程」分支**待使用者試玩**，任何代理都不得改動或自行決定。
- 史實與模擬必須分開標示；Huawei 2020 不做卡牌戰，SMIC 只能標「可能的替代供應來源（遊戲推演）」。
- 所有行動與事件都要有動畫／圖像＋音效回饋（2026-11-12），新介面一律沿用 `FX`／`SFX`（`docs/design/FEEDBACK_FX.md`）。
- T4 P1 的 `card_battle` 調參（委員 1/2/3、配額 2 季、手牌 4）與「網頁自動談判」暫時方案已接受，P2 才取代。
- GlobalFoundries 在種子 51–100 為 +12pp（驗收種子 1–50 在範圍內），已知、可接受，P2 後再調。

## 5. Claude 回來後的接手清單

1. 讀本檔與 `HANDOFF.md`，查 main、所有 open PR、CI。
2. 逐一重跑已合併／待合併 PR 的 lint、pytest、平衡模擬（TSMC＋8 家）。
3. 寫 T4 P4（預算審議攻防戰）與 P5（事件卡牌化）的引擎規格。
4. 審查 T5 資料並設計供應商／曝光機機制。
5. 更新本檔與 `NEXT_TASKS.md` 的狀態。
6. 審查 T17 B2a [PR #50](https://github.com/siegfydj/chipwar2026/pull/50)：Draft，feature CI 已通過；核對技術力公式／資料、迷霧與手機版 UI，審查前不得合併。
