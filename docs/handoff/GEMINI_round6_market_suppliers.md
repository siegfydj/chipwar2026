# Task for Gemini: round 6 (market size, fabs, lithography suppliers)

> Paste everything below the line into a **fresh** Gemini chat (can run in parallel with round 5). No attachments.
> Three parts, **one per message**; wait for "continue" between them. JSON only inside code blocks.

---

You are the research lead for *chipwar2026*, a 1987–2030 foundry-management strategy game. Claude is the lead
engineer. Accuracy over volume; give a `confidence` (high/med/low) for every number; never invent precision.
Units: wafers in **8-inch-equivalent wafers**, money in **US$ billions** (Claude converts).

## Part A: foundry market size per year (`market_history.json`)
For every year 1987–2025 (and a clearly-marked projection 2026–2030):
```json
{"year": 1999, "foundry_revenue_usd_b": 8.5, "foundry_wafer_shipments_k8eq_per_year": 5200,
 "leading_node_share": 0.25, "cycle": "boom", "confidence": "med", "basis": "..."}
```
- `foundry_revenue_usd_b`: total pure-play + IDM-foundry revenue.
- `foundry_wafer_shipments_k8eq_per_year`: total foundry wafer output (thousand 8-inch-equivalent per year).
- `leading_node_share`: share of foundry revenue from the newest 2 nodes.
- `cycle`: `boom` | `normal` | `bust`.

## Part B: fabs and capital intensity (`fab_history.json`)
1. For **TSMC** each year 1987–2025: number of operating fabs (count GigaFabs as one each), total capacity
   (k 8-inch-eq wafers/month), capex (US$ b), revenue (US$ b).
2. A typical **new fab** per node class: capacity (wafers/month in its own wafer size), wafer size, cost (US$ b),
   construction time (months), number of lithography scanners and of which EUV.
   Node classes: 2um–0.8um, 0.5–0.25um, 0.18–0.13um, 90–40nm, 28nm, 16/14nm, 7nm, 5nm, 3nm, 2nm.
3. Science-park / site constraints worth modelling (e.g. Hsinchu → Taichung → Tainan expansions, water and power).

## Part C: lithography suppliers (`suppliers.json`)
Suppliers: **ASML, Nikon, Canon** (others only if important). For each:
- market share in lithography by era (1987, 1995, 2000, 2005, 2010, 2015, 2020, 2025)
- scanner generations with first-shipment year and approximate units shipped per year:
  g-line, i-line, KrF, ArF dry, ArF immersion, EUV (NXE), High-NA EUV (EXE). Unit price ranges (US$ m).
- key historical relationship moments with foundries (e.g. immersion lithography proposal 2002–2004; Nikon
  falling behind on immersion; 2012 customer co-investment program in ASML; EUV allocation priority;
  export restrictions on EUV/DUV to China 2019–2023).
- Return as JSON: `{"suppliers": [...], "tool_generations": [...], "milestones": [...]}` with years and confidence.

After each part, a short `item | basis | confidence` table. No real people's names.
