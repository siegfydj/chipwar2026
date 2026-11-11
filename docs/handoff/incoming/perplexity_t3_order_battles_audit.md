# Chipwar2026 獨立歷史查證報告：T3 訂單戰役（order_battles.json）

**查證範圍**：`feature/t3-card-negotiation-data` 分支之 `chipwar/data/order_battles.json`，共 15 案例
**查證日期**：2026-11-11
**查證方法**：逐項讀取每個案例的 basis URL 全文，核對其是否支持宣稱；再以公司官方新聞稿、SEC 申報文件、年報、CEO 公開談話與拆解分析（TechInsights）交叉驗證
**限制**：未修改 GitHub 倉庫；未虛構任何引用

---

## 一、執行摘要

| 項目 | 數量 | 案例編號 |
|---|---|---|
| 查證案例總數 | 15 | 全部 |
| **PASS** | 10 | xilinx_umc_1998、amd_gf_7nm_exit_2018、ibm_gf_2014、apple_a8、apple_a9、rtx30_samsung、huawei_tsmc、meteor_lake、blackwell_cowos_2024*、blackwell_capacity_2025 |
| **PASS WITH CORRECTION** | 5 | nvidia_tsmc_riva128zx（contenders 欄位）、amd_gf_wafer_supply_2016（winner 欄位）、qualcomm_8gen1（basis 錯置）、qualcomm_8plus_gen1（basis 錯置）、nvidia_hopper_cowos（basis 僅部分支持） |
| **FAIL** | 0 | — |
| **證據不足** | 0 | — |
| **建議調降信心** | 0 | 無需調降；反而有 2 案（qualcomm_8gen1、nvidia_hopper）在修正來源後可**升級**信心 |

*blackwell_cowos_2024 的事實敘述正確，但 contenders 欄位列出的 samsung 與 intel_foundry 缺乏證據支持，列入修正建議（見 #14）。

**整體結論**：15 個案例的核心史實（客戶、代工廠、產品、結果）**全部屬實**，無虛構事件；主要問題集中在 5 處——3 個欄位層面的錯誤（contenders／winner 與史實不合）、2 個案例的 basis URL 與宣稱不符（Qualcomm 兩案引用台積電年報，但該年報完全未提及 Qualcomm）。所有 basis URL 均可連線且無死鏈。

---

## 二、總表

| Case ID | Verdict | 已確認事實 | 錯誤／無證據支持之處 | 建議修正 | Confidence | 關鍵來源 |
|---|---|---|---|---|---|---|
| xilinx_umc_fpga_1998 | PASS | UMC 以 Xilinx FPGA 原型開發 0.18μm 製程（1998-11-30 報導） | 無 | 無 | high（維持） | EE Times |
| nvidia_tsmc_riva128zx_1998 | PASS WITH CORRECTION | 1998-02-23 NVIDIA 宣布與台積電多年策略合作，自 RIVA 128ZX 起代工全部未來產品 | contenders 列 "chartered"：1998 年無證據，當時既有夥伴是 SGS-THOMSON | contenders 改為 `["tsmc","sgs_thomson"]` 或僅 `["tsmc"]` | high（維持） | Tom's Hardware |
| amd_gf_wafer_supply_2016 | PASS WITH CORRECTION | 2016-08-31 五年修訂（2016–2020），AMD 取得 14nm／7nm 部分產品外包彈性，付 GF 1 億美元 | winner: "split" 誇大——2016 年僅取得「彈性」，實際 7nm 大規模移轉台積電始於 2019 年 Zen 2 | what_happened 加註「實際 7nm 量產移轉自 2019 年」；winner 可改 `globalfoundries` 或保留 split 並加說明 | high（維持） | AMD 官方新聞稿 |
| ibm_gf_microelectronics_2014 | PASS | 2014-10-20 宣布出售；GF 成為 IBM 22/14/10nm 伺服器處理器**10 年獨家**供應商；IBM 付 GF 15 億美元 | 無 | 無（可補充：交易 2015-07-01 完成） | high（維持） | GF 官方新聞稿 |
| amd_gf_7nm_exit_2018 | PASS | GF 於 2018-08-27 宣布無限期暫停 7nm FinFET；AMD 10-Q 明言 7nm 產品組合聚焦台積電 | 無 | 無 | high（維持） | AMD 10-Q（SEC 申報） |
| apple_a8_tsmc_2014 | PASS | 產業報導稱台積電為 iPhone 6 A8 唯一代工（自 2014 年起） | 無（已正確歸因於「產業報導」） | 無 | med（維持） | EE Times 2015-09-17 |
| apple_a9_dual_source_2015 | PASS | A9 雙來源（台積電＋三星）；分配比例確為分析師估計 | 無 | 無 | med（維持） | EE Times 2015-09-17 |
| nvidia_rtx30_samsung_2020 | PASS | RTX 30 系列採用「Samsung 8N 客製製程」（2020-09-01 官方新聞稿原文） | 無 | 無 | high（維持） | NVIDIA 官方新聞稿 |
| huawei_tsmc_export_control_2020 | PASS | 台積電年報原文：「自 2020 年 9 月 15 日起停止向華為出貨」；2020 年 5 月與 8 月美國兩度緊縮出口管制 | 無 | 無 | high（維持） | TSMC 2022 年報第 6 章 |
| qualcomm_8gen1_split_2021 | PASS WITH CORRECTION | 8 Gen 1 由三星 4nm 獨家代工（Qualcomm CEO Amon 2021-12 親口證實） | **basis 錯置**：台積電年報第 6 章完全未提及 Qualcomm／Snapdragon | basis 改為 TheElec 報導；confidence 可升 high | high（升級自 med） | TheElec 2021-12-02 |
| qualcomm_8plus_gen1_tsmc_2022 | PASS WITH CORRECTION | 8+ Gen 1 改由台積電 4nm 製造（TechInsights 實體拆解確認 N4） | **basis 錯置**：同上，台積電年報未提及 | basis 改為 TechInsights／GSMArena；Qualcomm 官方新聞稿未指名代工廠，不宜單獨引用 | high（維持） | TechInsights、GSMArena |
| intel_meteor_lake_tiles_2023 | PASS | Meteor Lake 四 tile 中三個（I/O、SoC、GPU）由台積電製造（N6／N5），compute tile（Intel 4）與 Foveros 基板由 Intel 自製 | 無（註：basis 文章為 2022-08-22 量產前報導，N5/N6 歸因於「業界消息」） | 可選：補 Intel 官方來源 | high（維持） | Tom's Hardware |
| nvidia_hopper_cowos_2022 | PASS WITH CORRECTION | Hopper（H100）採用台積電 4N 製程＋CoWoS-S 封裝 | **basis 僅部分支持**：Reuters 2025 文章僅覆蓋 CoWoS 封裝，未提及 4N 製程 | basis 改為 NVIDIA Hopper 官方新聞稿（4N）＋Reuters（CoWoS）；confidence 可升 high | high（升級自 med） | NVIDIA 2022-03-22、Reuters |
| nvidia_blackwell_cowos_2024 | PASS WITH CORRECTION | Blackwell 大量採用 CoWoS-L；封裝產能為瓶頸（Jensen 原話） | **contenders 欄位**：samsung 與 intel_foundry 作為 Blackwell 封裝「競爭者」無任何證據 | contenders 改為 `["tsmc"]`，或在 schema 加註「非實際競標」 | high（維持） | Reuters 2025-01-16 |
| nvidia_blackwell_capacity_2025 | PASS | Jensen 稱需求強勁、CoWoS-S 產能轉換至 CoWoS-L、先進封裝產能約兩年增至 4 倍 | 無 | 無（註：lesson 中「委員會」為遊戲內術語，非史實問題） | high（維持） | Reuters 2025-01-16 |

---

## 三、逐案查證明細

以下每案均附：已驗證事實（含原文引用）、basis 檢驗結果、查證者詮釋之區隔。

### 1. xilinx_umc_fpga_1998 — PASS（high）

- **已驗證事實**：EE Times 1998-11-30 報導，UMC 以 Xilinx 的 FPGA 原型開發 0.18μm 製程，並共同宣布 1GHz FPGA 之試產；雙方先前已合作 0.25μm。
- **原文引用**："The 0.18-micron technology was developed by UMC using a Xilinx prototype FPGA, which enabled the Hsinchu-based foundry company to accelerate its work on the next-generation process."；Xilinx 的 Dennis Segers："By working together, we were able to completely close the gap."
- **basis 檢驗**：URL 有效，直接支持 what_happened 與 lessons。
- **查證者註記（詮釋）**：article 稱 Xilinx「一年前」開始合作（約 1997 年底起，先有 0.25μm 合作）。案例 year 標 1998（共同開發成果揭露年）合理。UMC 為 FPGA 實際量產代工方，winner 正確。
- **來源**：[EE Times, 1998-11-30](https://www.eetimes.com/umc-xilinx-close-design-to-fab-gap-at-0-18-micron/)

### 2. nvidia_tsmc_riva128zx_1998 — PASS WITH CORRECTION（high）

- **已驗證事實**：1998-02-23（Tom's Hardware 1998-02-24 刊出）NVIDIA 宣布與台積電「多年策略合作」，台積自 RIVA 128ZX 起代工 NVIDIA 全部未來產品，並提供深次微米製程技術；此舉擴充其與既有代工夥伴 SGS-THOMSON 之外的產能。
- **原文引用**："TSMC will assist in the manufacturing of all future NVIDIA products starting with the latest offering, RIVA 128ZX"；"This multi-year strategic partnership expands capacity beyond the agreement NVIDIA currently shares with fabrication partner SGS-THOMSON."
- **basis 檢驗**：URL 有效，直接支持 what_happened。
- **需修正**：contenders 欄位列 `chartered`（特許半導體）——查無任何 1998 年 Chartered 參與 RIVA 128ZX 競爭的證據（NVIDIA 與 Chartered 的代工合作見於 2000 年代中）。當時真實的「既有對照」是 SGS-THOMSON。
- **查證者註記**：Jensen Huang 當時引言："Our relationship with TSMC gives us the manufacturing muscle…"，與 lessons「純代工夥伴擴大供應彈性」一致。
- **來源**：[Tom's Hardware, 1998-02-24](https://www.tomshardware.com/reviews/nvidia-announces-riva-128zx,58-3.html)

### 3. amd_gf_wafer_supply_2016 — PASS WITH CORRECTION（high）

- **已驗證事實**：2016-08-31 AMD 官方宣布與 GF 修訂 WSA，期間 2016-01-01 至 2020-12-31（五年）；AMD 取得在 14nm 與 7nm「以其他代工廠製造特定產品」的彈性；AMD 付 GF 1 億美元（分季至 2017 Q3）、按外部晶圓量另付季度款項、並授予 Mubadala 子公司 7,500 萬股認股權（$5.98）；Q3 2016 一次性費用約 3.35 億美元。
- **原文引用**：Lisa Su："The five-year amendment further strengthens our strategic manufacturing relationship with GLOBALFOUNDRIES while providing AMD with increased flexibility to build our high-performance product roadmap with additional foundries in the 14nm and 7nm technology nodes."
- **basis 檢驗**：URL 有效（AMD 官方新聞稿），支持 what_happened。
- **需修正**：winner: "split"——2016 年 AMD 尚未實際大量外移（當時全產品仍向 GF 採購；7nm 實際大規模轉向台積電是 2019 年 Zen 2 起）。what_happened 用「取得彈性」屬準確，但 winner 欄位直接標 split 會讓玩家誤解為 2016 年已分單。
- **來源**：[AMD 官方新聞稿, 2016-08-31](https://ir.amd.com/news-events/press-releases/detail/711/amd-announces-multi-year-amendment-to-the-wafer-supply-agreement-with-globalfoundries)

### 4. ibm_gf_microelectronics_2014 — PASS（high）

- **已驗證事實**：2014-10-20 IBM 與 GF 簽署最終協議，GF 收購 IBM 全球商用半導體技術業務（含 IP 與技術人員）；GF 成為 IBM 22／14／10nm 伺服器處理器**10 年獨家**供應商；IBM 記錄 47 億美元稅前費用，並在三年內支付 GF 約 15 億美元現金對價（調整營運資金約 2 億美元）。
- **原文引用**："GF will also become IBM's exclusive server processor semiconductor technology provider for 22 nanometer (nm), 14nm and 10nm semiconductors for the next 10 years."
- **basis 檢驗**：URL 有效（GF 官方），完全支持 what_happened。
- **查證者註記**：交易於 2015-07-01 完成（GF 官方新聞稿）。案例 year 標 2014（宣布年）合理，可考慮在文案補完成日。
- **來源**：[GlobalFoundries, 2014-10-20](https://investors.gf.com/news-releases/news-release-details/globalfoundries-acquire-ibms-microelectronics-business)、[完成公告, 2015-07-01](https://investors.gf.com/news-releases/news-release-details/globalfoundries-completes-acquisition-ibm-microelectronics)

### 5. amd_gf_7nm_exit_2018 — PASS（high）

- **已驗證事實**：GF 於 2018-08-27 宣布無限期暫停 7nm FinFET 計畫；AMD 該季 10-Q（會計期間至 2018-09-29，SEC 申報）三處（Note 2、MD&A、風險因素）明言：AMD 目前將 7nm 產品組合聚焦於台積電 7nm 製程，並正與 GF 修改 WSA。
- **原文引用**："On August 27, 2018, GF announced that it was putting its 7nm FinFET program on hold indefinitely."；"We are presently focusing the breadth of our 7nm product portfolio on Taiwan Semiconductor Co., Ltd.'s (TSMC) 7nm process."
- **basis 檢驗**：URL 有效（AMD SEC 10-Q），完全支持 what_happened，屬第一手申報文件。
- **來源**：[AMD Form 10-Q, 2018 年 Q3（期間至 2018-09-29）](https://ir.amd.com/financial-information/sec-filings/content/0000002488-18-000189/amd0929201810q.htm)

### 6. apple_a8_tsmc_2014 — PASS（med）

- **已驗證事實**：EE Times 2015-09-17 報導明言台積電「自 2014 年起為 Apple A8（iPhone 6）處理器的獨家代工」。案例 what_happened 已正確將此歸因於「產業報導」而非官方確認。
- **原文引用**："TSMC, which since 2014 has enjoyed sole-source status for Apple's A8 processor that powers the iPhone 6, is wrestling with Samsung to dominate the supply of Apple's new A9 and A10 processors, according to the analysts."
- **basis 檢驗**：URL 有效，支持 what_happened。
- **查證者註記**：Apple 從未官方確認代工配置；confidence: med 恰當。A8 為 20nm（該文未提節點，案例亦未指稱節點，無誤）。
- **來源**：[EE Times, 2015-09-17](https://www.eetimes.com/apple-seen-splitting-14-16nm-orders-among-foundries-into-2016/)

### 7. apple_a9_dual_source_2015 — PASS（med）

- **已驗證事實**：A9 為雙來源（台積電 16nm 與三星 14nm）；當時分配比例確為分析師估計——Maybank 的 Warren Lau 稱「台積電拿 A9 三分之一」、Credit Suisse 的 Randy Abrams 稱「30%–40%」。案例明言「分配比例仍屬分析師估計」，準確。
- **原文引用**："TSMC will receive one-third of Apple's A9 allocation and half of its A10 allocation"（Warren Lau）；"TSMC will have 30%-40% of Apple's allocation with this year's model"（Randy Abrams）。
- **basis 檢驗**：URL 有效，支持 what_happened。
- **查譢者註記（詮釋）**：該文另稱 Apple 已「qualified GlobalFoundries 為第三來源」，但 GF 並未實際量產 A9 進入市場——案例未採信此說，處理正確。
- **來源**：[EE Times, 2015-09-17](https://www.eetimes.com/apple-seen-splitting-14-16nm-orders-among-foundries-into-2016/)

### 8. nvidia_rtx30_samsung_2020 — PASS（high）

- **已驗證事實**：NVIDIA 2020-09-01 官方新聞稿（GeForce RTX 30 發表）原文標示三星客製 8N 製程。
- **原文引用**："New 8N NVIDIA custom process from Samsung, which allows for higher transistor density and more efficiency."
- **basis 檢驗**：URL 有效（NVIDIA 官方），直接支持 what_happened。
- **來源**：[NVIDIA 官方新聞稿, 2020-09-01](https://nvidianews.nvidia.com/news/nvidia-delivers-greatest-ever-generational-leap-in-performance-with-geforce-rtx-30-series-gpus)

### 9. huawei_tsmc_export_control_2020 — PASS（high）

- **已驗證事實**：台積電 2022 年報第 6 章明載：美國於 2020 年 5 月與 8 月兩度緊縮對華為出口管制；台積電為遵守法規，**自 2020-09-15 起停止向華為出貨**。
- **原文引用**："In May 2020 and again in August 2020, the U.S. tightened its export control measures against Huawei…"；"To comply with relevant laws and regulations, we have discontinued shipment of products to Huawei since September 15, 2020."
- **basis 檢驗**：URL 有效（台積電官方年報），完全支持 what_happened（含精確日期 9 月 15 日）。
- **查證者註記（詮釋）**：contenders 欄位列 `smic`——SMIC 並非 2020 年此決策的已證實替代選項（當時無法承接旗艦級行動晶片，且 SMIC 自 2020-12 起亦受美國管制）。屬低優先修正建議。
- **來源**：[TSMC 2022 年報第 6 章](https://investor.tsmc.com/static/annualReports/2022/english/pdf/2022_tsmc_ar_e_ch6.pdf)

### 10. qualcomm_8gen1_split_2021 — PASS WITH CORRECTION（建議 high）

- **已驗證事實**：Snapdragon 8 Gen 1 由三星 4nm 獨家代工——Qualcomm CEO Cristiano Amon 於 2021-12-01 Tech Summit Q&A 親口證實（TheElec 2021-12-02 報導）；SVP Alex Katouzian 另證實 8 Gen 1 未使用台積電。升級版 8+ Gen 1 轉台積電，屬不同產品世代——案例此一區分正確。
- **原文引用**："Qualcomm CEO Cristiano Amon confirmed that it was using the South Korean tech giant's 4-nanometer (nm) process node to manufacture its latest chip when asked during a Q and A session at its media event."
- **basis 檢驗**：**錯置**——所引台積電年報第 6 章（財務與風險管理）完全未提及 Qualcomm、Snapdragon 或三星，對本案宣稱零支持。案例宣稱本身屬實，但 basis 必須替換。
- **其他建議**：id 含 "split" 但 8 Gen 1 實為三星獨家（分單發生在跨世代之間：8 Gen 1 三星／8+ Gen 1 台積電）；what_happened 已正確描述，僅 id 命名易誤導。confidence 由 med 升為 high（CEO 直接證實屬強證據）。
- **來源**：[TheElec, 2021-12-02](https://www.thelec.net/news/articleView.html?idxno=3645)

### 11. qualcomm_8plus_gen1_tsmc_2022 — PASS WITH CORRECTION（high）

- **已驗證事實**：Snapdragon 8+ Gen 1（2022-05-20 發表）改由台積電 4nm 製造——TechInsights 實體拆解確認「Qualcomm dual-sourced their Snapdragon 8(+) Gen1 SoC with both Samsung (4LPX) and TSMC (N4)」且 8+ Gen 1 實為 TSMC N4；GSMArena 於發表當日報導「the process is still labeled as '4nm', though it comes from TSMC rather than Samsung」。
- **basis 檢驗**：**錯置**——與前案同，台積電年報未提及 Qualcomm，零支持。需替換。
- **查證者註記**：Qualcomm 官方 8+ Gen 1 新聞稿（2022-05-19/20）**未指名**代工廠（僅稱 4nm），故不宜以官方新聞稿為唯一 basis；實體拆解（TechInsights）是最強證據。
- **來源**：[TechInsights 拆解分析](https://www.techinsights.com/blog/qualcomm-snapdragon-8-gen1-soc)、[GSMArena, 2022-05-20](https://www.gsmarena.com/qualcomm_snapdragon_8_gen_1_unveiled_30_percent_more_efficient_cpu_and_gpu_10_faster-news-54375.php)

### 12. intel_meteor_lake_tiles_2023 — PASS（high）

- **已驗證事實**：Meteor Lake 採四 tile 模組化——Intel 僅自製 CPU compute tile（Intel 4 製程）與 Foveros 基板；I/O tile、SoC tile 與 GPU tile 由台積電製造（業界消息：I/O 與 SoC 為 N6、GPU 為 N5）。案例的 tile 分工描述完全正確。
- **原文引用**："Intel will only manufacture one of the four tiles used to construct its Meteor Lake chips — TSMC will produce the other three."；"Industry sources tell us that the I/O die and SoC are fabbed on TSMC N6, while the tGPU uses TSMC N5."
- **basis 檢驗**：URL 有效，支持 what_happened。
- **查證者註記**：basis 文章更新於 2022-08-22（量產前報導），N5/N6 歸因「業界消息」；案例 year 標 2023（量產上市年）合理。可選強化：補 Intel 官方確認（如 Intel 技術文件）。
- **來源**：[Tom's Hardware, 2022-08-22 更新](https://www.tomshardware.com/news/intel-details-3d-chip-packaging-tech-for-meteor-lake-arrow-lake-and-lunar-lake)

### 13. nvidia_hopper_cowos_2022 — PASS WITH CORRECTION（建議 high）

- **已驗證事實**：Hopper 架構 H100（2022-03-22 GTC 發表）採用台積電 4N 客製製程（NVIDIA 官方原文）；CoWoS 封裝由 Jensen Huang 於 2025-01 證實（"we're still manufacturing Hopper, and Hopper will use CoWoS-S"）。
- **原文引用**：NVIDIA："Built with 80 billion transistors using a cutting-edge TSMC 4N process designed for NVIDIA's accelerated compute needs…"；Reuters 引 Jensen："Of course, we're still manufacturing Hopper, and Hopper will use CowoS-S."
- **basis 檢驗**：**僅部分支持**——Reuters 2025-01-16 文章支持「CoWoS 封裝」部分，但未提及台積電 4N 製程；且屬 2025 年回顧性談話，非 2022 年當期證據。
- **修正建議**：basis 改為 NVIDIA Hopper 官方新聞稿（4N 製程）＋ Reuters（CoWoS），或僅 NVIDIA 新聞稿。confidence 由 med 升為 high。
- **來源**：[NVIDIA Hopper 新聞稿, 2022-03-22](https://nvidianews.nvidia.com/news/nvidia-announces-hopper-architecture-the-next-generation-of-accelerated-computing)、[Reuters, 2025-01-16](https://www.reuters.com/technology/nvidia-ceo-says-its-advanced-packaging-technology-needs-are-changing-2025-01-16/)

### 14. nvidia_blackwell_cowos_2024 — PASS WITH CORRECTION（high）

- **已驗證事實**：Blackwell 大量採用台積電 CoWoS-L 封裝（Jensen 原話："As we move into Blackwell, we will use largely CoWoS-L"）；封裝產能為瓶頸（"packaging capacity constraints remained a bottleneck"，且先進封裝產能約兩年內增至 4 倍）。
- **basis 檢驗**：URL 有效，支持 what_happened（CoWoS-L＋產能限制）。
- **需修正**：contenders 欄位列 `samsung` 與 `intel_foundry`——查無任何證據顯示三星或 Intel Foundry 曾競爭 Blackwell 的先進封裝訂單；Blackwell 封裝實際上由台積電獨供。
- **來源**：[Reuters, 2025-01-16](https://www.reuters.com/technology/nvidia-ceo-says-its-advanced-packaging-technology-needs-are-changing-2025-01-16/)

### 15. nvidia_blackwell_capacity_2025 — PASS（high）

- **已驗證事實**：Jensen Huang 2025-01-16 表示需求強勁（"Nvidia has been selling its Blackwell chips as quickly as TSMC can make them"）、CoWoS-S 產能正轉換至 CoWoS-L（"It's actually increasing capacity into CoWoS-L"）、可用先進封裝產能約為不到兩年前的 4 倍。what_happened 與此一致。
- **basis 檢驗**：URL 有效，支持 what_happened。
- **查證者註記**：lesson 中「委員會應評估…」應為遊戲內機制術語，非史實宣稱，不影響查證。信心 high 之理由：多項關鍵事實均為 CEO 直接引語；惟此案僅單一新聞來源，若從嚴可考慮 med，本報告認為 Jensen 直接引語足以支撐 high。
- **來源**：[Reuters, 2025-01-16](https://www.reuters.com/technology/nvidia-ceo-says-its-advanced-packaging-technology-needs-are-changing-2025-01-16/)

---

## 四、優先修正清單（依嚴重度排序）

| 優先 | 案例 | 問題 | 修正內容 |
|---|---|---|---|
| **P1** | qualcomm_8gen1_split_2021 | basis 與宣稱完全無關（台積電年報未提 Qualcomm） | basis 改為 `https://www.thelec.net/news/articleView.html?idxno=3645` |
| **P1** | qualcomm_8plus_gen1_tsmc_2022 | 同上 | basis 改為 `https://www.techinsights.com/blog/qualcomm-snapdragon-8-gen1-soc`（拆解實證）或 GSMArena 2022-05-20 |
| **P2** | nvidia_hopper_cowos_2022 | basis 僅覆蓋 CoWoS、未覆蓋 4N 製程 | basis 改為 `https://nvidianews.nvidia.com/news/nvidia-announces-hopper-architecture-the-next-generation-of-accelerated-computing`，Reuters 文章可留作封裝補充 |
| **P2** | nvidia_blackwell_cowos_2024 | contenders 含無證據的 samsung／intel_foundry | contenders 改為 `["tsmc"]`，或於 schema 加註「競爭者為假設性擴充，非實際競標」 |
| **P3** | nvidia_tsmc_riva128zx_1998 | contenders 含無證據的 chartered | contenders 改為 `["tsmc","sgs_thomson"]` 或 `["tsmc"]` |
| **P3** | amd_gf_wafer_supply_2016 | winner: "split" 超前史實 | 見下方建議措辭 |
| **P4** | huawei_tsmc_export_control_2020 | contenders 含 smic（未證實的替代選項） | 可移除 smic 或保留但於 schema 加註 |
| **P4** | qualcomm_8gen1_split_2021 | id 命名 "split" 易誤導（實為跨世代獨家→轉換） | 可改 id 或於說明強化 |

---

## 五、建議替換措辭（what_happened_zh）

**amd_gf_wafer_supply_2016**（原：AMD 與格芯修訂五年晶圓供應協議，並取得部分 14nm／7nm 產品轉向其他晶圓廠的彈性）：

> 「AMD 與格芯修訂五年晶圓供應協議（2016–2020），付出 1 億美元與後續按量付款，取得部分 14nm／7nm 產品轉向其他晶圓廠的合約彈性；7nm 實際大量移轉台積電自 2019 年 Zen 2 起。」

**qualcomm_8gen1_split_2021**（原句已正確，僅建議強化世代區分）：

> 「Snapdragon 8 Gen 1 由三星 4nm 獨家製造（Qualcomm CEO Amon 於 2021 年 12 月證實）；半年後的升級版 8+ Gen 1 轉由台積電 4nm 製造，屬不同產品世代的供應轉換。」

**nvidia_hopper_cowos_2022**（原句已正確，建議補節點）：

> 「Hopper 世代資料中心 GPU（H100）採用台積電 4N 客製製程，並以 CoWoS-S 先進封裝供應。」

---

## 六、建議信心值（confidence）

| 案例 | 現值 | 建議 | 理由 |
|---|---|---|---|
| qualcomm_8gen1_split_2021 | med | **high** | Qualcomm CEO 直接證實＋SVP 佐證（TheElec），屬強證據 |
| qualcomm_8plus_gen1_tsmc_2022 | high | high（維持） | TechInsights 實體拆解確認 TSMC N4 |
| nvidia_hopper_cowos_2022 | med | **high** | NVIDIA 官方新聞稿（4N）＋Jensen 證實（CoWoS-S）雙重佐證 |
| 其餘 12 案 | — | 維持原值 | 與證據強度相符 |

---

## 七、來源清單（可直接納入倉庫）

| # | 來源 | 日期 | URL |
|---|---|---|---|
| 1 | EE Times — UMC/Xilinx 0.18μm | 1998-11-30 | https://www.eetimes.com/umc-xilinx-close-design-to-fab-gap-at-0-18-micron/ |
| 2 | Tom's Hardware — NVIDIA/TSMC RIVA 128ZX | 1998-02-24 | https://www.tomshardware.com/reviews/nvidia-announces-riva-128zx,58-3.html |
| 3 | AMD 官方新聞稿 — WSA 五年修訂 | 2016-08-31 | https://ir.amd.com/news-events/press-releases/detail/711/amd-announces-multi-year-amendment-to-the-wafer-supply-agreement-with-globalfoundries |
| 4 | GlobalFoundries — 收購 IBM 微電子業務 | 2014-10-20 | https://investors.gf.com/news-releases/news-release-details/globalfoundries-acquire-ibms-microelectronics-business |
| 5 | GlobalFoundries — 交易完成 | 2015-07-01 | https://investors.gf.com/news-releases/news-release-details/globalfoundries-completes-acquisition-ibm-microelectronics |
| 6 | AMD Form 10-Q（SEC）— GF 暫停 7nm、轉向 TSMC | 2018 年 Q3 申報 | https://ir.amd.com/financial-information/sec-filings/content/0000002488-18-000189/amd0929201810q.htm |
| 7 | EE Times — Apple A8 獨家／A9 分單 | 2015-09-17 | https://www.eetimes.com/apple-seen-splitting-14-16nm-orders-among-foundries-into-2016/ |
| 8 | NVIDIA 官方新聞稿 — GeForce RTX 30（Samsung 8N） | 2020-09-01 | https://nvidianews.nvidia.com/news/nvidia-delivers-greatest-ever-generational-leap-in-performance-with-geforce-rtx-30-series-gpus |
| 9 | TSMC 2022 年報第 6 章 — 華為出口管制 | 2023 年出版（記載 2020 事件） | https://investor.tsmc.com/static/annualReports/2022/english/pdf/2022_tsmc_ar_e_ch6.pdf |
| 10 | TheElec — Qualcomm CEO 證實 8 Gen 1 三星 4nm | 2021-12-02 | https://www.thelec.net/news/articleView.html?idxno=3645 |
| 11 | TechInsights — 8(+)/8 Gen 1 拆解（Samsung 4LPX／TSMC N4） | 2022 | https://www.techinsights.com/blog/qualcomm-snapdragon-8-gen1-soc |
| 12 | GSMArena — 8+ Gen 1 轉台積電 | 2022-05-20 | https://www.gsmarena.com/qualcomm_snapdragon_8_gen_1_unveiled_30_percent_more_efficient_cpu_and_gpu_10_faster-news-54375.php |
| 13 | Tom's Hardware — Meteor Lake tile 分工 | 2022-08-22 更新 | https://www.tomshardware.com/news/intel-details-3d-chip-packaging-tech-for-meteor-lake-arrow-lake-and-lunar-lake |
| 14 | NVIDIA 官方新聞稿 — Hopper（TSMC 4N） | 2022-03-22 | https://nvidianews.nvidia.com/news/nvidia-announces-hopper-architecture-the-next-generation-of-accelerated-computing |
| 15 | Reuters — Jensen Huang 談先進封裝（CoWoS-S/L、Blackwell） | 2025-01-16 | https://www.reuters.com/technology/nvidia-ceo-says-its-advanced-packaging-technology-needs-are-changing-2025-01-16/ |

---

## 八、查證方法與侷限聲明

- **已驗證 vs 詮釋之區隔**：各案「已驗證事實」均附原文引用與出處；標示「查證者註記／詮釋」者為本報告之推論，非來源直接陳述。
- 所有 basis URL 於查證時均可連線，無死鏈；未發現任何虛構或張冠李戴的事件。
- Qualcomm 兩案的官方新聞稿刻意不指名代工廠，此為該公司慣例；故以 CEO 公開談話（TheElec）與實體拆解（TechInsights）作為主要證據，而非官方通稿。
- TSMC 2022 年報第 6 章經全文檢索確認未提及 Qualcomm／Snapdragon——此為兩案 basis 錯置的直接證據。
- 本報告未修改 GitHub 倉庫任何內容；所有修正均為建議，由維護者自行採用。
