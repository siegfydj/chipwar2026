# PR-013 廠區、設備採購與陣營商戰（R-023／T11～T13）五人小組評估（2026-11-23）

> 狀態：**提案，待擁有者裁示**。本紀錄只做評估，不改任何規格、資料或程式；`REQUIREMENTS.md` R-023 維持 `todo`。
> 編號說明：`PR-011`（Gate A 美術）與 `PR-012`（賣廠第一階段）已在其他文件中被預留，故本批從 `PR-013` 起編，避免撞號。
> 執行者：Claude，依 `PANEL_REVIEW.md` 分別以五個角色立場撰寫；最終決定權在擁有者。

## 議題

R-023 要不要做、以什麼切法與順序做：T11 廠區擴充、T12 關鍵機台（與 `TECH_HARDWARE_DEPENDENCIES.md` 階段 C／D 合併）、T13 陣營商戰與外交。

觸發小組的條件（`PANEL_REVIEW.md` §1）：
1. 設備稀缺與出口管制可能讓任一公司破產率變動超過 ±10pp，且新增核心流程（設備採購、外交狀態）。
2. T13 的 `SANCTIONED`、專利訴訟、被動「做空報告」事件涉及真實公司的負面描寫，與 R-029 的法務確認交會。
3. 三份規格的實作順序互相矛盾（見背景）。

## 背景（2026-11-23 於 main 查證）

**已有的資料與程式**
- 資料：`litho.json`、`suppliers.json`（14 家）、`tech_hardware.json`、`fab_history.json`、`competitors.json`。
- 程式：`executives.py`（含對手挖角 `poach_aggr`）、`tech_capability.py`、`tech_licensing.py`（預設關閉）。存檔 `save.VERSION = 7`。
- `config.json` 中帶 `enabled` 的區塊：card_battle、end_states、tech_capability、tech_licensing、finance_negotiation、card_rules、executives；**沒有** equipment、faction、intel 區塊。

**沒有的東西**
- 沒有 `equipment.json`、沒有設備或外交的引擎模組、沒有 `Fab` 的 `site`／`capex_level`／`ip_defense` 欄位；R-023 三條驗收皆無證據。

**規格互相矛盾之處**
| 項目 | 說法 A | 說法 B | 說法 C |
|---|---|---|---|
| 實作順序 | `EXECUTIVES_FACTIONS.md`：T10→T11→T12→T13 | `ORDER_COMBAT_SYSTEM.md` §9：T11～T13「之後再進行」，排在訂單戰鬥之後 | `TECH_HARDWARE_DEPENDENCIES.md` §5：曝光機（＝T12）在 B2a→B2b＋L 之後（階段 C） |
| 機台資料檔 | `EXECUTIVES_FACTIONS.md` T12：新建 `equipment.json`，三類型 | `TECH_HARDWARE_DEPENDENCIES.md` §4：T12 資料即其延伸，「不另建兩套」，另有其餘 24 類設備與 EDA 層級 | — |
| 對手情報 | T13 `intel_probe` | `TECH_CAPABILITY.md` §8 已定案同一套規則（PR-004、PR-005） | 兩處已明文共用，不算矛盾，但 B4／B5 尚未實作 |

**與既有系統可能重疊（需確認，不可假設已解決）**
- `talent_raid` 與 `executives.py` 的對手挖角機制。
- `cross_license` 與 `tech_licensing.py` 的技術授權。
- T13 的 `reputation`（商譽 0～100）與公司現有的 `trust`：`finance_negotiation.py` 已把 `trust` 註解為「ecosystem and reputation」，目前 `Fab` 只有 name／node／capacity／yield_rate／cost／book_value／quarters_to_complete，公司狀態也沒有 `reputation` 或 `diplomacy`。商譽要新增還是沿用 `trust`，規格沒有寫。

## 各角色發言

**Program Lead**
- 要動的模組：`engine.Fab`（新欄位只做加成，不改既有產能與良率公式）、新的設備模組、`competitors.py`（對手採購與計略決策）、`save.py`（升到 v8）、`webapi.py`、lint。
- 可以用 `enabled` 隔離：T11 欄位、T12 設備、T13 計略各一個開關，關閉時以 `tests/golden_disabled_history.json` 的方式驗證逐位元相同。
- **存檔是排隊資源**：`PR-012` 的賣廠第一階段也要改存檔，兩者不能各自升 v8。建議先決定誰先走，後者 rebase。
- 工作量與順序：T11 最小、T12 最大（要接供應分配、交期、成熟度良率懲罰）、T13 依賴 T10 與商譽。**把三者放在同一個 R 編號底下做成一個 PR 不可行**，必須拆。
- 對「必須擁有曝光機才能量產」的硬門檻持**保留**：`PR-006` 已有前例，固定研發時間讓經濟失衡；設備硬門檻同類風險，預設只給加成。

**Visual Lead**
- 玩家要看得懂「為什麼買不到機台」：需要供應表（年供給、已配、已被誰拿走）、交期倒數、管制狀態標籤。
- 新圖像零件：廠區地點圖示、設備卡（曝光機／EDA／IP）、外交狀態徽章、計略選單。依專案規則，**美術只交給 ChatGPT 產出**，Claude 不做；本批全部先用文字與既有 BeOS 元件占位。
- 手機寬度：設備供應表要能退化成清單；外交狀態不能只靠顏色。

**企劃**
- 稀缺是玩法核心，但前提是玩家**有選擇與反制**：配貨順序、與供應商的關係、授權替代路線（`tech_licensing`）、遊說。若只有「買不到」而無出路，等於隨機懲罰。
- `SANCTIONED` 只能由歷史事件觸發，玩家不得任意制裁他人（規格已寫）；我同意並要求**同樣規則套用到對手 AI**，否則對手可以「合法地」用外交狀態對玩家做必敗局。
- 風險與報酬：價格戰、挖角、訴訟各有成本；要確認它們不會與既有挖角、授權重複計算同一個效果。
- 長局節奏：設備交期（季數）會把玩家的規劃拉長，與「不設固定研發時間」的 `PR-006` 精神需要一致，建議交期只影響**產能與良率**，不阻擋研發。

**音樂**
- 無新增音源需求：配貨成功 `accept`、買不到與管制 `bad`／`alert`、計略成功失敗沿用既有。
- 風險：每季多筆配貨結果若各自出聲會疲勞；要求**同一季只播一次彙總提示**，靜音時資訊由文字完整呈現。

**測試 QA**
- 可寫成測試：配額分配可重現（同 seed 同順序同結果）、管制期間買不到、配置與卸下、加成結算、disabled 回歸、存檔來回。
- 漏洞：同一季重複下單洗配額、讀檔重抽分配、玩家在管制生效前一刻存檔再讀、對手 bot 未實作導致平衡無法量測（`EXECUTIVES_FACTIONS.md` 共同規則 5 要求 bot 必須有對應決策）。
- **平衡量測**：必須以「任何非正常結束（破產、下市、被併購）」計失敗（`TECH_HARDWARE_DEPENDENCIES.md` §5 的 2026-11-15 更新），台積電 50 局 5～15%，其他 7 家與合併前相差 ±10pp，spam bot 仍失敗。
- **否決權提醒**：若某方案讓同 seed 結果不可重現（例如以現實時間或讀檔次數影響配額），QA 否決。

## 交叉質疑
- Program Lead → 企劃：把外交狀態全交給歷史事件，玩家是否太被動？回應：計略表仍有 `lobby`、`cross_license`、`pr_campaign` 三條主動路線，被動的只有制裁本身。
- 企劃 → Program Lead：三個開關分別隔離，會不會出現「開 T13 不開 T12」的無意義組合？回應：lint 要檢查相依（T13 的 `SANCTIONED` 效果依賴 T12 的設備採購，單獨開啟時只顯示狀態、不產生效果）。
- QA → Visual：供應表若顯示「對手已拿走幾台」，是否洩漏迷霧資訊？回應：必須走 R-025／`TECH_CAPABILITY.md` §7 的情報等級，未達等級只顯示「供給吃緊」，不顯示對手數量。
- Visual → QA：手機寬度下配貨表的驗收如何寫？回應：以 390px 截圖＋無水平捲動作為 UI 驗收項，沿用既有 Playwright 流程。

## 決議條文（提案）

1. **順序**：採 `TECH_HARDWARE_DEPENDENCIES.md` §5 與 `PR-006` 的排序為準——設備取得（階段 C）排在 B2a／B2b／授權之後；T11 廠區欄位最小可先行；T13 排最後。`ORDER_COMBAT_SYSTEM.md` §9 的「T11～T13 在訂單戰鬥之後」與之相容，不衝突，但需在 `EXECUTIVES_FACTIONS.md` 的實作順序表加註「以本決議為準」。（待擁有者確認，見未決事項 1。）
2. **資料檔**：單一設備資料來源，以 `TECH_HARDWARE_DEPENDENCIES.md` 的 `tech_hardware.json` 延伸為準；`EXECUTIVES_FACTIONS.md` T12 的 `equipment.json` 示意 schema 改為指向該檔，不另建第二套。
3. **拆分**：R-023 實作拆成至少三個 PR——T11 欄位（加成、無外交）、T12 設備（先曝光機，EDA／材料屬階段 D）、T13 外交與計略（先被動事件與 `lobby`／`pr_campaign`，其餘後做）。每個 PR 各自有 `enabled`，預設關閉。
4. **真實名稱**：新增資料一律使用穩定內部 ID，顯示名稱走既有顯示層映射（`ORDER_COMBAT_SYSTEM.md` §8、`HISTORY_MODE_FX.md` §4.2），並在新增當下把新實體登記進 `tools/scan_real_names.py` 的別名表，避免 R-029 上線前才發現漏網。
5. **制裁規則對稱**：玩家與對手 AI 都不得主動發動國家級制裁；`SANCTIONED` 只由有史實依據的事件設定，並在事件資料中保留 `basis`／`basis_url`。
6. **重疊處理**：實作前先寫一頁比對（`talent_raid` vs 既有挖角、`cross_license` vs `tech_licensing`、`reputation` vs `trust`），結論是「重用既有機制」或「明確區分」二選一，不得兩套並存。
7. **數值**：供應量、交期、成熟度良率懲罰、各計略成本一律放 `config.json`／資料檔，標「初始值、待平衡」。

## 驗收條件
- 設備配額分配同 seed 可重現；管制期間買不到；配置與卸下；加成結算；三個開關各自的 disabled 回歸逐位元相同。
- 存檔升版不需要讀舊檔（擁有者 2026-11-23 決定舊存檔不要求相容）；賣廠第一階段（PR-012）與本批誰先升版需明文記錄。
- 平衡：失敗以任何非正常結束計；台積電 50 局 5～15%、其餘 7 家 ±10pp、spam bot 仍失敗；不達標只能調本系統自己的區塊。
- 對手 bot 對設備與計略有決策；無決策的組合不得進 main。
- `python -m chipwar.lint`、pytest、web build 通過；新增真實實體已登記到掃描器別名表；`tools/scan_real_names.py --check` 在「未處理」前後的差異可說明。
- Visual／音樂：390px 無水平捲動、外交狀態不只靠顏色、同季只播一次彙總提示、靜音時資訊完整。

## 未決事項（需擁有者裁示）
1. 實作順序以哪一份為準：我建議 `TECH_HARDWARE_DEPENDENCIES.md`／`PR-006`，三份文件要同步註記。
2. R-023 的優先級（目前 P2）是否維持；在 R-029 法務結論出來前，要不要暫緩 T13 外交與計略（真實公司的 `SANCTIONED`、訴訟、做空報告被動事件）。
3. `PR-011`、`PR-012` 與本批的存檔升版順序。
4. 設備是否永遠只做加成、不設「沒有機台不能量產」的硬門檻（我建議至少在平衡驗證前如此）。

## 受影響的規格檔
`EXECUTIVES_FACTIONS.md`（實作順序表、T12 schema）、`TECH_HARDWARE_DEPENDENCIES.md`（§5 註記）、`ORDER_COMBAT_SYSTEM.md`（§9 註記）、`REQUIREMENTS.md`（R-023「評估報告」欄位）、`tools/scan_real_names.py`（新增實體別名）。
