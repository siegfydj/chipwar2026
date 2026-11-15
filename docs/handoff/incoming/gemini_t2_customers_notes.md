# T2 directory batch 1 (customers) — Claude review notes

Source: Gemini conversion of its r7-fix report (pasted in chat 2026-11-11). Curated file: `gemini_t2_customers_curated.json`.
Fixes applied by Claude (Lead):
- Removed `[cite: N]` artefacts and meta remarks from notes.
- Realtek best_node → "待查"; ATI since → "待查", tier → leading (per Perplexity r7-verify).
- NVIDIA: 1998 first TSMC product is RIVA TNT (RIVA 128 was SGS-Thomson); 2020 consumer Ampere on Samsung 8nm, A100 on TSMC 7nm.
- Apple: TSMC relationship starts 2014 (A8); A7 was Samsung-only; added 2015 A9 split and 2016 A10/InFO; segment System/OEM.
- AMD: MI300 is 5nm/6nm; 3nm milestone = MI355X (2025); fabless since 2009.
- Broadcom: 3nm milestone = Tomahawk 6 (2025), not 2023 XPU.
- Cirrus Logic: not a WaferTech investor; JV fab was MiCRUS with IBM (1994).
- Xilinx: 0.13um milestone is Virtex-II Pro (2002); Versal volume 2019. Altera tier → leading.
- `active` = company years where known; confidence lowered to med where facts were changed or are thin.

# Batch 2 (rivals) — Claude review notes
Gemini batch 2 dropped Chartered and Rapidus, added Nexchip and DB HiTek, used ids that don't match `competitors.json` (samsung_foundry, glofoundries, vis, huahong) and node ids the game doesn't have (3um, 1.0um, 150nm, 55nm, 45nm, 32nm, 14nm, 12nm); Intel foundry_since 1987 and UMC 1980 were wrong.
Curated (`gemini_t2_rivals_curated.json`):
- The 6 game rivals' `best_node_history` is derived from `chipwar/data/competitors.json` timelines (researched + verified), so directory and game agree. UMC foundry_since 1995; Intel Foundry 2021, roles customer+rival (customer since "待查").
- Restored Chartered and Rapidus (Rapidus: no production node yet, 2nm target 2027). Kept Nexchip and DB HiTek as directory-only extras (confidence low).
- Vanguard 2004 pure-play, PSMC 40nm, Hua Hong 28nm, Tower 65nm per Perplexity r7-verify.
`directory_draft.json` = 15 customers + 13 rivals (28 entries), ready for T2 (ChatGPT: move to chipwar/data/directory.json, add lint + panel).

# Perplexity verification (2026-11-11, 18 items)
15 confirmed (Apple A7–A10, NVIDIA A100/RTX30, AMD MI300/MI355X and 2009 fabless, Cirrus Logic MiCRUS, Xilinx, Altera, ATI, Qualcomm, MediaTek, Google, Bitmain, DB HiTek 90nm) → confidence raised to high where applicable.
Corrected: NVIDIA's TSMC relationship starts with RIVA 128ZX (1998, dual-sourced with SGS-Thomson), TNT = first all-new TSMC design (Claude's earlier claim was wrong); Nexchip best node 40nm (28nm not in volume); Hua Hong/HLMC 28nm volume 2018; Marvell 2024 3nm = interconnect DSP; Broadcom foundry for Tomahawk 6 not public.
For T4 P3: order_battles.json case `nvidia_tsmc_riva128zx_1998` should record the dual source (SGS-Thomson + TSMC); do not change it while T4 P1 is in progress.
