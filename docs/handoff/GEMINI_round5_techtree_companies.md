# Task for Gemini: round 5 (tech tree with prerequisites + playable companies)

> Paste everything below the line into a **fresh** Gemini chat. No attachments needed.
> Two parts, **one per message**; wait for "continue" between them. Output strict JSON only inside code blocks.

---

You are the research lead for *chipwar2026*, a 1987–2030 foundry-management strategy game (90s KOEI style).
Claude is the lead engineer and validates everything with a linter. Accuracy over volume; mark uncertain items.
Do **not** invent event ids or anything not asked for.

## Part A: technology tree with prerequisites (`tech_tree.json`)

Today the game has a straight ladder of 19 process nodes: 2um, 1.5um, 1um, 0.8um, 0.5um, 0.35um, 0.25um, 0.18um,
0.13um, 90nm, 65nm, 40nm, 28nm, 16nm, 10nm, 7nm, 5nm, 3nm, 2nm. Alpha testers want a real **tree**: enabling
technologies that must be researched first, starting from the very first steps of a new foundry.

Return a JSON array of **35–50 techs**:
```json
{"id": "copper_interconnect", "name_zh": "銅導線製程", "name_en": "Copper interconnect",
 "kind": "process", "year": 1999, "requires": ["0.18um"], "rd_cost_rel": 0.6,
 "effect": {"type": "yield_bonus", "value": 0.03},
 "desc_zh": "以銅取代鋁導線，降低電阻、提升效能。", "confidence": "high"}
```
- `kind`: `milestone` | `node` | `process` | `litho` | `wafer` | `packaging`
- **Include all 19 nodes above as `kind: "node"`** with exactly those ids, plus the enabling techs between them.
- Start with early milestones, e.g. `cleanroom`, `first_tapeout` (first customer chip, 首顆代工晶片), `quality_cert`
  (ISO/Intel-style certification), `wafer_6inch`, then `wafer_8inch`, `wafer_12inch`.
- Good candidates (verify dates): CMOS twin-well, LOCOS→STI, tungsten plug, CMP, copper interconnect, low-k,
  KrF/ArF/immersion lithography, double patterning, strained silicon, HKMG (gate-last), FinFET, EUV, GAA nanosheet,
  backside power; packaging: flip-chip, InFO, CoWoS, SoIC.
- `requires`: ids that must be done first (1–3 each). Nodes must require their predecessor node **and** their key
  enabler (e.g. `0.13um` requires `0.18um` + `copper_interconnect`; `28nm` requires `40nm` + `hkmg`;
  `16nm` requires `28nm` + `finfet`; `5nm` requires `7nm` + `euv`; `2nm` requires `3nm` + `gaa`). No cycles.
- `year`: first volume use in the foundry industry. `rd_cost_rel`: R&D cost relative to the node it enables (0.1–1.0;
  nodes themselves: 1.0).
- `effect.type` must be one of (the engine supports only these):
  `none` · `yield_bonus` (add to base yield of all later fabs, 0.01–0.08) · `capacity_mult` (new fabs' capacity ×, e.g.
  12-inch wafers 1.5–2.25) · `fab_cost_mult` (0.85–1.0) · `price_mult` (premium on leading node, 1.02–1.15) ·
  `trust_bonus` (one-off +3…+15) · `unlock_clients` (value = list of client tiers/names).
- `name_zh` Traditional Chinese ≤ 10 chars, `desc_zh` ≤ 40 chars.

## Part B: playable companies (`companies.json`)

Players want to choose which foundry to run, or found a new one. Return a JSON array, one entry per company:
```json
{"id": "umc", "name_zh": "聯電", "name_en": "UMC", "real": true, "start_year": 1990,
 "cash": 120, "trust": 45, "starting_techs": ["cleanroom", "wafer_6inch", "2um", "1.5um", "1um"],
 "first_fab_node": "1um", "strength": "價格競爭力強", "weakness": "先進製程投資保守",
 "bonus": {"type": "fab_cost_mult", "value": 0.92}, "desc_zh": "≤ 60 chars", "difficulty": "normal"}
```
- Entries: `tsmc`, `umc`, `chartered`, `samsung`, `globalfoundries`, `smic`, `intel_foundry`, and one fictional
  `startup` ("新創晶圓廠": `real: false`, start 1987, little cash, only `cleanroom`, hardest).
- Use the **same ids as Part A** in `starting_techs`; `start_year` is when the company entered foundry
  business (≥ 1987, ≤ 2021). Money unit is 億 NT$ (TSMC starts with 125, one 2µm fab costs 100).
- `bonus.type` uses the same effect vocabulary as Part A (pick one per company, reflecting its real character).
- `difficulty`: `easy` | `normal` | `hard` | `very_hard`.
- **No real people's names** anywhere.

After each part, add a short table: `item | basis/source | confidence`.
