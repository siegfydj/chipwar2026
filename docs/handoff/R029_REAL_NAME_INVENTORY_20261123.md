# R-029 真實公司與人名盤點

> 由 `tools/scan_real_names.py` 產生；產生時的 HEAD 是 `8038c62`，掃描對象是工作樹中 git 追蹤或已暫存的 225 個文字檔。可重跑：`python tools/scan_real_names.py --md … --csv … --json …`。
> **這是盤點，不是處理方案，也不是法律意見。** 處理方式（改名、架空化、取得授權、保留）尚未決定，由擁有者決定。
> 「真實／架空」是 Claude 的判斷（只有 companies.json 的 `real` 與 executives.json 的旗標是資料本身的標記），請擁有者確認。

## 1. 摘要

「隨遊戲發布」指 `tools/build_web.py` 輸出的內容：`chipwar/`（程式與資料）、`web/`。測試、工具、文件不進建置輸出，但仍在 repo 裡（若 repo 日後公開，這些也會公開）。

| 類別 | 名單數（有命中） | 隨遊戲發布命中 | 不發布命中 |
|---|---|---|---|
| 真實公司 | 56（55） | 1455 | 1825 |
| 真實人名 | 34（31） | 106 | 122 |
| 商標／型號（類別彙總） | 3（3） | 114 | 206 |
| 機構 | 1（1） | 6 | 7 |
| 第三方資料來源（類別彙總） | 1（1） | 138 | 61 |
| AI 工具名（開發註記） | 1（1） | 8 | 302 |

命中數是字串比對次數，同時包含顯示文字與識別碼（例如公司 id `tsmc`），不等於玩家看到幾次。

## 2. 公司

| 名稱 | 在遊戲資料中的角色 | 發布：資料／程式／網頁 | 不發布：測試／工具／文件 | 檔案數 |
|---|---|---|---|---|
| 台積電 TSMC | 可選公司、競爭者、訂單戰鬥 | 464／25／4 | 62／35／369 | 94 |
| 聯電 UMC | 企業名錄、可選公司、競爭者、訂單戰鬥 | 54／2／3 | 56／9／117 | 70 |
| 格羅方德 GlobalFoundries | 企業名錄、可選公司、競爭者、訂單戰鬥 | 65／5／4 | 16／6／131 | 55 |
| 三星 Samsung（含晶圓代工） | 企業名錄、可選公司、競爭者、訂單戰鬥 | 84／2／3 | 17／6／109 | 57 |
| 英特爾 Intel（含晶圓代工） | 企業名錄、可選公司、客戶、採購委員會、競爭者、訂單戰鬥 | 72／2／4 | 12／5／114 | 70 |
| 艾司摩爾 ASML | 供應商、微影供應商 | 164／3／0 | 4／0／38 | 20 |
| 輝達 NVIDIA | 企業名錄、客戶、採購委員會、訂單戰鬥 | 27／1／0 | 3／0／99 | 25 |
| 中芯國際 SMIC | 企業名錄、可選公司、競爭者、訂單戰鬥 | 30／2／3 | 16／4／67 | 50 |
| 尼康 Nikon | 供應商、微影供應商 | 95／3／0 | 3／0／20 | 16 |
| 特許半導體 Chartered | 企業名錄、可選公司、競爭者 | 29／2／4 | 3／4／54 | 41 |
| 佳能 Canon | 供應商、微影供應商 | 73／3／0 | 3／0／15 | 14 |
| 超微 AMD | 企業名錄、客戶、採購委員會、訂單戰鬥 | 34／1／0 | 0／0／56 | 20 |
| 高通 Qualcomm | 企業名錄、客戶、採購委員會、訂單戰鬥 | 18／1／0 | 5／0／49 | 19 |
| 蘋果 Apple | 企業名錄、客戶、採購委員會、訂單戰鬥 | 17／2／0 | 8／0／39 | 25 |
| 谷歌 Google | 企業名錄、客戶、採購委員會 | 7／1／0 | 0／3／23 | 22 |
| 賽靈思 Xilinx | 企業名錄、客戶、採購委員會、訂單戰鬥 | 10／0／0 | 0／0／20 | 10 |
| 華為 Huawei | 訂單戰鬥 | 5／1／0 | 0／0／20 | 12 |
| IBM | 訂單戰鬥 | 4／0／0 | 0／0／16 | 10 |
| 亞馬遜 Amazon AWS | 企業名錄、客戶、採購委員會 | 10／0／0 | 0／0／9 | 7 |
| 德州儀器 Texas Instruments | 客戶、採購委員會 | 7／0／0 | 7／0／1 | 7 |
| 博通 Broadcom | 企業名錄、客戶、採購委員會 | 6／0／0 | 0／0／9 | 8 |
| 聯發科 MediaTek | 企業名錄、客戶、採購委員會 | 6／0／0 | 1／0／8 | 9 |
| 阿爾特拉 Altera | 企業名錄、客戶、採購委員會 | 5／0／0 | 0／0／9 | 7 |
| 冶天科技 ATI | 企業名錄、客戶 | 4／0／0 | 0／0／10 | 7 |
| 邁威爾 Marvell | 企業名錄、客戶、採購委員會 | 6／0／0 | 0／0／8 | 8 |
| 拉比達斯 Rapidus | 企業名錄 | 3／0／0 | 0／0／11 | 6 |
| 世界先進 Vanguard (VIS) | 企業名錄 | 3／0／0 | 0／0／10 | 7 |
| 力積電 PSMC | 企業名錄 | 3／0／0 | 0／0／10 | 7 |
| 應用材料 Applied Materials | 供應商 | 5／0／0 | 0／0／8 | 6 |
| 晶合集成 Nexchip | 企業名錄 | 3／0／0 | 0／0／9 | 4 |
| 瑞昱 Realtek | 企業名錄 | 3／0／0 | 0／0／8 | 5 |
| 華虹 Hua Hong | 企業名錄 | 2／0／0 | 0／0／9 | 7 |
| 思睿邏輯 Cirrus Logic | 企業名錄 | 2／0／0 | 0／0／8 | 5 |
| 比特大陸 Bitmain | 企業名錄 | 3／0／0 | 0／0／7 | 4 |
| 飛利浦／恩智浦 Philips/NXP | 客戶、採購委員會 | 5／0／0 | 0／0／4 | 5 |
| DB HiTek | 企業名錄 | 2／0／0 | 0／0／7 | 4 |
| 摩托羅拉／飛思卡爾 Motorola/Freescale | 客戶、採購委員會 | 4／0／0 | 0／0／2 | 3 |
| 高塔半導體 Tower Semiconductor | 企業名錄 | 2／0／0 | 0／0／4 | 3 |
| 科林研發 Lam Research | 供應商 | 2／0／0 | 0／0／4 | 3 |
| 東京威力科創 Tokyo Electron | 供應商 | 2／0／0 | 0／0／4 | 4 |
| 新思科技 Synopsys | 供應商 | 4／0／0 | 0／0／2 | 3 |
| 科磊 KLA | 供應商 | 3／0／0 | 0／0／2 | 3 |
| 信越化學 Shin-Etsu | 供應商 | 3／0／0 | 0／0／2 | 3 |
| 勝高 SUMCO | 供應商 | 3／0／0 | 0／0／2 | 3 |
| 環球晶 GlobalWafers | 供應商 | 3／0／0 | 0／0／2 | 3 |
| JSR | 供應商 | 2／0／0 | 0／0／2 | 3 |
| 益華電腦 Cadence | 供應商 | 2／0／0 | 0／0／2 | 3 |
| 安謀 Arm | 供應商 | 2／0／0 | 0／0／2 | 3 |
| Lattice | 客戶、採購委員會 | 2／0／0 | 0／0／1 | 3 |
| Trident | 客戶、採購委員會 | 2／0／0 | 0／0／1 | 3 |
| 海思 HiSilicon | 客戶 | 1／0／0 | 0／0／2 | 2 |
| 惠普 HP | （不在名單檔，只出現在敘述文字） | 3／0／0 | 0／0／0 | 1 |
| S3 Graphics | 客戶、採購委員會 | 2／0／0 | 0／0／0 | 2 |
| 威盛 VIA | 客戶 | 1／0／0 | 0／0／1 | 2 |
| 矽統 SiS | 客戶 | 1／0／0 | 0／0／1 | 2 |
| 鴻海 Foxconn | （無命中） | 0／0／0 | 0／0／0 | 0 |

已有的架空範本：`companies.json` 的 `startup`（Apex Foundry／新創晶圓廠，`real: false`）。`real` 旗標目前只是資料標記，程式沒有讀它；公司層級沒有類似高管的隱藏開關。

## 3. 人物

`executives.json` 共 77 位：史實全名 **23** 位、遮字的真人致敬 **5** 位、架空 **49** 位（其中 `special` 的原創角色 1 位）。

- 架空的 49 位名字是否碰巧與真人相同，**沒有**查證。
- 現有開關：`config.json` 的 `executives.special_characters=false` 會把所有 `special` 角色（史實 23＋遮字 5＋原創 1）從名單拿掉；`people_mode=fictional` 只改變起始公司與職位，**名字不變**。高管系統本身預設關閉，網頁沒有開啟介面。
- 開關只影響遊戲名單；`web/art/` 的 23 張肖像、manifest 與 `preview.html` 圖庫不受影響，照常隨建置輸出。
- 遮字致敬名的還原形式（Musk、Tim Cook、Masayoshi Son 等）在資料與網頁中沒有出現；Jensen Huang、Lisa Su 只出現在文件。

| 編號 | 名稱 | 狀態 | 所屬公司 | 發布：資料／程式／網頁 | 不發布：測試／工具／文件 |
|---|---|---|---|---|---|
| exec_050 | 伊隆·馬〇克 / E**n M**k | real（遮字致敬） | any | 2／0／0 | 0／0／2 |
| exec_051 | 黃〇勳 / J****n H***g | real（遮字致敬） | any | 2／0／0 | 0／0／3 |
| exec_052 | 蘇〇姿 / L**a S* | real（遮字致敬） | any | 2／0／0 | 0／0／2 |
| exec_053 | 提姆·庫〇 / T*m C**k | real（遮字致敬） | any | 2／0／0 | 0／0／2 |
| exec_054 | 孫〇義 / M*********i S*n | real（遮字致敬） | any | 2／0／0 | 0／0／2 |
| exec_055 | 張忠謀 / Morris Chang | real（史實全名） | tsmc | 3／0／2 | 1／0／6 |
| exec_056 | 曾繁城 / F.C. Tseng | real（史實全名） | tsmc | 2／0／2 | 0／0／1 |
| exec_057 | 曹興誠 / Robert H. C. Tsao | real（史實全名） | umc | 2／0／2 | 0／0／4 |
| exec_058 | 尹鍾龍 / Jong-yong Yun | real（史實全名） | samsung | 2／0／2 | 0／0／1 |
| exec_059 | 權五鉉 / Oh-Hyun Kwon | real（史實全名） | samsung | 2／0／2 | 0／0／1 |
| exec_060 | 李潤雨 / Yoon-Woo Lee | real（史實全名） | samsung | 2／0／2 | 0／0／1 |
| exec_061 | Doug Grose / Doug Grose | real（史實全名） | globalfoundries | 2／0／2 | 0／0／5 |
| exec_062 | 張汝京 / Richard Chang | real（史實全名） | smic | 2／0／2 | 0／0／4 |
| exec_063 | Pat Gelsinger / Pat Gelsinger | real（史實全名） | intel_foundry | 2／0／2 | 0／0／1 |
| exec_064 | Randhir Thakur / Randhir Thakur | real（史實全名） | intel_foundry | 2／0／2 | 0／0／1 |
| exec_065 | 蔣尚義 / Chiang Shang-yi | real（史實全名） | tsmc | 2／0／2 | 0／0／1 |
| exec_067 | 劉英達 / I. D. Liu | real（史實全名） | umc | 2／0／2 | 0／0／15 |
| exec_068 | 宣明智 / John Hsuan | real（史實全名） | umc | 2／0／2 | 0／0／12 |
| exec_069 | 何晶 / Ho Ching | real（史實全名） | chartered | 2／0／2 | 0／0／2 |
| exec_070 | Barry Waite / Barry Waite | real（史實全名） | chartered | 2／0／2 | 0／0／2 |
| exec_071 | John Martin / John Martin | real（史實全名） | chartered | 2／0／2 | 0／0／9 |
| exec_072 | 謝松輝 / Chia Song Hwee | real（史實全名） | chartered | 2／0／2 | 0／0／2 |
| exec_073 | Hector Ruiz / Hector Ruiz | real（史實全名） | globalfoundries | 2／0／2 | 0／0／2 |
| exec_074 | Jim Doran / Jim Doran | real（史實全名） | globalfoundries | 2／0／2 | 0／0／2 |
| exec_075 | Bruce McDougall / Bruce McDougall | real（史實全名） | globalfoundries | 2／0／2 | 0／0／2 |
| exec_076 | 王寧國 / David N. K. Wang | real（史實全名） | smic | 2／0／2 | 0／0／3 |
| exec_077 | 梁孟松 / Liang Mong-song | real（史實全名） | smic | 2／0／2 | 0／0／4 |
| exec_078 | Keyvan Esfarjani / Keyvan Esfarjani | real（史實全名） | intel_foundry | 2／0／2 | 0／0／2 |
| p_cook | （遮字致敬）原名還原形式 — Tim Cook | real（Claude 判斷） |  | 0／0／0 | 0／0／0 |
| p_gou | 郭台銘 Terry Gou（#92 文件提及，未入歷史 23） | real（Claude 判斷） |  | 0／0／3 | 2／0／15 |
| p_jensen | （遮字致敬）原名還原形式 — Jensen Huang | real（Claude 判斷） |  | 0／0／0 | 0／0／9 |
| p_lisasu | （遮字致敬）原名還原形式 — Lisa Su | real（Claude 判斷） |  | 0／0／0 | 0／0／1 |
| p_musk | （遮字致敬）原名還原形式 — Musk | real（Claude 判斷） |  | 0／0／0 | 0／0／0 |
| p_son | （遮字致敬）原名還原形式 — Masayoshi Son | real（Claude 判斷） |  | 0／0／0 | 0／0／0 |

肖像：`web/art/portraits/` 有 23 張 WebP，對應史實 23 位（以 `exec_` 編號命名，檔名不含人名）。人名在 `web/` 只出現於 `web/art/chibi_character_manifest.json`；`preview.html` 圖庫執行時才從 manifest 讀取。

manifest 的 `extra_approved_unmapped_portraits` 另有 1 筆不在 23 位內的真人：郭台銘 Terry Gou（`portrait_status`＝`owner_approved_unmapped_asset_not_uploaded`）；`preview.html` 的提示文字也直接寫出其中的人名。這是 #92 合併後已在 main 的內容。

## 4. 商標／型號、第三方資料來源、AI 工具

- **工研院 ITRI**：發布 6／不發布 7（8 個檔）
- **ASML／Nikon 機台型號（NXE、EXE、NSR-S、PAS、TWINSCAN）**：發布 49／不發布 26（9 個檔）
- **晶片／產品品牌（Snapdragon、Zen、A8、A9、H100、RIVA…）**：發布 30／不發布 96（13 個檔）
- **先進封裝品牌（CoWoS、InFO、GigaFab）**：發布 35／不發布 84（35 個檔）
- **引用的第三方資料來源（YCharts、EDN、Gartner…）**：發布 138／不發布 61（11 個檔）
- **開發過程提到的 AI 工具（Perplexity、Gemini、ChatGPT）**：發布 8／不發布 302（69 個檔）

資料檔內附的第三方來源連結（隨遊戲發布）：executives.json 61、fab_history.json 17、litho.json 18、market_history.json 34、order_battles.json 15、tech_hardware.json 12。

## 5. 命中最多的檔案（公司、人名、商標型號合計）

| 檔案 | 命中 | 隨遊戲發布 |
|---|---|---|
| `docs/handoff/incoming/perplexity_t3_order_battles_audit.md` | 503 | 否 |
| `chipwar/data/litho.json` | 333 | 是 |
| `chipwar/data/executives.json` | 243 | 是 |
| `chipwar/data/market_history.json` | 189 | 是 |
| `chipwar/data/fab_history.json` | 181 | 是 |
| `chipwar/data/order_battles.json` | 162 | 是 |
| `chipwar/data/directory.json` | 128 | 是 |
| `docs/handoff/incoming/directory_draft.json` | 128 | 否 |
| `docs/handoff/incoming/gemini_t2_customers_curated.json` | 82 | 否 |
| `docs/DESIGN.md` | 74 | 否 |
| `docs/handoff/CHIBI_IDENTITY_MANIFEST_20261122.md` | 72 | 否 |
| `web/art/chibi_character_manifest.json` | 71 | 是 |
| `chipwar/data/suppliers.json` | 63 | 是 |
| `docs/handoff/incoming/gemini_t2_customers_notes.md` | 60 | 否 |
| `docs/handoff/T5_LEADING_NODE_SHARE_REVIEW.md` | 57 | 否 |
| `chipwar/data/tech_hardware.json` | 51 | 是 |
| `chipwar/data/companies.json` | 43 | 是 |
| `docs/handoff/EXECUTIVES_HISTORY_VERIFICATION_20261122.md` | 43 | 否 |
| `docs/handoff/incoming/gemini_t2_rivals_curated.json` | 41 | 否 |
| `tests/test_executives.py` | 41 | 否 |
| `docs/handoff/GEMINI_followups_round6_8.md` | 39 | 否 |
| `docs/handoff/HANDOFF_WHILE_CLAUDE_AWAY.md` | 39 | 否 |
| `docs/MORNING_REPORT_2026-11-05.md` | 38 | 否 |
| `tests/test_traits.py` | 38 | 否 |
| `chipwar/data/events.json` | 35 | 是 |

有命中的檔案 142 個，其中隨遊戲發布 30 個。

## 6. 結構性依賴（處理方式會牽動的地方）

真實公司 id（`tsmc`、`umc`…）同時是程式與測試的鍵值。命中最多的程式與測試檔：

- `tests/test_executives.py`：40
- `tests/test_traits.py`：38
- `tests/test_negotiation.py`：21
- `tests/test_competitors.py`：19
- `tests/test_t5_data_lint.py`：17
- `chipwar/t5_data_lint.py`：16
- `tests/test_techtree.py`：14
- `chipwar/webapi.py`：11
- `chipwar/cli.py`：10
- `tests/test_webapi.py`：10

存檔也記公司 id（`save.py` 寫入 `company`，讀不到時預設 `tsmc`），所以改 id 需要同時考慮舊存檔相容。

## 7. 敏感內容候選（關鍵字比對，不是法律判斷）

條件：同一句同時含「已登錄的真實公司／人名」與敏感關鍵字（訴訟、侵權、出口管制、挖角、壟斷、lawsuit…），只掃隨遊戲發布的 `chipwar/data/`。多數事件文字已用泛稱（例如 `rand_patent_lawsuit` 寫「外國競爭同業」、`huawei_export_ban` 寫「特定大客戶」），但 `huawei_export_ban` 的事件 id 仍含真實名稱。

- `chipwar/data/order_battles.json` `[huawei_tsmc_export_control_2020].what_happened_zh`（tsmc、huawei；出口管制、管制）：台積電年報記載因美國出口管制擴大，自 2020 年 9 月 15 日起停止向華為出貨。
- `chipwar/data/suppliers.json` `[asml].as_supplier.milestones[2]`（tsmc、asml；壟斷）：2019年台積電量產採 EUV 技術之 7nm EUV 製程，確立 ASML 絕對壟斷地位

## 8. 盤點限制

- 只計入別名表與資料檔衍生的名稱；不在表內的真實名稱不會被數到（已用英文專有名詞頻率掃描補過一輪，但中文人名沒有做自動探索）。
- 文件裡的研究筆記（`docs/handoff/incoming/` 等）另外提到的真人沒有逐一列出。
- 字串比對有少量誤判可能（例如大寫 `Cadence`、縮寫 `GF`）。
- 夾在英數字之間的名稱不會被數到，例如網址路徑 `…/asml99-1.htm`、`nikonprecision.com`；資料檔內的來源連結另在第 4 節按檔案統計。
- 沒有檢查圖片內容、字型、音訊、程式註解之外的外部資源；肖像是否像真人屬於擁有者與法務的判斷。
- 沒有判斷任何內容是否違法，也沒有判斷哪些名稱需要處理。

## 9. 擁有者決策欄

同名 CSV 檔有 `owner_decision`、`notes` 兩欄（空白），每個名單項一列。建議填：改名／架空化／取得授權／保留／待法務。
