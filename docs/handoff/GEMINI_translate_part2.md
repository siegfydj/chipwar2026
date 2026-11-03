# Task for Gemini: translate the remaining 21 events (round 4, job 2b)

> Paste everything below the line into the round-4 Gemini chat. The Chinese source is included, no attachment needed.

---

Thanks for the English localisation, 46 events are merged. Notes from Claude's review:
- 7 entries were for event ids that **do not exist in the game** (`2nm_rd_push`, `tariff_pressure`, `spec_subsidized_leak`,
  `spec_energy_crunch`, `spec_subnm_crisis`, `spec_geopolitical_split`, `spec_quantum_hybrid`). Only translate ids given to you.
- `spec_taiwand_strait` was renamed to `spec_taiwan_strait`.
- Some cost labels didn't match the game: the cost in a label must be the Chinese cost ÷ 10
  (`-600億` → `-NT$60.0B`, `-80億` → `-NT$8.0B`). Claude's linter now checks this.

Translate exactly these 21 events. Same output format, same order of choices, title ≤ 30 chars, text ≤ 120 chars:
```json
{"<event id>": {"title": "...", "text": "...", "choices": [{"label": "...", "result": "..."}]}}
```
A label like `（+15億）` becomes `(+NT$1.5B)`.

Source (Traditional Chinese):
```json
[
 {
  "id": "rand_customer_bankruptcy",
  "title": "主要客戶倒閉",
  "text": "一位長期合作的無廠晶片客戶驚傳財務危機，帳款恐將呆帳。",
  "choices": [
   {
    "label": "認列損失並解除合約",
    "result": "雖然直接吞下帳款損失，但果斷止血，避免財務持續惡化。"
   },
   {
    "label": "提供紓困貸款吃下債權（-50億）",
    "result": "協助客戶度過難關，贏得業界重情義的美名與長期訂單。"
   }
  ]
 },
 {
  "id": "rand_power_outage",
  "title": "科學園區跳電",
  "text": "園區突發大型輸電線路故障，廠區無預警跳電，部分晶圓報廢。",
  "choices": [
   {
    "label": "自行吸收報廢損失",
    "result": "本季良率與良品產出受到明顯打擊。"
   },
   {
    "label": "緊急採購柴油發電機與補償（-15億）",
    "result": "快速恢復電力供應，將晶圓報廢損失降到最低。"
   }
  ]
 },
 {
  "id": "rand_subsidy_offer",
  "title": "地方政府補助邀約",
  "text": "地方政府為振興高科技產業，主動提供設廠土地與研發補助金。",
  "choices": [
   {
    "label": "婉拒邀約專注既有廠區",
    "result": "維持現有營運節奏，未接受額外政府條件。"
   },
   {
    "label": "接受補助並承諾擴建（+30億）",
    "result": "順利挹注現金流，並與地方政府建立良好合作關係。"
   }
  ]
 },
 {
  "id": "rand_tax_incentive",
  "title": "研發投資抵減通過",
  "text": "政府通過促進產業升級條例，針對企業前瞻研發費用給予高額稅額抵減。",
  "choices": [
   {
    "label": "照常申報享有基本減免（+15億）",
    "result": "順利節省部分稅負，提升稅後淨利。"
   },
   {
    "label": "加碼研發極大化抵減（-20億，抵減+25億）",
    "result": "藉由政策紅利大幅提升研發動能，技術與稅務雙贏。"
   }
  ]
 },
 {
  "id": "rand_quality_escape",
  "title": "品管出貨瑕疵事件",
  "text": "批次晶圓在客戶端組裝時被檢測出微小瑕疵，面臨退貨與客訴壓力。",
  "choices": [
   {
    "label": "依合約規範進行最低賠償",
    "result": "雖然省下現金，但客戶滿意度與後續信任嚴重受損。"
   },
   {
    "label": "全額無條件退款並加碼補償（-25億）",
    "result": "展現最高誠意與品質負責態度，贏得客戶更深厚的長期依賴。"
   }
  ]
 },
 {
  "id": "rand_equipment_delay",
  "title": "設備交貨延遲",
  "text": "美商設備大廠因產能吃緊，原定本季交機的微影機台將延期半年。",
  "choices": [
   {
    "label": "被動接受延期安排",
    "result": "擴廠與製程推進進度被迫落後，產能規劃受到干擾。"
   },
   {
    "label": "加碼派遣工程團隊駐廠催貨（-20億）",
    "result": "成功讓設備商優先供貨，確保廠房如期裝機。"
   }
  ]
 },
 {
  "id": "rand_union_dispute",
  "title": "廠區工會爭議協商",
  "text": "輪班工程師對於夜班津貼與加班制度不滿，醞釀集體抗議。",
  "choices": [
   {
    "label": "強勢維持現行管理規定",
    "result": "員工士氣低落，產線良率出現波動。"
   },
   {
    "label": "大幅調升夜班津貼與福利（-20億）",
    "result": "員工向心力大增，產線運作恢復穩定高效。"
   }
  ]
 },
 {
  "id": "rand_wafer_spike",
  "title": "矽晶圓現貨價飆漲",
  "text": "上游矽晶圓（Silicon Wafer）基板供給吃緊，現貨價格大幅暴漲。",
  "choices": [
   {
    "label": "被動吸收成本減少利潤",
    "result": "毛利率受到原物料漲價短暫壓縮。"
   },
   {
    "label": "提前簽訂長期合約鎖定料源（-30億）",
    "result": "成功確保低價料源不斷鏈，毛利表現優於同業。"
   }
  ]
 },
 {
  "id": "taiex_boom_1994",
  "title": "台股資金狂潮",
  "text": "台灣股市資金充沛，科技股本益比高漲——這是公開上市（IPO）的好時機。",
  "choices": []
 },
 {
  "id": "rand_engineer_poaching",
  "title": "人才遭到挖角",
  "text": "海外競爭對手祭出三倍高薪，企圖挖走我方多位資深製程工程師。",
  "choices": [
   {
    "label": "依循勞動契約勸阻",
    "result": "仍有核心人才流失，研發進度短暫受到影響。"
   },
   {
    "label": "全面發放留才紅利與加薪（-30億）",
    "result": "成功留住核心研發團隊，技術機密滴水不漏。"
   }
  ]
 },
 {
  "id": "rand_raise_request",
  "title": "明星研發主管加薪",
  "text": "帶領製程突破的明星研發主管提出加薪與股票選擇權要求。",
  "choices": [
   {
    "label": "依公司薪酬標準婉拒",
    "result": "主管萌生去意，研發團隊士氣略受影響。"
   },
   {
    "label": "爽快核准加薪與激勵（-15億）",
    "result": "留住核心大將，成功帶領團隊突破下一代技術瓶頸。"
   }
  ]
 },
 {
  "id": "rand_rival_price_cut",
  "title": "對手發動價格割喉",
  "text": "主要競爭對手因產能過剩，宣佈對成熟製程全面調降代工報價。",
  "choices": [
   {
    "label": "跟進降價防守市佔率",
    "result": "保住訂單但毛利率遭到侵蝕。"
   },
   {
    "label": "堅持品質與服務拒絕降價",
    "result": "短暫流失部分低端訂單，但維持了高毛利與品牌尊嚴。"
   }
  ]
 },
 {
  "id": "rand_double_booking",
  "title": "客戶重複下單幻影",
  "text": "下游客戶因恐慌缺貨而瘋狂重複下單（Double Booking），市場需求看似暴增。",
  "choices": [
   {
    "label": "照單全收全力擴大生產",
    "result": "短期營收大增，但隨後泡沫破裂面臨客戶大規模砍單。"
   },
   {
    "label": "嚴格審核實際終端需求",
    "result": "看清市場虛假繁榮，避開了後續嚴重的庫存崩盤危機。"
   }
  ]
 },
 {
  "id": "rand_chemical_shortage",
  "title": "特用化學品短缺",
  "text": "全球高純度化學氣體與光阻液供應商發生事故，原料面臨斷鏈。",
  "choices": [
   {
    "label": "被動減產因應原料短缺",
    "result": "產能無法全開，營收短暫下滑。"
   },
   {
    "label": "溢價搶購備用化學原料庫存（-25億）",
    "result": "順利取得足夠原料，產線滿載運作並搶下同業市佔。"
   }
  ]
 },
 {
  "id": "foundry_price_war_1998",
  "title": "晶圓代工價格戰",
  "text": "競爭對手大舉轉型純代工並擴產，以低價搶單。",
  "choices": [
   {
    "label": "跟進降價",
    "result": "守住市佔，但毛利受壓。"
   },
   {
    "label": "以技術與服務區隔，不降價",
    "result": "訂單略減，價格紀律維持。"
   }
  ]
 },
 {
  "id": "rand_patent_lawsuit",
  "title": "跨國專利訴訟侵擾",
  "text": "外國競爭同業突然發動專利侵權指控，要求法院禁售部分產品。",
  "choices": [
   {
    "label": "委任律師團進行法庭防禦",
    "result": "訴訟曠日廢時，市場信心受到短暫影響。"
   },
   {
    "label": "砸重金達成專利交互授權（-40億）",
    "result": "迅速和解並取得關鍵專利授權，掃除國際市場拓展障礙。"
   }
  ]
 },
 {
  "id": "dotcom_boom_2000",
  "title": "網路泡沫高峰",
  "text": "網路與通訊晶片需求爆發，產能供不應求。",
  "choices": []
 },
 {
  "id": "rand_green_mandate",
  "title": "環保法規與碳費開徵",
  "text": "環保主管機關正式開徵碳費與廢棄物處理新規，廠區面臨環保升級壓力。",
  "choices": [
   {
    "label": "繳納基本碳費維持現狀",
    "result": "支出增加但未進行實質環保改善。"
   },
   {
    "label": "全面升級綠色廠房與節能設備（-35億）",
    "result": "達成淨零碳排標竿，完美符合國際一線大廠的 ESG 採購標準。"
   }
  ]
 },
 {
  "id": "pandemic_shortage_2020",
  "title": "疫情晶片荒",
  "text": "遠距工作與車用需求同時爆發，全球晶片嚴重短缺。",
  "choices": []
 },
 {
  "id": "fab_contamination",
  "title": "產線污染事故",
  "text": "化學品污染導致一批晶圓報廢。",
  "choices": []
 },
 {
  "id": "trust_crisis",
  "title": "客戶信任危機",
  "text": "多家客戶抱怨交期與品質，考慮轉單。",
  "choices": [
   {
    "label": "提供折讓補償（-10 億）",
    "result": "客戶暫時留下。"
   },
   {
    "label": "不予理會",
    "result": "訂單流失。"
   }
  ]
 }
]
```
