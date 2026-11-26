=== 回報 ===
任務: 2026-11-25-rival-fab-inventory
代理: chatgpt-a
回合: 1
狀態: 部分完成
完成項目:
- 建立 7 家公司的晶圓廠資料集，共 67 筆 fab、site 或 line-group 記錄。
- 建立 12 筆有來源的收購、出售、合資、分拆、回購或關閉事件。
- 建立 8 組公司／年份缺口，供後續判定虛構廠點。
- 每筆記錄保留來源 URL；未知欄位使用 null；foundry_use 不確定者標示 uncertain。
未完成或不確定:
- Samsung、SMIC、Intel 及部分歷史廠區有公開資料只到園區或產線群組層級，單一 fab 的起始年、節點上下限或外部代工用途未完全披露。
- TSMC 2025 Form 20-F 主要提供現行營運廠的商轉年、晶圓尺寸與最先進量產節點，對早期廠的完整節點歷史與關閉年不足。
- Intel 2021 年前屬 IDM 自用晶圓廠；僅將有外部代工證據的廠或明確標 uncertain 的 site-level 記錄納入。
需要審查的地方:
- UMC Fab 8N / HeJian：2013 acquisition 的精確股權結構及 Fab 8N 商轉年份。
- Samsung S1/S2/S4 與 Pyeongtaek lines：line-level foundry-use、volume-production start year 及 fab naming。
- SMIC 北京、深圳及上海 12-inch site：年度報告的名稱映射與群組重疊，避免重複計數。
- GF Fab 8 的 commercial production start / technology range 與 Fab 9 site start year。
- Intel 各地產線哪些確實對外提供代工，以及每一座 fab 的精確 commercial production start year。
來源數: 35 個獨立來源 URL（跨 fabs 與 transfers 去重）。
附檔:
- ai/inbox/2026-11-25-rival-fab-inventory/fabs.json
- ai/inbox/2026-11-25-rival-fab-inventory/report.md
=== 回報結束 ===

# 真實晶圓廠盤點 — 2026-11-26

## 範圍與判讀方式

本次依交接單指定的七家公司與遊戲節點表製作資料集。收錄 150mm、200mm、300mm wafer fabs；6 吋廠僅在 1987–2000 年有營運時納入。封測廠、研發中心及純記憶體／IDM 自用廠不列。Samsung 與 Intel 為 IDM 公司，因此個別廠的 foundry 使用狀態須特別審慎。

節點對應不是技術等價聲明。真實製程名稱以 node_raw 保留；node_range 僅為遊戲內對應，依最接近的既有節點名稱映射。不同年代、不同廠商的相同 nm 標籤，不代表電晶體結構或性能相同。若來源只提供目前最先進節點而未提供歷史起點，node_range.first 保留 null。

資料粒度亦不相同：TSMC 20-F 以 fab 編號列廠；Samsung 多以 foundry line 或 campus 公開；GF 有 site／fab 編號；SMIC 某些年度以 mega-fab／site group 公開。資料集保留來源揭露粒度。標示 cluster、campus 或 grouped site 的紀錄，不應直接當成多座獨立可交易工廠。

## 各家公司摘要

### 台積電（tsmc）

- TSMC 2025 Form 20-F 列出 2026-02-28 時的現行廠點、商轉年、晶圓尺寸及 2025 年底最先進量產節點：Fab 2、3、5、6、8、10、11、12、14、15、16、18、20、21、22、23/JASM。
- 歷史 2002 Form F-3 另列 Fab 1（1987）、Fab 2A（1990）、Fab 2B（1992）、Fab 2C（1994）、Fab 3（1995）、Fab 4（1996）、Fab 5（1997）、Fab 6（2000）、Fab 7（1995）等歷史廠，支持遊戲 1987 開局時已有 Fab 1。
- TSMC 官方公告 Fab 1 於 2002-03-31 除役；1998 年報確認 WaferTech 位於 Camas、Washington，8 吋量產於 1998 年 6 月開始，故一併列入。WaferTech 是 TSMC 與美國夥伴成立的 JV foundry。
- 名稱核對注意：2025 Form 20-F 的 current-fab table 使用「Fab 2」這個 1990 年 6 吋廠標籤，而 2002 Form F-3 歷史表使用 Fab 2A／2B／2C。兩者對應關係尚未釐清；本資料不另建立一筆重複 Fab 2，也不應把這三個舊標籤無條件加總成三座獨立現行資產。
- 2025 Form 20-F 的製程欄是「目前最先進量產節點」，不是該座廠從開廠至今的完整 node range。因此，現行 fab 的 node_range.first 多保留 null，避免用公司整體製程歷史回推單一廠的完整範圍。
- 缺口主要是除 Fab 1 外，其他舊廠各自的關閉年與節點升級沿革；現行廠清單不涵蓋所有歷史已退場的廠。

### 聯電（umc）

- UMC 官方 fab 資訊與 2012 Form 20-F 可確認 Fab 6A、8A、8C、8D、8E、8F、8S、12A、12i 等廠點與量產年份；官網目前列出 12X（廈門）、8N（蘇州 HeJian）、12M（日本 USJC）等。
- Fab 8S 來自 UMC 於 2004 年以換股方式收購 SiS Microelectronics；HeJian 在 2013 年被 UMC 收購，2014 年披露持股 86.88%，不能描述成全資；USJC/MIFS 於 2019 年由 UMC 取得剩餘 84.1% 股權，成為全資子公司。
- Fab 12X 的 UMC milestone 記錄 2016 年 11 月進入量產。部分 8 吋廠的 node range 與 8N 的 commercial-production year，在本次來源中未完整確認，已留 null 或註明需核對。

### 特許半導體（chartered）

- 可確認代表性廠點：Fab 1（6 吋，1987 起；2004 年 3 月完成退場）、Fab 2（新加坡 Woodlands，8 吋，第一片 wafer 於 1995-06）、Fab 3（8 吋，2004 年 SEC 文件確認營運）、Fab 5/SMP、Fab 6/CSP、Fab 3E（原 Hitachi 8 吋廠，2008 年由 Chartered 收購）、Fab 7（首座 300mm，pilot late 2004、commercial shipments 2005-06）。
- Fab 5、Fab 6 以 joint venture 方式營運；不可將 Chartered 的營運或持股直接解讀成全資所有。
- 轉手事件：Hitachi Semiconductor Singapore Fab 3E → Chartered（2008）；Chartered Singapore manufacturing operation → GlobalFoundries（2010）；Fab 3E 後由 GF → VIS（2019-12-31）。
- Chartered 在 2010 年併入 GF 後不再是獨立 foundry 公司；若遊戲仍保留 Chartered 公司，應由遊戲設計處理公司退場，不應把 2010 年後 GF 廠房仍當作 Chartered 資產。

### 三星晶圓代工（samsung）

- Samsung 官方 2020 foundry line matrix 可確認 6-Line、S1、S2、S3、S4、V1 等線別與 wafer size：6-Line 是 8 吋，S1/S2/S3/S4/V1 為 12 吋。
- S3 在 2017-11 開始 10LPP 量產；V1 在 2020 年官方公告時已投入運作，生產 7nm/6nm EUV，並規劃延伸至 3nm。
- 這些是 foundry line，而不一定一對一對應獨立建築或獨立 fab number。官方沒有清楚提供每條線原始商轉年時，資料集的 opened 設 null。
- Pyeongtaek 只在官方網路資料中確認 campus；沒有證據分辨哪些線是外部客戶 foundry、哪些是 Samsung IDM/memory 自用，因此 foundry_use 標 uncertain。
- 缺口：1987–2004 年不得把 Samsung memory / IDM fab 當成 foundry。Foundry business 於 2005 年開始；其他線別的原始量產年仍需進一步逐條確認。

### 格芯（globalfoundries）

- 官方資料可確認 Dresden Fab 1、Singapore Fab 2/3/5 的 200mm cluster、Singapore Fab 7/7G 的 300mm cluster、Tampines Fab 3E、Malta Fab 8、Essex Junction Fab 9、East Fishkill Fab 10。
- GF 於 2009 年成立；Dresden 生產 cleanroom 在 1999 年啟用，但 1999 不能寫成 GF 所有權起始年。GF 於 2010 年收購 Chartered Singapore manufacturing operation；2015 年完成 IBM Microelectronics 收購，納入 Fab 9 與 Fab 10。
- 轉手事件：GF Fab 3E → VIS（2019-12-31）；GF Fab 10 → ON Semiconductor（2019 年簽約，2022 年底取得 full operational control）。這些屬資產／營運控制轉移，不代表廠房實體關閉。
- 缺口：GF 2009 年才成立；遊戲 1987–2008 年需要明確分辨 AMD/IBM 前身廠與 GlobalFoundries 公司出場時間。

### 中芯（smic）

- SMIC 2009／2011／2015 Form 20-F 能確認上海 8 吋 Fab 1/2、上海 12 吋廠、北京 12 吋 mega-fab、天津 8 吋 Fab 7，以及深圳 8 吋與 12 吋製造 site。
- Fab 1：2002-01 開始商業生產；Fab 2：2003-01；天津 Fab 7：2004-05；北京 12 吋 mega-fab：2005-03；上海 12 吋廠：2011-07。
- 部分年報中的 Fab 3B-A/3B-C 可能是 interconnect / process line，而不是獨立 front-end wafer fab。資料集沒有把這些列成確定的可交易廠。
- 缺口：SMIC 於 2000 年成立，1987–1999 沒有 SMIC-owned production fabs；深圳及後續北京／上海 12 吋擴建有些來源以 site group 表示，fab ID 與產能重疊需進一步核對。

### 英特爾晶圓代工（intel_foundry）

- Intel 官方列出主要 production fab site 位於 Oregon、Arizona、Ireland、Israel；2025 Form 10-K 提到 Arizona 與 Oregon 的 Intel 18A ramp。這些資料確認 Intel 有製造廠，但不代表每座 fab 都向第三方提供 foundry services。
- 本次列出 Fab 12（Chandler，200mm 轉 300mm，2005 年恢復量產，65nm）及 Fab 34（Leixlip，Intel 4 HVM 於 2023-09 開始）。對其他 site 只列群組並標 uncertain，避免把純 IDM 自用廠直接納入對外代工。
- Fab 34 股權事件：2024 年 Apollo 取得相關 JV 49% 權益；Intel 於 2026-04-08 回購該 49% 並恢復 100% 所有權。這是股權交易，不是把 Fab 34 實體廠房賣給 Apollo。
- 缺口：Intel Foundry Services 於 2021 年開始；2021 年以前的 IDM fabs 不能自動當成外部 customer foundry。2026–2030 未來廠與節點仍需以情境或規劃資料表示，不應標成已量產。

## 可作出清清單的真實轉手／關閉事件

| 公司／廠點 | 年份 | 事件 | 對方／承接者 | 說明 |
|---|---:|---|---|---|
| Chartered Fab 1 | 2004 | 關閉／退場 | Fab 2 內部承接產能 | 150mm Fab 1 phase-out 於 2004-03 完成 |
| Chartered Fab 3E | 2008 | 收購 | Chartered Semiconductor | 原 Hitachi Semiconductor Singapore 8-inch fab |
| Chartered Singapore manufacturing fabs | 2010 | 公司／資產收購 | GlobalFoundries | GF 收購 Chartered Singapore manufacturing operation |
| GF Fab 3E | 2019 | 出售 | Vanguard International Semiconductor | 200mm Tampines fab；2019-12-31 ownership transfer |
| IBM Fab 9 / Fab 10 | 2015 | 收購 | GlobalFoundries | Essex Junction 200mm、East Fishkill 300mm |
| GF Fab 10 | 2022 | 出售／營運控制轉移 | ON Semiconductor | 2019 簽約，2022 年底轉移 full operational control |
| UMC Fab 8S | 2004 | 收購／換股 | UMC | SiS Microelectronics 收購後改名 Fab 8S |
| UMC Fab 8N / HeJian | 2013 | 股權收購 | UMC group | 2014 年披露持股 86.88%，非全資 |
| UMC Fab 12M / MIFS | 2019 | 收購剩餘股權 | UMC / USJC | 取得剩餘 84.1%，成為全資 subsidiary |
| Intel Fab 34 | 2024 | JV 股權出售 | Apollo-managed JV 49% | 非廠房實物轉手 |
| Intel Fab 34 | 2026 | 回購 JV 股權 | Intel 100% | Intel 於 2026-04-08 回購 Apollo 49% |

## 需要虛構廠點或補充研究的缺口

fabs.json 的 gaps 區塊逐公司列出需要虛構或補查的年份。最重要的缺口如下：

| 公司 | 年份缺口 | 處理建議 |
|---|---|---|
| TSMC | 1987–1988 的早期 fab 清單尚不完整；之後老廠關閉年資料不足 | 先保留 Fab 1 等已知廠；缺乏來源的退場事件不要虛構成史實 |
| UMC | 1987–1988 未找到可確認 fab 清單 | 如遊戲需要這兩年有 UMC 廠，待補原始檔案後再決定是否虛構 |
| Chartered | 公司 1987 年成立，2004 Fab 1 退場、2010 併入 GF | 2010 後若仍要讓 Chartered 存在，應視為遊戲抽象延續或虛構，而非史實廠權 |
| Samsung | 1987–2004 年的 foundry-only 廠點未確認 | 不把 memory/IDM 自用廠當成 foundry；從 2005 foundry business 起算 |
| GlobalFoundries | 1987–2008 公司尚未成立 | AMD／IBM 前身廠不能直接標成 GF 當年所有 |
| SMIC | 1987–1999 公司尚未成立 | 無 SMIC-owned fabs；若遊戲需要對手提前登場，應用虛構廠／公司設定 |
| Intel Foundry | 1987–2020 Foundry Services 尚未成立 | IDM fabs 不自動視為對外 foundry；須有第三方代工證據 |
| Intel Foundry | 2026–2030 未來建廠與節點 | 僅列為規劃／情境，不當作已 HVM 廠 |

## 查不到或來源需進一步交叉核對的事項

- TSMC：2025 Form 20-F current-fab table 提供商轉年與最先進量產 node，不等於完整製程範圍；Fab 2 與歷史 Fab 2A/2B/2C 的標籤對應仍待核對，其他舊廠的逐年關閉狀態亦需翻歷年 20-F。
- UMC：HeJian/Fab 8N 的 commercial-production start year、各 8 吋廠的當前 node span 尚未全部從原始表格確認。USJC 的收購完成日與股權變動較明確，但廠房原始量產年仍 null。
- Chartered：Fab 3 在 2004 年確定營運，但原始商轉年未從本次官方申報中抽出；Fab 5/6 的 JV ownership share 不應推定。
- Samsung：官方 line matrix 提供 wafer size 與 process ranges，但不提供每一條線最初量產年份。Pyeongtaek 只確認 campus，不能確定各線外部 foundry-use。
- GlobalFoundries：Fab 2/3/5 與 Fab 7/7G 使用 grouped site record；需要核對是否能拆成獨立可出售 fab。Fab 8/9 的最初 foundry commercial production year 尚需從 GF 歷年 SEC／年報查證。
- SMIC：深圳 8 吋與 12 吋 site、北京 12 吋多期擴建、上海 12 吋 fab 的 line ID 映射仍有不確定性；不要將同一 mega-fab site 的不同年報稱呼重複計數。
- Intel：Fab 12、Fab 34 的資料較具體；Oregon/Arizona 的 grouped rows 僅代表已披露 production site，且 foundry_use 為 uncertain。Intel 2021 年前廠房的第三方代工服務範圍需要逐廠查明。

## 後續核對建議

1. Claude 先核對每筆 record 是否為一座獨立 front-end fab，而不是 campus、JV 或製程線。
2. 再以遊戲出清清單的可交易單位要求，將群組記錄拆分或排除，並處理重複的 Beijing/Shanghai mega-fab rows。
3. 對 opened:null、closed:null、node_range.first:null 的廠，只在取得一手來源後補值。
4. 所有 real company display names 依 R-029 使用顯示層映射；本研究不修改遊戲資料，也不提供廠房買賣價格。
