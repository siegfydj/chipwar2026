# EXECUTIVES_FACTIONS — 高管、廠區、關鍵機台、陣營商戰 v1.0（任務 T10～T13）

> 來源：使用者 2026-11-12 提供的 `types.ts` 構想（KOEI 三國式四元素：武將→高管、城池→晶圓廠、寶物→機台與 EDA、計略外交→商戰與地緣政治）。
> 本文件把該構想改寫成本專案可實作的規格。**原始 `types.ts` 只是概念草稿，不放進 repo**：本專案引擎是 Python，內容在 `chipwar/data/*.json`。

## 0. 對原始草稿的調整（必須遵守）

| 草稿 | 本專案的做法 | 原因 |
|---|---|---|
| TypeScript interface | Python dataclass＋`chipwar/data/*.json`，由 lint 檢查 schema | 引擎是 Python（Pyodide 網頁版共用） |
| 高管姓名用真實人物（張忠謀、梁孟松） | **一律使用虛構姓名與原型（archetype）**，不得影射可辨識的真實個人；公司與產品可用真名 | 專案既有規則「遊戲資料不得出現真實人名」。**例外（使用者 2026-11-13 核准）**：五位遮字姓名的特殊人物（`based_on_real_person`），由 `executives.special_characters` 開關控制，見 `docs/handoff/incoming/executives_draft_notes.md` |
| 欄位 `驻扎人員`（簡體、中英混用） | `staff_ids` | 識別字一律英文 snake_case |
| `Faction` 另立一套陣營資料 | 沿用現有玩家公司（`companies.json`）與對手（`competitors.json`），只加新欄位 | 避免兩套重複狀態 |
| `Fab` 另立 | 擴充現有 `engine.Fab`，不重寫 | 現有產能、良率、建廠邏輯與平衡不能壞 |
| `Equipment` 另立供應商 | 接上已合併的 `litho.json`、`suppliers.json`（T5） | 已有查證過的資料 |
| 「技術竊取、商業間諜」 | 只做**防禦面與合法手段**：專利訴訟、挖角、交叉授權、遊說；玩家不能主動竊取 | 避免把違法行為做成玩法獎勵 |

**共同規則（四個任務都適用）**
1. 每個系統在 `config.json` 有獨立區塊與 `enabled`；`enabled=false` 時與合併前**逐位元相同**（比照 `tests/golden_disabled_history.json` 加回歸測試）。
2. 所有數值在資料檔；隨機只用 `eng.rng`；存檔 `save.VERSION` +1 且可讀舊檔。
3. 平衡驗收同 `HANDOFF.md`：TSMC normal 50 局破產 5～15%、28nm≈2011、7nm≈2018（±1 年）；其他 7 家破產率與合併前相差 ±10pp；spam bot 仍失敗。達不到只能調該系統自己的區塊。
4. 介面一律沿用 `FX`／`SFX`（`FEEDBACK_FX.md`），中英雙語，手機寬度可用。
5. 模擬 bot 必須有對應的自動決策（否則無法驗收平衡）。

---

## T10｜高管（Executive）

資料 `chipwar/data/executives.json`：
```json
{"id": "exec_ops_01", "name_zh": "（虛構）", "name_en": "(fictional)", "archetype": "yield_master",
 "available": [1987, 2005], "home": "any | <company id>",
 "stamina": 80, "operations": 92, "research": 60, "business": 45, "loyalty": 75, "salary": 1.2,
 "bio_zh": "…", "bio_en": "…"}
```
- 五項屬性 0～100：`stamina` 精力、`operations` 營運、`research` 研發、`business` 商務、`loyalty` 忠誠；`salary` 為每年百萬美元，每季扣 1/4。
- 職位（每人同時只能一個）：`ceo`、`cto`（研發長）、`coo`（營運長）、`cso`（業務長）、`fab_manager:<fab id>`。
- 效果（係數在 `config.json` `executives` 區塊，初始值保守）：
  - 研發長 `research` → 研發進度倍率 `1 + (research − 50) × k_research`。
  - 營運長／廠長 `operations` → 良率爬升速度與良率上限小幅加成（廠長只影響自己的廠）。
  - 業務長 `business` → 年度會議 `trust` 面向加分、客戶關係成長。
  - 執行長：三項各取 1/3 的全公司加成。
- 精力：每季依負荷下降、閒置回復；低於 30 效果減半，低於 10 請假一季。
- 忠誠：薪資低於行情、公司虧損、被冷凍時下降；獎金、升遷、公司成長時上升。**低於 70 可能被對手挖角**（機率依差距與對手 `poach_aggr`）；被挖走後該對手在相關節點的時程小幅提前（上限由設定控制）。
- 招募：每年一次人才市場（3～5 人，依年代與公司商譽）；可對對手高管開價挖角（成本＝年薪 × 倍數，成功率看商務與對方忠誠）。
- 人數上限依公司規模（設定檔）。初始名單：每家可玩公司 2～3 位，全庫 40～60 位，涵蓋 1987～2030。
- **領域主管**（2026-11-14）：五個技術領域各可指派一位高管，依屬性與原型放大技術力的取得倍率，規則見 `TECH_CAPABILITY.md` §6；談判高手與商務屬性影響情報探查（§8）。
- 驗收：效果公式、精力、忠誠與挖角、招募、薪資入帳、職位唯一性、disabled 回歸，各有測試。

## T11｜廠區擴充（Fab）

在現有 `Fab` 上新增欄位（舊存檔給預設值）：
| 欄位 | 意義 |
|---|---|
| `name_zh`／`name_en` | 廠區名稱（玩家可改名；預設依地點與序號） |
| `site` | 地點（影響建廠成本、補貼、地緣事件）；地點表放 `config.json` |
| `manager_id` | 廠長（T10） |
| `staff_ids` | 派駐高管 |
| `capex_level` 1～10 | 可升級到的製程上限與擴產效率；升級要花錢與時間 |
| `ip_defense` 0～100 | 專利壁壘：降低 T13 訴訟與挖角造成的損失 |

`capacity`、`node`（對應草稿的 `currentNode`）沿用現有欄位，不改既有產能與良率公式；新欄位只以加成方式作用。T5 的 `fab_history.json` 可用來產生史實廠名與年份的參考顯示（標示「史實」）。

## T12｜關鍵機台與工具（Equipment）

資料 `chipwar/data/equipment.json`：
```json
{"id": "litho_euv_gen1", "name": "EUV scanner (gen 1)", "type": "LITHOGRAPHY | EDA_SOFTWARE | IP_CORE",
 "vendor": "<suppliers.json id>", "available_from": 2018, "unique": false, "stock_per_year": 6,
 "price": 150, "requires_node": "7nm",
 "bonuses": {"research": 0, "operations": 0, "capacity_pct": 0, "yield_cap": 0.02},
 "source": "litho.json:<generation id>"}
```
- 機台型號與年代必須對應 `litho.json`／`suppliers.json`；可使用真實廠商與產品世代名稱，數值標示為遊戲設定。
- 配置對象：`LITHOGRAPHY` 配給晶圓廠；`EDA_SOFTWARE`、`IP_CORE` 可配給高管（對應草稿的「賞賜寶物」）或全公司。
- **稀缺性是玩法核心**：每年供應量有限（`stock_per_year`），玩家與對手依下單順序、供應商關係（`suppliers.json`）、T13 的管制狀態分配；`unique` 的首台機台只有一家拿得到。
- 先進節點可設「沒有對應世代的曝光機就不能量產」（由設定開關，預設只給加成不設硬門檻，平衡通過後再開）。
- 驗收：配額分配可重現、管制時買不到、配置與卸下、加成結算、disabled 回歸。

## T13｜陣營商戰與地緣政治（Faction）

不另建 `Faction`：在公司狀態加
```json
{"reputation": 60, "diplomacy": {"<company id>": "ALLIANCE | NEUTRAL | SANCTIONED"}, "active_strategies": []}
```
- `reputation` 商譽 0～100：準時交貨、良率、違約、訴訟結果會改變；影響客戶下單意願與人才市場品質。現有 `cash` 與科技進度沿用（不新增 `techLevel`，由已研發節點推導）。
- 外交狀態：`ALLIANCE`（交叉授權、共同研發、互不挖角）、`NEUTRAL`、`SANCTIONED`（出口管制／禁運：依現有歷史事件觸發，影響設備採購與特定客戶；**不得由玩家任意對他人發動國家級制裁**）。
- 計略（一次一項、有成本、冷卻與風險，全部是合法商業手段）：
  | id | 效果 | 風險 |
  |---|---|---|
  | `patent_suit` 專利訴訟 | 拖慢對手某節點、可能獲賠 | 敗訴賠錢、商譽下降；對方 `ip_defense` 高則成功率低 |
  | `cross_license` 交叉授權 | 雙方研發小幅加速、轉為同盟 | 失去對該對手的訴訟權 |
  | `talent_raid` 挖角攻勢 | 提高對該對手高管的挖角成功率 | 關係惡化、對方反挖 |
  | `price_war` 價格戰 | 搶成熟製程訂單 | 毛利下降 |
  | `lobby` 遊說與補貼申請 | 取得建廠補貼或減緩管制影響 | 花錢、可能無效 |
  | `intel_probe` 情報探查 | 探查對手的技術力與研發狀況；與 `TECH_CAPABILITY.md` §8 共用同一套規則，只取得資訊，不轉移技術 | 秘密手段有曝光風險 |
| `pr_campaign` 公關 | 回復商譽 | 花錢 |
- 草稿中的「做空報告」改為**被動事件**（玩家可能成為目標，以公關或財報表現化解），玩家不能主動散布不實資訊。
- 對手 AI 依 `competitors.json` 的性格參數使用同一套計略（可重現）。
- **對手探查與適應（2026-11-14 擁有者裁示）**：對手依開局難度探查玩家，並依取得的情資加速、減速或大力搶單；頻率、等級上限、觸發條件與上限見 `TECH_CAPABILITY.md` §12，決議 `decisions/PR-005-budget-meeting-and-rival-adaptation.md`。情報預算在部門預算會議編列（§11）。秘密手段只開放給擁有間諜型人物的公司。
- 已有 T4 卡牌會議：計略與同盟狀態可成為卡片門檻或加分，細節併入 T4 P5 規格。

---

## 實作順序與分工

| 順序 | 任務 | 負責 | 前置 |
|---|---|---|---|
| 1 | T10 資料：虛構高管 40～60 位 | Gemini 產生 → Claude／ChatGPT lint 與審查（重點：不得影射真人） | — |
| 2 | T10 引擎＋介面 | ChatGPT | T9 完成（沿用 FX） |
| 3 | T11 廠區擴充 | ChatGPT | T10 |
| 4 | T12 資料（對應 `litho.json`）→ 引擎＋介面 | ChatGPT；事實由 Perplexity 抽查 | T11 |
| 5 | T13 商戰與外交 | Claude 先補數值規格 → ChatGPT | T10～T12、T4 P3 |

每個任務一個 PR（資料與引擎可分開），不得直接推 main；順位排在 `HANDOFF_WHILE_CLAUDE_AWAY.md` 既有清單（T9、T2、P2、T6、P3）之後，T10 資料可平行進行。
