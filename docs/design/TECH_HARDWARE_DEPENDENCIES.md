# TECH_HARDWARE_DEPENDENCIES — 研發需要時間、硬體與軟體配合 v0.1（任務 T17）

> 來源：使用者試玩回報（2026-11-14）：「科技研發除了消耗資金，還需要研發時間與硬體配合，環環相扣；要重新分析每項科技關聯的硬體或軟體，例如光刻機是第幾代。」
> 本文件為設計規格。依 `PANEL_REVIEW.md` §1，這是會改變核心流程與平衡的規則，已開小組：`decisions/PR-002-tech-hardware.md`。
> 對應資料草稿：`docs/handoff/incoming/tech_hardware_draft.json`（48 項科技的硬體／軟體／材料對照；**事實尚未查證**，見 §7）。

## 1. 現況與問題

`engine.research(amount, target)`：只要有前置技術與現金，一季就能把任何一項技術研發完成；唯一的時間感來自「提早研發加價、延後研發打折」。結果：
- 沒有研發時間；錢夠就瞬間完成。
- 曝光機只是 `tech_tree.json` 裡的 6 個「自己研發」的節點（i-line、KrF、ArF、浸潤式、雙重曝光、EUV），但現實中晶圓廠是**向設備商採購**，受限於世代、交期與配貨。
- 蝕刻、沉積、CMP、磊晶、封裝設備、EDA 軟體、光阻與晶圓材料完全沒有出現。

## 2. 新模型：四層需求

| 層 | 規則 | 資料來源 |
|---|---|---|
| **時間** | 每項科技有 `min_rd_quarters`；每季最多投入 `成本 ÷ min_rd_quarters`，錢不能買時間（先不設加速） | `tech_hardware.json` |
| **預研** | 前置技術都完成，**或進度 ≥ 60%** 時即可開始研發，但必須等前置全部完成才能結案（模擬現實的平行開發；否則節點串起來會比史實慢） | 同上 |
| **硬體** | ① 開始研發前需取得一台該世代的**試產機台**（採購＋交期＋配貨）；② 蓋廠需要依產能配置**量產機台**；③ 機台在「首批出貨年」到「成熟年」之間使用會有良率懲罰（學習曲線） | `litho.json` 世代＋新增設備類別 |
| **軟體／材料** | EDA／IP 層級決定客戶設計導入的落後季數；材料（光阻、晶圓、遮罩）缺貨為事件風險 | 同上；階段 D |

研發速度的加成沿用 `bonus("rd_speed")`；T10 之後，研發長的 `research` 屬性可增加同時進行的研發專案數（預設 2，研發 ≥80 時 3）。

## 3. 曝光機世代對照（沿用 `litho.json` 的世代 ID）

| 製程節點 | 曝光世代 | 說明 |
|---|---|---|
| 2µm | g-line | 436nm 步進機 |
| 1.5µm～0.5µm | i-line | 365nm |
| 0.35µm～0.18µm | KrF | 248nm；pilot 1991，HVM 未確認，見 §7 |
| 0.13µm～65nm | ArF 乾式 | 193nm；90nm 起同時需要 300mm 機台 |
| 40nm～7nm | ArF 浸潤式 | 20nm 世代起加多重曝光（需 EDA 分色）；10／7nm 為多重曝光極限 |
| 5nm～2nm | EUV（NXE，0.33NA） | pilot 2010（NXE:3100），HVM 2018；需遮罩空白片、護膜、遮罩檢測、EUV 光阻與 EUV OPC |
| 2nm 之後 | High-NA EUV（EXE，0.55NA） | 目前科技樹沒有對應節點，留給日後擴充 |

其他關鍵設備（完整 48 項對照見 JSON）：CMP（0.8µm 起）、鎢插塞 CVD、銅製程（PVD 阻障／電鍍／銅 CMP）、低 k／極低 k CVD、應變矽（磊晶）、HKMG（ALD）、FinFET（ALD＋磊晶＋高深寬比蝕刻）、GAA（超晶格磊晶＋選擇性蝕刻）、背面供電（晶圓接合與薄化＋TSV）、封裝（覆晶、CoWoS 中介層／TSV、InFO 扇出、SoIC 混合鍵合）、量測檢測（先進節點必備）。

## 4. 曝光機取得機制（階段 C）

- 每個世代有 `pilot_year`（首批出貨）、`hvm_year`（成熟量產）、`lead_time_quarters`（下單到交機）、`unit_price`、`units_per_year`（全球年供給）。
- 供給有限：玩家與對手依下單順序、與供應商（`suppliers.json`：ASML、Nikon、Canon…）的關係與 T13 的管制狀態分配；EUV 只有單一供應商，供給稀缺是玩法核心。
- 沒拿到機台 → 不能開始該節點研發；機台未成熟 → 該廠良率打折，隨使用季數恢復。
- 與 `EXECUTIVES_FACTIONS.md` T12 合併：T12 的機台資料即本表的延伸，兩者不另建兩套。

## 5. 實作分期（每期一個 PR；各自有 `enabled` 開關，關閉時與合併前逐位元相同）

| 期 | 內容 | 風險 |
|---|---|---|
| **A 資料** | `chipwar/data/tech_hardware.json`（由草稿查證後定案）＋ lint（ID 必須存在、世代 ID 必須在 `litho.json`、設備類別集合固定） | 低 |
| **B 研發時間** | `min_rd_quarters`、每季投入上限、預研 60% 規則、並行專案數；不含硬體 | 中：所有公司的節點時程都會變 |
| **B2 技術力**（2026-11-14 追加） | 領域技術力作為研發門檻，見 `TECH_CAPABILITY.md`；B2a 軟門檻、B2b 硬門檻、B3 基礎研究 | 中 |
| **C 曝光機** | 世代取得、交期、配貨、試產機台與量產機台、成熟度良率懲罰；模擬 bot 的採購決策 | 高 |
| **D 其他設備／EDA／材料** | 其餘 24 類設備、EDA 層級（設計導入落後季數）、材料缺貨事件 | 中 |

## 6. 平衡驗收（每期都要）

普通難度、50 局、competent bot：台積電破產 5～15%、28nm ≈ 2011、7nm ≈ 2018（±1 年）；其他 7 家與現況差 ±10 個百分點內；「一直蓋廠」bot 仍失敗。只可調新增區塊的數值，不得改既有平衡數值。

**事前可行性檢查（我已做，僅檢查時間與曝光機供給，未含現金限制）：**
- 用草稿的 `min_rd_quarters`＋60% 預研規則，在不考慮曝光機取得時，48 項科技最晚也只比史實年份晚 1.7 年（開局兩項），其餘都比史實早完成，中位數提前 3.9 年 → 研發時間本身不會拖垮史實進度，**真正的限制會來自硬體取得**，這正是這次改動要的效果。
- 套用 `litho.json` 的首批出貨年（交期 2～10 季）做曝光機門檻：只要 KrF 年份維持資料中的 2000，0.35µm 以後所有節點都會晚 4～5 年，28nm 落在 2012.7（目標 2011±1，邊緣）。若 KrF 年份改為約 1993，僅剩浸潤式（晚約 2 年）與 65nm（晚約 1 年）超出，28nm 為 2010.7，在目標內。

## 7. 已知資料問題與待查證項目

1. **KrF 世代年份**：pilot_year=1991（ASML PAS 5000/70）；Nikon NSR-S201A KrF scanner 於 1995 年確認。2000 年 PAS 5500/750E 是量產最佳化機型，不是首批出貨。KrF hvm_year 保持 null，直到有可支持的來源。`first_commercial_year` 已拆成 `pilot_year` 與 `hvm_year`。
2. 各設備類別（24 類）的世代、首批出貨年、成熟年、主要供應商、交期與單價，目前草稿沒有填，需研究（見 `HANDOFF` 的 Gemini／Perplexity 指令）。
3. 草稿中的 `min_rd_quarters`、交期是設計值，需以模擬調整，不是事實。
4. 摘要中的設備對應（例如 GAA 需要超晶格磊晶、背面供電需要晶圓接合與薄化）是依一般產業知識推定，需查證。

## 8. 與其他任務的關係

- T10 高管：研發長決定並行專案數；營運長／廠長影響機台成熟度學習曲線。
- T11 廠區：廠區的 `capex_level` 限制可容納的機台世代。
- T12 機台：本文件的曝光機取得機制即其內容，合併實作。
- T13：出口管制與制裁影響曝光機配貨。
- T5 `fab_history.json`／`litho.json`：作為首批出貨與採用年份的史實對照。


## 9. Addendum — verified lithography timeline and game-design dependency classes

- Every data record carries `basis: "verified"` or `basis: "game_design"`.
- Lithography generations are verified historical timeline records. Both `litho.json` and `tech_hardware.json` use `pilot_year` and `hvm_year`; the legacy `first_commercial_year` field is disallowed.
- KrF: pilot 1991 (ASML PAS 5000/70); Nikon NSR-S201A scanner milestone 1995. PAS 5500/750E in 2000 was volume-optimised, not the first shipment. KrF HVM remains null and must warn in lint.
- ArF immersion: pilot 2004 (XT:1250i); HVM 2007 (XT:1900i). EUV NXE: pilot 2010 (NXE:3100); HVM 2018. High-NA EUV: pilot 2023 (EXE:5000 modules to Intel in December); HVM null, with 2025–2026 as outlook only.
- Existing cited lithography pilot years retained: g-line 1980, i-line 1984, ArF dry 1999. Their HVM years remain null.
- The uploaded Perplexity 24-class report contains source references but no explicit row-by-row correct/wrong/not-found verdict labels. Non-lithography equipment, software and material records therefore use generic game-design names, without real vendor/model claims. Their pilot/HVM years are gameplay availability estimates derived from the earliest dependent tech-tree year (pilot 2 years before; HVM 1 year after), not historical claims.
- 300mm wafer adoption is recorded separately in `fab_history.json`: TSMC customer 300mm wafer processing began in November 2000; Intel 300mm volume shipments began in 2002. These are wafer-size adoption milestones, not lithography or process-node tool-generation dates.
- The technology detail modal displays bilingual History / Game design badges for dependency items. Only revealed technologies are rendered; fog-of-war information remains hidden.


## 10. Phase B implementation contract

- Phase B is controlled by `tech_hardware.json` → `rule.phase_b_enabled`; when false, the legacy instant-research path remains available.
- The initial per-tech `min_rd_quarters` values already present in the Phase A dataset are used unchanged. Each quarter's maximum **effective progress** for a project is `current tech cost / min_rd_quarters`; the existing `rd_speed` bonus applies to effective progress but cannot exceed that cap.
- The default concurrent-project limit is 2. The future T10 research-skill extension is not fabricated or activated before T10 exists.
- Predevelopment may start when each prerequisite is either researched or has reached at least 60% of its current R&D cost. A project can reach 100% progress while waiting, but cannot unlock until all prerequisites are researched.
- Quarterly per-project cap usage is saved, so saving/reloading mid-quarter cannot reset the cap. Existing save versions remain loadable; new saves use version 5.
- The competent bot allocates its R&D budget across active projects and available slots so the second slot is exercised during balance testing.
- No lithography procurement, equipment inventory, hardware gating, yield-maturity penalty, EDA delay, or material shortage is included; those remain later phases.
- Phase B balance acceptance uses the targets in §6, paired seeds, ordinary difficulty, 50 runs per company. A failed target is a hard stop: preserve output and do not tune any balance values without the user's further instruction.
