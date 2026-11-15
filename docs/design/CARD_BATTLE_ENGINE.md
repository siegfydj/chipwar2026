# CARD_BATTLE_ENGINE — 卡牌談判引擎介面規格 v1.0

> 依據：`docs/design/CARD_BATTLE.md`（玩法）。資料：`chipwar/data/cards.json`、`committee.json`、`order_battles.json`（T3，已合併）。
> 本文件是 T4 的開發規格。實作分三期（§10），每期一個 PR；**不得直接推 main**，每期都要通過 lint、pytest、web build 與 §9 的平衡驗收。
> 原則：引擎保持純邏輯（不 print、不 input）、所有可調數字放在資料檔、同一 seed 結果可重現、存檔可完整還原。

---

## 1. 範圍與取代關係

| 現況（main） | T4 之後 |
|---|---|
| `_generate_offers()` 對每張訂單擲骰：`rng.random() > comp.share(node, leading)` 就被對手搶走（玩家看不到過程） | **委員客戶**的訂單改用年度會議得到的**配額（allocation）**決定勝率與價格；其他客戶維持原本的 `comp.share` 擲骰 |
| 客戶關係只影響被選中機率與解約 | 關係值同時是會議中「信任」面向的分數來源與卡片門檻 |

不改：市場需求上限（`market.py`）、對手技術時程（`competitors.py`）、財務、事件、平衡數值。

## 2. 新增資料設定（`config.json` 新增區塊，數值為初始值，可由平衡調整）

```json
"card_battle": {
  "enabled": true,
  "meeting_quarter": 4,
  "committee_size": {"easy": 3, "normal": 4, "hard": 5},
  "rounds": 3,
  "ap_per_round": 3,
  "hand_size": 5,
  "rival_ap_per_round": {"easy": 2, "normal": 3, "hard": 4},
  "support_k": 12,
  "support_clamp": [5, 95],
  "direct_support_mult": 2,
  "penalty_mult": {"none": 1.0, "low": 1.0, "med": 1.25, "high": 1.5},
  "allocation_quarters": 4,
  "scripted_quarter": 2
}
```
`card_battle.enabled = false` 時，引擎行為必須與 T4 之前**逐位元相同**（同 seed 同結果），作為回歸保護。

## 3. 會議流程（狀態機）

```
_begin_quarter()
  ├─ 既有：check_unlock → comp.update → traits → _generate_offers → roll_event
  └─ 新增：若 quarter == meeting_quarter 且 enabled → self.pending_meeting = build_meeting()
step_quarter() 在 pending_event 或 pending_meeting 存在時拒絕執行（同現有事件機制）
事件優先：若同季有 pending_event，玩家先處理事件，再處理會議。
```

`pending_meeting` 結構（可 JSON 序列化）：
```json
{
  "kind": "annual" | "scripted",
  "case_id": null | "<order_battles id>",
  "label": "historical" | "simulated",
  "members": [ { "client": "Apple", "rival_id": "samsung", "weights": {...},
                 "player_score": {"price":5.0,...}, "rival_score": {...},
                 "mods_player": {...}, "mods_rival": {...}, "direct_support": 0,
                 "support": 50, "done": false, "plays": [] } ],
  "current": 0,            // 正在談判的委員索引
  "round": 1,
  "ap": 3,
  "hand": ["card_id", ...],
  "used": ["card_id", ...]
}
```
每位委員依序談判 `rounds` 回合；回合結束時對手 AI 出牌；全部委員完成後呼叫 `finish_meeting()`。

## 4. 委員選取 `select_committee(eng) -> list`

1. 候選：`committee.json` 中 `eras` 涵蓋今年、對應 `clients.json` 客戶仍活躍、未被 `banned_until` 或 traits 禁止的客戶。
2. 依 `vol_max × (0.5 + relation/100)` 由大到小排序，取前 `committee_size[difficulty]` 位。
3. 每位委員的對手 `rival_id`：在該客戶偏好節點（leading 客戶＝玩家最佳節點，mature 客戶＝玩家最大產能節點）上 `comp.covering()` 中 `rival_weight` 最大者。沒有任何對手覆蓋時，該委員不談判，直接給配額 1.0（獨佔紅利，與現行一致）。
4. 委員權重取該客戶 `committee.json` 中涵蓋今年的 era。

## 5. 基礎分數（0～10，會議開始時計算一次）

| 面向 | 玩家 | 對手 |
|---|---|---|
| price | `5 × 玩家價格係數`：traits `price_mult` 與現有 `oversupply_factor` 的倒數，夾在 0～10 | `5 × rival.price_aggr`，夾在 0～10 |
| tech | `5 + 1.5 × (玩家最佳節點序 − 對手最佳節點序)`，夾在 0～10 | `10 − 玩家值` |
| yield | 玩家在該節點運轉中晶圓廠平均良率：`(y − 0.5) / 0.45 × 10` | 固定 5（difficulty 可調） |
| capacity | `min(10, 可用產能 / 該客戶 vol_max 參考量 × 5)` | 固定 5 |
| trust | `relation(client) / 10` | 5；對手為 IDM（samsung、intel_foundry）時 3 |
| ecosystem | 已研發的 packaging 類技術數 × 2，最多 10 | 5（samsung、intel_foundry 為 6） |

加權總分：`P = Σ w_c × (score_c + mods_player_c) / 100`，`R` 同理（只計 `mods_rival`，`rival_<c>` 效果寫入 `mods_rival` 的負值）。
支持度：`support = clamp(50 + support_k × (P − R) + direct_support_mult × direct_support, support_clamp)`。每次出牌後重算。

## 6. 卡片結算

- **可用性 `card_playable(eng, card, member)`**：`side == "player"`；`ap ≤ 剩餘 AP`；`requires.tech` 為 null 或已研發（`tech_tree`）；`requires.company_type` 為 `any`，或與玩家公司類型相符（`pure_play`：tsmc、umc、chartered、globalfoundries、smic、startup；`idm`：samsung、intel_foundry）；`relation(client) ≥ requires.min_relationship`；`cost.cash ≤ 現金`；本場未使用過。
- **效果**：`criterion ∈ {price…ecosystem}` 加到 `mods_player`；`rival_<c>` 從 `mods_rival` 扣除；`support` 加到 `direct_support`。
- **成本（立即）**：扣 `cost.cash`。
- **成本（延後，寫入配額）**：`margin_pct` 加總為該委員配額的價格折扣；`reserve_capacity_pct` 加總為保證量（見 §7）；`penalty_risk` 取本場最高等級為違約加成。
- **抽牌**：會議開始時以 `eng.rng` 洗牌一次，從可用卡中抽 `hand_size` 張；每位委員談判開始時補滿手牌。所有隨機只用 `eng.rng`。
- **對手 AI `rival_play(member)`**：牌庫為 `side == "rival"` 且 `rivals` 含 `rival_id` 的卡；每回合 `rival_ap_per_round[difficulty]` 點，貪婪選擇「委員權重 × 效果值 / AP」最高者，同分取 id 字母序（確保可重現）。
- **玩家自動談判 `auto_play(member)`**：與對手 AI 相同的貪婪法，但跳過現金成本超過現金 20% 的卡。供模擬 bot 與介面上的「委任幕僚」按鈕使用。

## 7. 會議結果 → 配額 `finish_meeting()`

每位委員產生：
```json
allocations["Apple"] = {"share": support/100, "until_t": t + allocation_quarters,
                        "price_mult": 1 - Σmargin_pct/100, "reserve": Σreserve_capacity_pct/100,
                        "penalty_mult": penalty_mult[max_risk], "rival_id": "samsung", "label": "historical|simulated"}
```
`_generate_offers()` 修改點（只限 `client in allocations` 且 `t < until_t`）：
1. 勝負：以 `share` 取代 `comp.share(node, leading)` 作為不被搶走的機率（仍用 `eng.rng`，維持可重現）。
2. 價格：乘上 `price_mult`。
3. 保證量：`reserve > 0` 時，該客戶在配額期間每季至少產生一張量為 `reserve × 參考量` 的訂單（若市場仍有可分配需求）。
4. 違約：此客戶合約的短交罰款乘上 `penalty_mult`。

會議摘要寫入 `self.meeting_log`（最近 8 場）並 `log()` 一行：「年度產能分配會議：拿下 X%（Apple）、Y%（NVIDIA）…」。

## 8. 史實劇本戰（`kind = "scripted"`）

- 觸發：`order_battles.json` 中 `year` == 今年、玩家為 **tsmc**、`contenders` 含 `tsmc` 與另一家**今年活躍**的遊戲對手時，於 `scripted_quarter` 開場，只有一位委員（該案客戶）。權重取 `committee.json`；`deciding_factors` 中列出的面向各 +10，其餘等比例縮減，維持總和 100。
- **史實與模擬必須分開標示**（使用者 2026-11-11 決定）：
  - 有史實對手的案例：`label = "historical"`。結算後顯示 `what_happened_zh` 作為「史實結果」，與玩家結果並列；玩家結果不改寫史實文字。
  - 史實上**只有台積電單一供應商**的案例（例：RIVA 128ZX 1998、Blackwell CoWoS）：**不新增史實競爭者**。若要進行對戰，對手由遊戲規則挑選（§4 第 3 點），`label = "simulated"`，畫面必須顯示「模擬對手（非史實）」。
  - **Huawei 2020 出口管制**：不做卡牌戰。保留為歷史事件（停止供貨）；SMIC 在資料中標為「可能的替代供應來源（遊戲推演）」，不得寫成「2020 年已證實的競爭者」。實作時在 `order_battles.json` 該案加上 `"battle": false` 與 `"contender_status": {"smic": "simulated_alternative"}`，並由 lint 檢查這兩個欄位的合法值。
- 玩家不是 tsmc 時，劇本戰不觸發（年度會議照常）。

## 9. 驗收標準

**功能**
- `card_battle.enabled = false`：與 T4 前同 seed 結果完全一致（新增測試比對 20 季的 history）。
- 會議期間 `step_quarter()` 會拒絕；事件與會議同季時先事件後會議。
- 存檔：`pending_meeting`、`allocations`、`meeting_log` 存入存檔，`save.VERSION` 加 1，舊版存檔可載入（缺的欄位給預設值）；會議進行中存檔、讀檔後繼續，結果與不存檔相同。
- 不可用的卡片（AP 不足、技術未研發、現金不足、關係不足、類型不符）不能出，錯誤訊息中英皆有。

**平衡**（`tools/simulate.py`，bot 使用 `auto_play`，normal，50 局）
- TSMC：破產 5～15%，28nm ≈ 2011、7nm ≈ 2018（±1 年）。
- 其他公司：破產率與目前 main 相差 ±10 個百分點以內；「一直蓋廠」bot 仍然失敗。
- 若達不到，只能調 `card_battle` 區塊的數值，不得改其他平衡數值；調整結果寫入 `docs/DESIGN.md`。

**測試（至少）**：委員選取、基礎分數邊界、卡片可用性五種條件、效果與成本結算、對手 AI 可重現、配額影響 `_generate_offers`、劇本戰觸發與標示、Huawei 案不觸發、存讀檔、disabled 回歸。

## 10. 實作分期（給 ChatGPT）

| 期 | 內容 | 不做 |
|---|---|---|
| **P1 引擎核心** | 新模組 `chipwar/negotiation.py`（§3～§7 的所有函式）、engine 掛鉤、config、save、模擬 bot 的 `auto_play`、lint 與測試、平衡驗收 | 介面、劇本戰 |
| **P2 網頁介面** | `webapi.py` 新增 `meeting_state()`、`play_card(card_id)`、`end_round()`、`auto_meeting()`；`web/index.html` 會議畫面：委員卡（權重雷達或長條）、支持度條、手牌（顯示 AP、成本、門檻）、對手出牌紀錄、「委任幕僚」按鈕；中英雙語；手機寬度可用 | 劇本戰 |
| **P3 史實劇本戰** | §8 全部，含 `order_battles.json` 的 `battle`／`contender_status` 欄位與 lint、史實結果並列顯示 | — |

每期 PR 描述必須附：測試數、lint 結果、平衡驗收表（P1、P3）、手機截圖（P2）。
