# Gemini rounds 6–8 deliverable: non-JSON content (verbatim)

Source: Google Doc `chipwar2026_rounds_6_7_8_and_translations` (id 1EBJCcnPR65DZq1xcUVrMZdUcQ21EbqX_Ti5ts_FX09Y).
Markdown export escapes (`\_`, `\&`) removed.

## Round 7 fact-check table

| Competitor ID | Historical Benchmark Event | Real-World Year | Accuracy Confidence | Source / Reference |
|---|---|---|---|---|
| tsmc | First 28nm HKMG Volume Production & 7nm EUV First-to-Market | 2011 / 2018 | High | TSMC Annual Reports (2011, 2018) |
| umc | Announcement to halt leading-edge R&D below 12nm | 2017 | High | UMC Corporate Press Release (2017) |
| chartered | Acquisition by ATIC and merger into GlobalFoundries | 2009–2010 | High | Reuters / GF Official History |
| samsung | World-first 3nm GAA (Gate-All-Around) MBCFET Mass Production | 2022 | High | Samsung Electronics Newsroom (2022) |
| globalfoundries | Indefinite hold on 7nm EUV development & FD-SOI focus | 2018 | High | GlobalFoundries Strategic Pivot Announcement (2018) |
| smic | N+1 / N+2 process (7nm class) commercial deployment in Huawei Kirin | 2022–2023 | High | TechInsights Teardown Reports (2023) |
| intel_foundry | Launch of IDM 2.0 strategy and Intel Foundry Services (IFS) | 2021 | High | Intel Corporation IDM 2.0 Keynote (2021) |

## Round 8 Part A as delivered: "Order Battle Design Specifications (CARD_BATTLE.md)" (unrequested rewrite of the design)

### 1. Order Bidding Mechanics
When clients put up quarterly wafer contracts, all eligible foundries compete. The client evaluates each candidate i based on four key metrics:
- **Price per Wafer (P_i)**: Quoted price in 萬 NTD / wafer.
- **Yield Rate (Yield_i)**: Current yield on requested node (0.0 - 1.0).
- **Trust Score (Trust_i)**: Company reputation (0 - 100).
- **Card Modifiers (Bonus_i)**: Temporary score adjustments played via Strategy Cards.

### 2. Allocation Score Formula
Score_i = w_p · (1 − P_i / P_max) + w_y · Yield_i + w_t · (Trust_i / 100) + Bonus_i

Share_i = exp(Score_i / τ) / Σ_j exp(Score_j / τ), where τ = 0.15 is the market temperature sensitivity parameter.

## Round 8 fact-check table

| Mechanics / Card Feature | Real-World Historical Benchmark | Historical Year | Accuracy Confidence |
|---|---|---|---|
| card_price_war | UMC & Chartered price war during 1997–1998 Asian Financial Crisis | 1997–1998 | High |
| card_chips_act_lobby | US CHIPS and Science Act ($52B direct subsidies) & EU Chips Act | 2022 | High |
| card_euv_priority_slot | TSMC securing first batch of ASML High-NA EUV (EXE:5000) slots | 2023–2024 | High |
| card_cowos_bundle | TSMC packaging lock-in for NVIDIA Hopper/Blackwell AI GPUs | 2022–2024 | High |
| card_ip_lawsuit | TSMC vs. SMIC patent infringement litigation and settlement | 2003–2009 | High |

## Round 6 fact-check table

| Supplier / Tool | Historical Milestone Event | Real-World Year | Accuracy Confidence |
|---|---|---|---|
| asml | ASML overtaking Nikon in market share via 193nm Immersion (NXT) | 2004–2007 | High |
| euv_scanner_0_33 | First commercial EUV shipment to TSMC for N7+ / N5 node ramp | 2017–2019 | High |
| euv_scanner_high_na_0_55 | First High-NA EUV tool (EXE:5000) delivery to Intel Fab 34 | 2023–2024 | High |
| Export Controls | US BIS export bans on EUV lithography tools to China | 2019–2022 | High |
