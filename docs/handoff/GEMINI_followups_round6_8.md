# Gemini 補件提示詞（第 6～8 輪＋翻譯第 2 部分）

> 第一次交件（Google Doc「chipwar2026_rounds_6_7_8_and_translations」）沒有一份照規格完成，審查結果見本文件最後。
> 用法：**每份開一個新的 Gemini 對話**，第一行貼 `只輸出 brief 指定的 JSON 和表格，不要寫或改任何程式碼。`，
> 接著貼原本的 brief 全文，最後貼下面對應的段落。翻譯例外：貼回原本的第 4 輪對話。

## 第 6 輪（先貼 GEMINI_round6_market_suppliers.md）
```
Your previous answer skipped Part A and Part B and did not follow the Part C schema. Please redo all three parts, one per message, waiting for "continue" between them. Part A: one JSON object per year 1987–2030 with exactly the fields shown (foundry_revenue_usd_b, foundry_wafer_shipments_k8eq_per_year, leading_node_share, cycle, confidence, basis); mark 2026–2030 as projection. Part B: TSMC per year 1987–2025 (fabs, capacity k8eq/month, capex, revenue, confidence) plus the typical-new-fab table for the 10 node classes plus site constraints. Part C: return exactly {"suppliers": [...], "tool_generations": [...], "milestones": [...]} for ASML, Nikon and Canon, with lithography share at 1987/1995/2000/2005/2010/2015/2020/2025 (state whether by revenue or units), tool generations g-line → High-NA with first-shipment year, units per year and US$ price ranges, and dated milestones. Every number needs confidence. Don't add engine fields (lead_time_quarters, sanction_tier). Note: the first High-NA EUV went to Intel in Oregon (not Fab 34), and immersion in 2004 was the XT:1250i, not NXT. Don't write any game code.
```

## 第 7 輪（先貼 GEMINI_round7_company_directory.md）
```
Your previous answer gave only 8 companies in a different (game-engine) schema. Please follow the brief's schema exactly: id, name_zh, name_en, country, roles, segment, active, as_customer, as_rival, as_supplier, relationship_notes_zh, confidence. Do not include strength, price_aggr, lag_offset or node_schedule, and do not include tsmc or any invented player company. Target 50–70 real companies, in batches of about 15, waiting for "continue" between batches. Start with customers (fabless across all eras, IDMs that outsourced, hyperscalers and AI chip firms), then the six rivals plus Vanguard, PSMC, Tower, Hua Hong and Rapidus, then suppliers (ASML, Nikon, Canon, AMAT, Lam, TEL, KLA, Shin-Etsu, SUMCO, GlobalWafers, JSR, Synopsys, Cadence, Arm), then shareholders and partners. best_node_history may only use these node ids: 2um, 1.5um, 1um, 0.8um, 0.5um, 0.35um, 0.25um, 0.18um, 0.13um, 90nm, 65nm, 40nm, 28nm, 16nm, 10nm, 7nm, 5nm, 3nm, 2nm. There is no 14nm, 12nm or 4nm; map them to the nearest id. Check the year UMC stopped sub-12nm investment (we believe it was 2018). After each batch, add an id | basis | confidence table.
```

## 第 8 輪（先貼 GEMINI_round8_order_battles_cards.md 和 docs/design/CARD_BATTLE.md）
```
Your previous answer rewrote the design as quarterly softmax bidding and gave 12 cards in a different schema. Please don't change the design and don't write formulas or code; only provide data in the brief's schemas. Part A: 15–25 real order-battle case studies (id, year, customer, product_zh, contenders, winner, deciding_factors, what_happened_zh, lessons_zh, confidence, basis), using these lowercase ids: apple, nvidia, qualcomm, amd, samsung, umc, globalfoundries, smic, intel_foundry, chartered. Part B: 12–20 committee customers with weights over price, tech, yield, capacity, trust and ecosystem summing to exactly 100 per era. Part C: 40–60 cards (30–40 with side "player", 10–20 with side "rival", each rival card listing its rival ids). Use exactly these fields: id, name_zh, name_en, side, category, ap (1–3), effects [{criterion, value 1–5}], cost {cash, margin_pct, reserve_capacity_pct, penalty_risk}, requires {tech, company_type, min_relationship}, real_basis_zh, flavor_zh. category must be one of: price | capacity | tech | yield | trust | ecosystem | geo | counter. criterion must be one of: price | tech | yield | capacity | trust | ecosystem | rival_<criterion> | support. requires.tech may only be one of: cowos_pkg, info_pkg, soic_pkg, euv_litho, immersion_litho, finfet_tech, gaa_nanosheet, hkmg_gate_last, double_patterning, backside_power, or a node id, or null. Only legitimate procurement practices: no kickbacks, no "under-the-table" rebates, no greenwashing. Correction: Intel, not TSMC, received the first High-NA EUV tools. One part per message, each followed by an id | basis | confidence table.
```

## 翻譯第 2 部分（貼回原本的第 4 輪對話，並附上 GEMINI_translate_part2.md）
```
Your last reply returned a name dictionary instead of the event translations. Please translate exactly the 21 events in the source block below, in the same order: rand_customer_bankruptcy, rand_power_outage, rand_subsidy_offer, rand_tax_incentive, rand_quality_escape, rand_equipment_delay, rand_union_dispute, rand_wafer_spike, taiex_boom_1994, rand_engineer_poaching, rand_raise_request, rand_rival_price_cut, rand_double_booking, rand_chemical_shortage, foundry_price_war_1998, rand_patent_lawsuit, dotcom_boom_2000, rand_green_mandate, pandemic_shortage_2020, fab_contamination, trust_crisis. Output one JSON object: {"<id>": {"title", "text", "choices": [{"label", "result"}]}}. Keep the same number and order of choices, title ≤ 30 characters, text ≤ 120 characters. Cost labels are the Chinese amount ÷ 10 (-50億 → -NT$5.0B, +15億 → +NT$1.5B). No other ids, no extra dictionaries.
```

## 第一次交件的審查摘要
- 第 6 輪：只交 Part C 一部分（6 家設備商、6 個機台世代），沒有 confidence；Part A、B 沒交；ASML 浸潤式機型與 High-NA 首台交機地點錯誤。
- 第 7 輪：只交 8 家（需求 50～70 家），只有對手，格式是引擎參數不是名錄；用了遊戲沒有的 14nm/12nm/4nm；Intel 代工時程把自家產品當代工。
- 第 8 輪：沒交案例與委員權重；只有 12 張卡、格式不符；改寫了設計（不採用）；含回扣、漂綠等不當題材。
- 翻譯：沒交，交成名稱字典。
- 原始內容已存在 docs/handoff/incoming/（gemini_round6_*、gemini_round7_directory.json、gemini_round8_cards.json、gemini_part4_name_dictionary_NOT_translation.json、gemini_rounds_6_8_tables.md），僅供參考，不合併。
