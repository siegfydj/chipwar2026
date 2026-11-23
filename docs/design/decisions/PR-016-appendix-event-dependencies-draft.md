# PR-016 附錄：事件先後關係清單（草稿，待擁有者確認）

> 狀態：**草稿，待擁有者確認**。擁有者 2026-11-24 同意「由 Claude 從 69 筆事件挑出有因果的組、擁有者確認」這個流程（`PR-016` 第 6 題）；這是第一版清單。確認前不進任何資料檔、不影響遊戲。
> 方法與限制：依 `events.json`（2026-11-24 的 main）的事件 id、標題、觸發時間，加上用關鍵字掃描事件文字找到的明確互相引用；**沒有逐筆讀完 69 筆事件的全文與效果**，所以「A 類」以外的判斷都是依主題推測。需要更準的話，請告訴我哪幾組要逐筆讀全文再提。
> 用途：偏移後「有先後關係」的事件仍要保持順序（`HISTORY_MODE_FX.md` §4.1a）；沒列進清單的事件視為獨立。

## 涵蓋範圍

69 筆事件全部歸類：A 類 16 筆、B 類另 10 筆（與 A 類不重複）、C 類另 6 筆、技術事件 2 筆（`copper_lowk`、`immersion_litho`）、`rand_*` 15 筆、其他固定日期獨立事件 14 筆、其餘 `spec_*` 4 筆、條件觸發 2 筆。

## 判斷標準

- **A 類（建議必須保持先後）**：同一家公司的劇情線、同一個主題的前因後果，或事件文字明確引用另一件事。
- **B 類（建議保持先後，擁有者決定）**：主題相關，但文字沒有明確引用，是我依標題推測。
- **C 類（節點綁定）**：事件與某個製程節點的量產年份對應；偏移時應與該節點共用同一個偏移量（同 delta），而不是各自獨立，否則「事件說 40 奈米良率陣痛」出現在「40 奈米還不能用」之前。
- **視為獨立**：其餘全部。

## A 類：建議必須保持先後

| 組 | 先 → 後 | 依據 |
|---|---|---|
| A1 台積電專屬劇情線 | `tsmc_founded`（開局事件，不偏移）→ `intel_audit` → `first_fab_prod` → `capacity_expansion` | 四筆都只給台積電（`only_company`），內容是公司早期的連續發展 |
| A2 創辦人去留 | `founder_retirement` → `founder_returns` | 只給台積電；「卸任」必須在「重回」之前 |
| A3 網路泡沫 | `dotcom_boom_2000` → `dotcom_bust` | 高峰在前、破裂在後 |
| A4 AI 景氣 | `ai_cowos_boom` → `spec_ai_capex_bust` | 狂潮在前、修正期在後；後者是 2027–2029 窗口內的機率事件 |
| A5 EUV | `euv_consortium` → `euv_mass_production` → `spec_high_na_euv` | `spec_high_na_euv` 的文字引用 EUV；先聯合開發、再量產、再高數值孔徑 |
| A6 7 奈米 | `7nm_race` → `gf_drop_7nm`／`gf_7nm_decision` | 文字掃描：`7nm_race` 提到 EUV，`gf_drop_7nm` 與 `gf_7nm_decision` 都提到 7 奈米；後兩筆互斥（一筆排除、一筆只給 GlobalFoundries），同為 2018 年第 3 季 |

## B 類：建議保持先後，由擁有者決定

| 組 | 先 → 後 | 推測理由 |
|---|---|---|
| B1 | `asian_financial_crisis` → `foundry_price_war_1998` | 金融風暴後的價格戰，標題與時間相符，文字未明確引用 |
| B2 | `pandemic_shortage_2020` → `inventory_correction` | 晶片荒之後的庫存修正 |
| B3 | `chips_act_subsidies` → `japan_germany_fabs` | 補助與擴廠的順序；後者是 2023–2024 窗口內的機率事件 |
| B4 | `umc_foundry_pivot` → `umc_five_in_one` | 兩筆都排除聯電，同一批玩家會看到 |
| B5 | `huawei_export_ban` → `us_tariffs_2025` | 地緣政治線；證據最弱，也可視為獨立 |

## C 類：節點綁定（與製程節點共用偏移）

`tech_nodes.json` 的節點年份：0.25um 1998、65nm 2006、40nm 2008、28nm 2011、7nm 2018、2nm 2025。事件與節點年份並不完全對齊（例如 `65nm_competition` 在 2005 年第 3 季、早於 65nm 節點的 2006 年），所以綁定的意思是**偏移量相同、保持原本的相對差距**，不是把事件挪到節點年份。

| 事件 | 觸發 | 綁定的節點 |
|---|---|---|
| `0.25um_node` | 1998 Q4 | 0.25um（1998） |
| `65nm_competition` | 2005 Q3 | 65nm（2006） |
| `40nm_ramp` | 2009 Q3 | 40nm（2008） |
| `28nm_battle` | 2010 Q3 | 28nm（2011） |
| `finfet_transition` | 2013 Q3 | 約 16nm（2015） |
| `7nm_race` | 2017 Q1 | 7nm（2018） |
| `euv_mass_production` | 2019 Q3 | 約 7nm／5nm（2018／2020） |
| `2nm_mass_production` | 2025 Q4 | 2nm（2025） |

另外 `copper_lowk`（2002 Q4）、`immersion_litho`（2004 Q4）是技術事件，沒有對應節點，視為獨立；若要保持「浸潤式微影早於 65 奈米」的常識順序，可加入 B 類。

## 視為獨立

- 15 筆 `rand_*`：年份區間加機率，沒有先後關係；偏移時整個窗口平移。
- 固定日期但沒有明確前因後果的：`dram_slump`、`tech_transfer`、`taiex_boom_1994`、`umc_sub12_decision`、`921_earthquake`、`sars_outbreak`、`global_financial_crisis`、`tohoku_quake`、`apple_a8_order`、`info_packaging`、`cryptomining_bust`、`arizona_fab_plan`、`drought_crisis`、`taiwan_quake_2024`。
- 窗口內機率事件（其餘的 `spec_*`）：`spec_backside_power`、`spec_china_mature_war`、`spec_taiwan_strait`、`spec_cpo_photonics`。
- 條件觸發：`fab_contamination`、`trust_crisis`（不依年份，不偏移）。

## 碰撞提醒（對應 `PR-016`「碰撞順延」）

- 現行資料唯一同年同季的一組是 2018 Q3 的 `gf_drop_7nm` 與 `gf_7nm_decision`，兩者互斥所以不會碰撞。
- 偏移後，A 類與 C 類的事件鏈要同時滿足「保持順序」與「每季最多一筆」：兩筆落在同一季時，後者順延到下一個空季；順延後仍要在其後繼事件之前，若不行，整串一起順延。

## 請擁有者確認

1. A 類六組是否同意（或哪幾組要刪）。
2. B 類五組要採用哪些；B5 證據最弱，我傾向不採用。
3. C 類「綁定節點、共用偏移」是否同意。
4. 要不要把 `immersion_litho` → `65nm_competition` 加入 B 類。
5. 是否要我針對 B 類與 C 類逐筆讀全文與效果後再提第二版。
