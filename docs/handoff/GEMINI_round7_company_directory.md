# Task for Gemini: round 7 (company directory: customers, suppliers, rivals)

> Paste everything below the line into a **fresh** Gemini chat. No attachments.
> Output in batches of ~15 companies per message; wait for "continue". JSON only inside code blocks.

---

You are the research lead for *chipwar2026*, a 1987–2030 foundry-management game where the player runs a
pure-play foundry. The game will show an in-game **company directory (企業名錄)** listing every real company the
foundry dealt with historically, as a customer, a supplier, a rival, or several at once (e.g. Intel and Samsung
were both rivals and customers; Philips was a shareholder and customer). Accuracy over volume; give
`confidence` for every entry; never invent deals.

Return a JSON array, one object per company (target 50–70 companies):
```json
{"id": "nvidia", "name_zh": "輝達", "name_en": "NVIDIA", "country": "US",
 "roles": ["customer"], "segment": "GPU / AI",
 "active": [1993, 2030],
 "as_customer": {"since": 1998, "tier": "leading", "size": "XL",
                  "milestones": [{"year": 1998, "text_zh": "RIVA TNT 開始委外代工"},
                                 {"year": 2023, "text_zh": "AI GPU 帶動 CoWoS 需求暴增"}]},
 "as_rival": null,
 "as_supplier": null,
 "relationship_notes_zh": "≤ 60 chars",
 "confidence": "high"}
```
- `roles`: any of `customer`, `rival`, `supplier`, `shareholder`, `partner` (JV / research alliance).
- `as_customer`: `tier` `leading` | `mature`; `size` `S` | `M` | `L` | `XL`; milestones = real outsourcing events.
- `as_rival`: `{"foundry_since": 1995, "best_node_history": [[2015, "16nm"], [2018, "7nm"]], "notes_zh": "..."}`
  (node ids from: 2um, 1.5um, 1um, 0.8um, 0.5um, 0.35um, 0.25um, 0.18um, 0.13um, 90nm, 65nm, 40nm, 28nm, 16nm,
  10nm, 7nm, 5nm, 3nm, 2nm).
- `as_supplier`: `{"category": "lithography|deposition|etch|inspection|wafers|chemicals|EDA|IP|packaging",
  "key_products": ["EUV scanner"], "notes_zh": "..."}`.
- Cover: fabless customers (all eras), IDMs that outsourced, hyperscalers/AI chip firms, the six rivals
  (UMC, Chartered, Samsung, GlobalFoundries, SMIC, Intel Foundry) plus others worth listing (Vanguard, PSMC,
  Tower, Hua Hong, Rapidus), equipment & material suppliers (ASML, Nikon, Canon, Applied Materials, Lam
  Research, Tokyo Electron, KLA, Shin-Etsu, SUMCO, GlobalWafers, JSR, Synopsys, Cadence, Arm), and
  shareholders/partners (e.g. Philips, Taiwan development fund).
- Traditional Chinese for `*_zh`. No real people's names.

After each batch: `id | basis | confidence` table.
